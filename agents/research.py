"""Research-pack builder with claim-to-source traceability."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any
from urllib.parse import urlparse

@dataclass(frozen=True)
class Source:
    source_id: str
    title: str
    publisher: str
    url: str
    accessed_on: str
    license_note: str = ""

@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    source_ids: tuple[str, ...]
    confidence: str = "medium"
    use_in_script: bool = True

class ResearchValidationError(ValueError):
    """Raised when a research pack cannot safely move to editorial."""

def _valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

def build_research_pack(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("example_only"):
        raise ResearchValidationError("Example-only template cannot enter the production pipeline")
    required = ("topic", "destination", "angle", "sources", "claims")
    missing = [key for key in required if not payload.get(key)]
    if missing:
        raise ResearchValidationError(f"Missing required research fields: {', '.join(missing)}")
    sources: list[Source] = []
    seen: set[str] = set()
    for raw in payload["sources"]:
        source = Source(str(raw.get("source_id", "")).strip(), str(raw.get("title", "")).strip(),
                        str(raw.get("publisher", "")).strip(), str(raw.get("url", "")).strip(),
                        str(raw.get("accessed_on", date.today().isoformat())).strip(),
                        str(raw.get("license_note", "")).strip())
        if not all((source.source_id, source.title, source.publisher, source.url)):
            raise ResearchValidationError("Each source needs source_id, title, publisher and url")
        if source.source_id in seen:
            raise ResearchValidationError(f"Duplicate source_id: {source.source_id}")
        if not _valid_http_url(source.url):
            raise ResearchValidationError(f"Source {source.source_id} has an invalid HTTP(S) URL")
        seen.add(source.source_id)
        sources.append(source)
    claims: list[Claim] = []
    for raw in payload["claims"]:
        ids = tuple(str(item) for item in raw.get("source_ids", []))
        if not raw.get("text") or not ids:
            raise ResearchValidationError("Every factual claim needs text and at least one source_id")
        unknown = sorted(set(ids) - seen)
        if unknown:
            raise ResearchValidationError(f"Claim references unknown sources: {', '.join(unknown)}")
        if any(marker in str(raw["text"]).lower() for marker in ("replace this", "add verified", "placeholder")):
            raise ResearchValidationError("Placeholder claim text cannot enter the production pipeline")
        confidence = str(raw.get("confidence", "medium")).lower()
        if confidence not in {"high", "medium", "low"}:
            raise ResearchValidationError("Claim confidence must be high, medium or low")
        claims.append(Claim(str(raw.get("claim_id") or f"C{len(claims)+1}"), str(raw["text"]).strip(), ids,
                            confidence, bool(raw.get("use_in_script", True))))
    if not claims:
        raise ResearchValidationError("At least one sourced claim is required")
    if not any(claim.use_in_script for claim in claims):
        raise ResearchValidationError("No claims are cleared for script use")
    return {"schema_version":"1.0", "topic":str(payload["topic"]).strip(),
            "destination":str(payload["destination"]).strip(), "angle":str(payload["angle"]).strip(),
            "audience_note":payload.get("audience_note", "Indian travellers"),
            "travel_practicalities":payload.get("travel_practicalities", {}),
            "sources":[asdict(item) for item in sources],
            "claims":[{**asdict(item), "source_ids":list(item.source_ids)} for item in claims],
            "editorial_ready":True, "limitations":payload.get("limitations", [])}
