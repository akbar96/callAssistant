from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _gen_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"

@dataclass
class Contact:
    name: str
    company: str = ""
    email: str = ""
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    id: str = ""
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = _gen_id("contact")
        if not self.created_at:
            self.created_at = _now_iso()
        if not self.updated_at:
            self.updated_at = self.created_at

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "company": self.company,
            "email": self.email,
            "tags": self.tags,
            "notes": self.notes,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Contact":
        return cls(
            id=d["id"],
            name=d["name"],
            company=d.get("company", ""),
            email=d.get("email", ""),
            tags=d.get("tags", []),
            notes=d.get("notes", ""),
            created_at=d["createdAt"],
            updated_at=d["updatedAt"],
        )

@dataclass
class CallMeta:
    contact_ids: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    id: str = ""
    started_at: str = ""
    ended_at: str | None = None
    duration_seconds: int = 0
    status: str = "recording"
    calendar_event_id: str | None = None
    audio_saved: bool = True
    processing_state: dict = field(default_factory=lambda: {
        "vosk": "pending", "whisper": "pending", "insights": "pending"
    })

    def __post_init__(self):
        if not self.id:
            self.id = uuid.uuid4().hex[:8]
        if not self.started_at:
            self.started_at = _now_iso()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "startedAt": self.started_at,
            "endedAt": self.ended_at,
            "durationSeconds": self.duration_seconds,
            "contactIds": self.contact_ids,
            "tags": self.tags,
            "status": self.status,
            "calendarEventId": self.calendar_event_id,
            "audioSaved": self.audio_saved,
            "processingState": self.processing_state,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "CallMeta":
        return cls(
            id=d["id"],
            started_at=d["startedAt"],
            ended_at=d.get("endedAt"),
            duration_seconds=d.get("durationSeconds", 0),
            contact_ids=d.get("contactIds", []),
            tags=d.get("tags", []),
            status=d.get("status", "recording"),
            calendar_event_id=d.get("calendarEventId"),
            audio_saved=d.get("audioSaved", True),
            processing_state=d.get("processingState", {
                "vosk": "pending", "whisper": "pending", "insights": "pending"
            }),
        )

@dataclass
class ActionItem:
    description: str
    assignee: str = ""
    mentioned_by: str = ""
    deadline: str = ""

    def to_dict(self) -> dict:
        return {
            "description": self.description,
            "assignee": self.assignee,
            "mentionedBy": self.mentioned_by,
            "deadline": self.deadline,
        }

@dataclass
class Decision:
    description: str
    participants: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"description": self.description, "participants": self.participants}

@dataclass
class KeyFact:
    fact: str
    context: str = ""

    def to_dict(self) -> dict:
        return {"fact": self.fact, "context": self.context}

@dataclass
class Sentiment:
    overall: str = "neutral"
    notes: str = ""

    def to_dict(self) -> dict:
        return {"overall": self.overall, "notes": self.notes}

@dataclass
class Insights:
    call_id: str
    model: str = ""
    action_items: list[ActionItem] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    key_facts: list[KeyFact] = field(default_factory=list)
    sentiment: Sentiment = field(default_factory=Sentiment)
    extracted_at: str = ""

    def __post_init__(self):
        if not self.extracted_at:
            self.extracted_at = _now_iso()

    def to_dict(self) -> dict:
        return {
            "callId": self.call_id,
            "extractedAt": self.extracted_at,
            "model": self.model,
            "actionItems": [a.to_dict() for a in self.action_items],
            "decisions": [d.to_dict() for d in self.decisions],
            "keyFacts": [f.to_dict() for f in self.key_facts],
            "sentiment": self.sentiment.to_dict(),
        }
