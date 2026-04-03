import json
from pathlib import Path
from src.models import Contact, CallMeta

class Storage:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.contacts_dir = data_dir / "contacts"
        self.calls_dir = data_dir / "calls"
        self.contacts_dir.mkdir(parents=True, exist_ok=True)
        self.calls_dir.mkdir(parents=True, exist_ok=True)

    # --- Contacts ---

    def save_contact(self, contact: Contact) -> None:
        path = self.contacts_dir / f"{contact.id}.json"
        path.write_text(json.dumps(contact.to_dict(), indent=2), encoding="utf-8")

    def get_contact(self, contact_id: str) -> Contact | None:
        path = self.contacts_dir / f"{contact_id}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return Contact.from_dict(data)

    def list_contacts(self) -> list[Contact]:
        contacts = []
        for path in self.contacts_dir.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            contacts.append(Contact.from_dict(data))
        return sorted(contacts, key=lambda c: c.name.lower())

    def delete_contact(self, contact_id: str) -> None:
        path = self.contacts_dir / f"{contact_id}.json"
        if path.exists():
            path.unlink()

    # --- Calls ---

    def _call_dir(self, call_id: str) -> Path | None:
        for d in self.calls_dir.iterdir():
            if d.is_dir() and d.name.endswith(f"_{call_id}"):
                return d
        return None

    def _make_call_dir(self, meta: CallMeta) -> Path:
        ts = meta.started_at.replace(":", "-").replace("T", "_")[:16]
        dirname = f"{ts}_{meta.id}"
        d = self.calls_dir / dirname
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_call_meta(self, meta: CallMeta) -> None:
        d = self._call_dir(meta.id) or self._make_call_dir(meta)
        path = d / "meta.json"
        path.write_text(json.dumps(meta.to_dict(), indent=2), encoding="utf-8")

    def get_call_meta(self, call_id: str) -> CallMeta | None:
        d = self._call_dir(call_id)
        if not d:
            return None
        path = d / "meta.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return CallMeta.from_dict(data)

    def list_calls(self) -> list[CallMeta]:
        calls = []
        for d in self.calls_dir.iterdir():
            if not d.is_dir():
                continue
            meta_path = d / "meta.json"
            if meta_path.exists():
                data = json.loads(meta_path.read_text(encoding="utf-8"))
                calls.append(CallMeta.from_dict(data))
        return sorted(calls, key=lambda c: c.started_at, reverse=True)

    def save_transcript(self, call_id: str, kind: str, text: str) -> None:
        d = self._call_dir(call_id)
        if not d:
            return
        path = d / f"transcript_{kind}.md"
        path.write_text(text, encoding="utf-8")

    def get_transcript(self, call_id: str, kind: str) -> str | None:
        d = self._call_dir(call_id)
        if not d:
            return None
        path = d / f"transcript_{kind}.md"
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def save_insights(self, call_id: str, insights: dict) -> None:
        d = self._call_dir(call_id)
        if not d:
            return
        path = d / "insights.json"
        path.write_text(json.dumps(insights, indent=2), encoding="utf-8")

    def get_insights(self, call_id: str) -> dict | None:
        d = self._call_dir(call_id)
        if not d:
            return None
        path = d / "insights.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def get_calls_for_contact(self, contact_id: str) -> list[CallMeta]:
        return [c for c in self.list_calls() if contact_id in c.contact_ids]

    def search_calls(self, keyword: str) -> list[CallMeta]:
        results = []
        keyword_lower = keyword.lower()
        for d in self.calls_dir.iterdir():
            if not d.is_dir():
                continue
            for md_file in d.glob("transcript_*.md"):
                if keyword_lower in md_file.read_text(encoding="utf-8").lower():
                    meta_path = d / "meta.json"
                    if meta_path.exists():
                        data = json.loads(meta_path.read_text(encoding="utf-8"))
                        results.append(CallMeta.from_dict(data))
                    break
        return results
