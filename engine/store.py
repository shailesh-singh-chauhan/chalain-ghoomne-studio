"""Durable SQLite storage for content, tasks, and an append-only event trail."""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

class StudioStore:
    def __init__(self, db_path: str | Path = "data/studio.db") -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialise(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS content (
                    content_id TEXT PRIMARY KEY, title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'IDEA', version INTEGER NOT NULL DEFAULT 1,
                    approved_version INTEGER, language TEXT NOT NULL, format TEXT NOT NULL,
                    owner TEXT NOT NULL, source_refs TEXT NOT NULL DEFAULT '[]',
                    asset_refs TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY, content_id TEXT NOT NULL REFERENCES content(content_id),
                    agent TEXT NOT NULL, task_type TEXT NOT NULL, idempotency_key TEXT UNIQUE,
                    input_ref TEXT, status TEXT NOT NULL DEFAULT 'PENDING', retry_count INTEGER NOT NULL DEFAULT 0,
                    max_retries INTEGER NOT NULL DEFAULT 3, output_ref TEXT, error_message TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status, created_at);
                CREATE INDEX IF NOT EXISTS idx_tasks_content ON tasks(content_id, created_at);
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT, content_id TEXT, task_id TEXT,
                    event_type TEXT NOT NULL, details TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL
                );
            """)

    @staticmethod
    def _content(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None: return None
        data = dict(row)
        data["source_refs"] = json.loads(data["source_refs"])
        data["asset_refs"] = json.loads(data["asset_refs"])
        return data

    def add_content(self, title: str, *, language: str = "hi-IN-Hinglish", fmt: str = "reel_9x16",
                    content_id: str | None = None) -> dict[str, Any]:
        from uuid import uuid4
        cid, now = content_id or str(uuid4()), utc_now()
        with self._connect() as db:
            db.execute("INSERT INTO content(content_id,title,language,format,owner,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                       (cid, title.strip(), language, fmt, "founder", now, now))
            self._event(db, cid, None, "CONTENT_CREATED", {"title": title.strip()})
            return self.get_content(cid, db=db)  # type: ignore[return-value]

    def get_content(self, content_id: str, *, db: sqlite3.Connection | None = None) -> dict[str, Any] | None:
        if db is not None:
            return self._content(db.execute("SELECT * FROM content WHERE content_id=?", (content_id,)).fetchone())
        with self._connect() as conn: return self.get_content(content_id, db=conn)

    def list_content(self, status: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM content WHERE status=? ORDER BY created_at DESC", (status,)).fetchall() if status else db.execute("SELECT * FROM content ORDER BY created_at DESC").fetchall()
            return [self._content(row) for row in rows]  # type: ignore[misc]

    def create_task(self, content_id: str, agent: str, task_type: str, *, input_ref: str | None = None,
                    idempotency_key: str | None = None, max_retries: int = 3) -> dict[str, Any]:
        from uuid import uuid4
        now, tid = utc_now(), str(uuid4())
        with self._connect() as db:
            if not self.get_content(content_id, db=db): raise KeyError(f"Unknown content_id: {content_id}")
            if idempotency_key:
                existing = db.execute("SELECT * FROM tasks WHERE idempotency_key=?", (idempotency_key,)).fetchone()
                if existing: return dict(existing)
            db.execute("INSERT INTO tasks(task_id,content_id,agent,task_type,idempotency_key,input_ref,max_retries,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
                       (tid, content_id, agent, task_type, idempotency_key, input_ref, max_retries, now, now))
            self._event(db, content_id, tid, "TASK_CREATED", {"agent": agent, "task_type": task_type})
            return dict(db.execute("SELECT * FROM tasks WHERE task_id=?", (tid,)).fetchone())

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            return dict(row) if row else None

    def list_tasks(self, content_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM tasks WHERE content_id=? ORDER BY created_at", (content_id,)).fetchall() if content_id else db.execute("SELECT * FROM tasks ORDER BY created_at DESC").fetchall()
            return [dict(row) for row in rows]

    def update_task(self, task_id: str, status: str, *, output_ref: str | None = None,
                    error_message: str | None = None, increment_retry: bool = False) -> dict[str, Any]:
        now = utc_now()
        with self._connect() as db:
            row = db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if not row: raise KeyError(f"Unknown task_id: {task_id}")
            retries = row["retry_count"] + int(increment_retry)
            db.execute("UPDATE tasks SET status=?,retry_count=?,output_ref=COALESCE(?,output_ref),error_message=?,updated_at=? WHERE task_id=?",
                       (status, retries, output_ref, error_message, now, task_id))
            self._event(db, row["content_id"], task_id, f"TASK_{status}", {"error": error_message, "retry_count": retries})
            return dict(db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone())

    def transition_content(self, content_id: str, target: str, *, approved_version: int | None = None) -> dict[str, Any]:
        from engine.state_machine import ContentStatus, transition
        with self._connect() as db:
            row = db.execute("SELECT * FROM content WHERE content_id=?", (content_id,)).fetchone()
            if not row: raise KeyError(f"Unknown content_id: {content_id}")
            current, next_status = ContentStatus(row["status"]), ContentStatus(target)
            transition(current, next_status, approved_version=approved_version if target == "APPROVED" else row["approved_version"], current_version=row["version"])
            if target == "APPROVED" and approved_version != row["version"]:
                raise ValueError("Approval must target the exact current content version")
            if target == "SCHEDULED" and row["approved_version"] != row["version"]:
                raise ValueError("Scheduling requires approval for the exact current content version")
            now = utc_now()
            db.execute("UPDATE content SET status=?,approved_version=?,updated_at=? WHERE content_id=?",
                       (target, approved_version if target == "APPROVED" else row["approved_version"], now, content_id))
            self._event(db, content_id, None, "CONTENT_TRANSITION", {"from": current.value, "to": target})
            return self.get_content(content_id, db=db)  # type: ignore[return-value]

    def revise_content(self, content_id: str, title: str | None = None) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM content WHERE content_id=?", (content_id,)).fetchone()
            if not row: raise KeyError(f"Unknown content_id: {content_id}")
            if row["status"] not in {"SCRIPTED", "REVISION_REQUESTED", "NEEDS_ATTENTION", "APPROVED"}:
                raise ValueError("Content can only be revised during an editable workflow stage")
            now, version = utc_now(), row["version"] + 1
            db.execute("UPDATE content SET title=COALESCE(?,title),version=?,approved_version=NULL,status='SCRIPTED',updated_at=? WHERE content_id=?",
                       (title, version, now, content_id))
            self._event(db, content_id, None, "CONTENT_VERSION_CREATED", {"version": version})
            return self.get_content(content_id, db=db)  # type: ignore[return-value]

    def events(self, content_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM events WHERE content_id=? ORDER BY event_id", (content_id,)).fetchall() if content_id else db.execute("SELECT * FROM events ORDER BY event_id").fetchall()
            result = []
            for row in rows:
                item = dict(row); item["details"] = json.loads(item["details"]); result.append(item)
            return result

    @staticmethod
    def _event(db: sqlite3.Connection, content_id: str | None, task_id: str | None, event_type: str, details: dict[str, Any]) -> None:
        db.execute("INSERT INTO events(content_id,task_id,event_type,details,created_at) VALUES(?,?,?,?,?)",
                   (content_id, task_id, event_type, json.dumps(details, ensure_ascii=False), utc_now()))
