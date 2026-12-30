"""Studio Manager: idempotent task creation, bounded retries, and escalation."""
from engine.store import StudioStore

class StudioManager:
    def __init__(self, store: StudioStore, max_retries: int = 3) -> None:
        self.store, self.max_retries = store, max_retries

    def assign(self, content_id: str, agent: str, task_type: str, *, input_ref: str | None = None,
               idempotency_key: str | None = None) -> dict:
        return self.store.create_task(content_id, agent, task_type, input_ref=input_ref,
                                      idempotency_key=idempotency_key, max_retries=self.max_retries)

    def complete(self, task_id: str, output_ref: str | None = None) -> dict:
        task = self.store.get_task(task_id)
        if not task: raise KeyError(f"Unknown task_id: {task_id}")
        if task["status"] == "SUCCEEDED": return task
        if task["status"] in {"FAILED_FINAL", "CANCELLED"}: raise ValueError(f"Cannot complete terminal task in state {task['status']}")
        return self.store.update_task(task_id, "SUCCEEDED", output_ref=output_ref)

    def fail(self, task_id: str, error: Exception | str) -> dict:
        task = self.store.get_task(task_id)
        if not task: raise KeyError(f"Unknown task_id: {task_id}")
        if task["status"] in {"SUCCEEDED", "FAILED_FINAL", "CANCELLED"}: raise ValueError(f"Cannot retry terminal task in state {task['status']}")
        retries_after = task["retry_count"] + 1
        return self.store.update_task(task_id, "FAILED_FINAL" if retries_after >= task["max_retries"] else "RETRY_PENDING",
                                      error_message=str(error), increment_retry=True)

    def retry(self, task_id: str) -> dict:
        task = self.store.get_task(task_id)
        if not task: raise KeyError(f"Unknown task_id: {task_id}")
        if task["status"] != "RETRY_PENDING": raise ValueError("Only RETRY_PENDING tasks can be retried")
        if task["retry_count"] >= task["max_retries"]: raise ValueError("Retry limit reached; task requires human attention")
        return self.store.update_task(task_id, "PENDING", error_message=None)

    def status(self) -> dict:
        content, tasks = self.store.list_content(), self.store.list_tasks()
        counts: dict[str, int] = {}
        for task in tasks: counts[task["status"]] = counts.get(task["status"], 0) + 1
        return {"content_count": len(content), "task_count": len(tasks), "task_status_counts": counts,
                "awaiting_approval": sum(item["status"] == "AWAITING_APPROVAL" for item in content),
                "needs_attention": sum(item["status"] == "NEEDS_ATTENTION" for item in content)}
