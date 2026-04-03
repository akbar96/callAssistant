# Phase 1: Backend Foundation — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up the Python backend with data storage, contact/call CRUD, and a WebSocket server that the Electron frontend will connect to.

**Architecture:** Python asyncio backend exposing a WebSocket server on localhost. Flat-file storage (JSON + Markdown) under `~/CallAssistant/data/`. All business logic runs in the Python process.

**Tech Stack:** Python 3.10+, asyncio, websockets, aiofiles, pytest, pytest-asyncio

---

## File Structure

```
backend/
├── pyproject.toml
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── main.py              # Entry point — starts WebSocket server
│   ├── models.py            # Data classes for Call, Contact, Insights, etc.
│   ├── storage.py           # File-based CRUD for contacts and calls
│   ├── ws_server.py         # WebSocket server, message routing
│   └── config.py            # App configuration (paths, defaults)
└── tests/
    ├── __init__.py
    ├── conftest.py           # Shared fixtures (tmp data dirs)
    ├── test_models.py
    ├── test_storage.py
    └── test_ws_server.py
```

---

### Task 1: Python Project Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/requirements.txt`
- Create: `backend/src/__init__.py`
- Create: `backend/src/main.py`
- Create: `backend/src/config.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "call-assistant-backend"
version = "0.1.0"
requires-python = ">=3.10"

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

- [ ] **Step 2: Create requirements.txt**

```
websockets>=12.0
aiofiles>=23.0
pytest>=7.0
pytest-asyncio>=0.23
```

- [ ] **Step 3: Create config.py**

```python
from pathlib import Path
import os

DATA_DIR = Path(os.environ.get(
    "CALL_ASSISTANT_DATA",
    Path.home() / "CallAssistant" / "data"
))
CONTACTS_DIR = DATA_DIR / "contacts"
CALLS_DIR = DATA_DIR / "calls"
CONFIG_FILE = DATA_DIR / "config.json"
LOG_DIR = DATA_DIR.parent / "logs"
WS_HOST = "127.0.0.1"
WS_PORT = 8765
```

- [ ] **Step 4: Create main.py (placeholder entry point)**

```python
import asyncio
from src.ws_server import start_server

def main():
    asyncio.run(start_server())

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Create conftest.py with tmp dir fixture**

```python
import pytest
from pathlib import Path

@pytest.fixture
def data_dir(tmp_path):
    contacts = tmp_path / "contacts"
    contacts.mkdir()
    calls = tmp_path / "calls"
    calls.mkdir()
    return tmp_path
```

- [ ] **Step 6: Create virtual environment and install deps**

Run:
```bash
cd backend && python -m venv venv && venv/Scripts/pip install -r requirements.txt
```

- [ ] **Step 7: Verify pytest runs (no tests yet, should exit clean)**

Run: `cd backend && venv/Scripts/python -m pytest -v`
Expected: `no tests ran` with exit code 0

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat: scaffold Python backend project structure"
```

---

### Task 2: Data Models

**Files:**
- Create: `backend/src/models.py`
- Create: `backend/tests/test_models.py`

- [ ] **Step 1: Write tests for data models**

```python
# backend/tests/test_models.py
import json
from src.models import Contact, CallMeta, Insights, ActionItem, Decision, KeyFact, Sentiment

def test_contact_to_dict():
    c = Contact(name="Sarah Chen", company="Acme Corp", email="sarah@acme.com", tags=["client"])
    d = c.to_dict()
    assert d["name"] == "Sarah Chen"
    assert d["company"] == "Acme Corp"
    assert "id" in d
    assert d["id"].startswith("contact_")
    assert "createdAt" in d

def test_contact_from_dict():
    data = {
        "id": "contact_abc123",
        "name": "Sarah Chen",
        "company": "Acme Corp",
        "email": "sarah@acme.com",
        "tags": ["client"],
        "notes": "",
        "createdAt": "2026-04-03T14:30:00Z",
        "updatedAt": "2026-04-03T14:30:00Z",
    }
    c = Contact.from_dict(data)
    assert c.id == "contact_abc123"
    assert c.name == "Sarah Chen"

def test_contact_roundtrip_json():
    c = Contact(name="Test User")
    json_str = json.dumps(c.to_dict())
    restored = Contact.from_dict(json.loads(json_str))
    assert restored.name == c.name
    assert restored.id == c.id

def test_call_meta_to_dict():
    m = CallMeta(contact_ids=["contact_abc123"], tags=["standup"])
    d = m.to_dict()
    assert d["contactIds"] == ["contact_abc123"]
    assert d["status"] == "recording"
    assert d["processingState"]["vosk"] == "pending"

def test_call_meta_from_dict():
    data = {
        "id": "abcd1234",
        "startedAt": "2026-04-03T14:30:00Z",
        "endedAt": None,
        "durationSeconds": 0,
        "contactIds": ["contact_abc123"],
        "tags": [],
        "status": "recording",
        "calendarEventId": None,
        "audioSaved": True,
        "processingState": {"vosk": "pending", "whisper": "pending", "insights": "pending"},
    }
    m = CallMeta.from_dict(data)
    assert m.id == "abcd1234"
    assert m.contact_ids == ["contact_abc123"]

def test_insights_to_dict():
    ins = Insights(
        call_id="abcd1234",
        model="phi3:mini",
        action_items=[ActionItem(description="Send docs", assignee="self")],
        decisions=[Decision(description="Use PostgreSQL", participants=["Sarah"])],
        key_facts=[KeyFact(fact="Launch April 15", context="Client request")],
        sentiment=Sentiment(overall="positive", notes="Good call"),
    )
    d = ins.to_dict()
    assert d["callId"] == "abcd1234"
    assert len(d["actionItems"]) == 1
    assert d["actionItems"][0]["description"] == "Send docs"
    assert d["sentiment"]["overall"] == "positive"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError` or `ImportError`

- [ ] **Step 3: Implement models.py**

```python
# backend/src/models.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_models.py -v`
Expected: all 6 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/models.py backend/tests/test_models.py
git commit -m "feat: add data models for contacts, calls, and insights"
```

---

### Task 3: File Storage Manager

**Files:**
- Create: `backend/src/storage.py`
- Create: `backend/tests/test_storage.py`

- [ ] **Step 1: Write tests for storage**

```python
# backend/tests/test_storage.py
import pytest
import json
from pathlib import Path
from src.storage import Storage
from src.models import Contact, CallMeta

@pytest.fixture
def store(data_dir):
    return Storage(data_dir)

# --- Contacts ---

def test_save_and_get_contact(store):
    c = Contact(name="Sarah Chen", company="Acme")
    store.save_contact(c)
    loaded = store.get_contact(c.id)
    assert loaded.name == "Sarah Chen"
    assert loaded.company == "Acme"

def test_list_contacts_empty(store):
    assert store.list_contacts() == []

def test_list_contacts(store):
    store.save_contact(Contact(name="Alice"))
    store.save_contact(Contact(name="Bob"))
    contacts = store.list_contacts()
    assert len(contacts) == 2
    names = {c.name for c in contacts}
    assert names == {"Alice", "Bob"}

def test_update_contact(store):
    c = Contact(name="Old Name")
    store.save_contact(c)
    c.name = "New Name"
    store.save_contact(c)
    loaded = store.get_contact(c.id)
    assert loaded.name == "New Name"

def test_get_contact_not_found(store):
    assert store.get_contact("nonexistent") is None

def test_delete_contact(store):
    c = Contact(name="ToDelete")
    store.save_contact(c)
    store.delete_contact(c.id)
    assert store.get_contact(c.id) is None

# --- Calls ---

def test_save_and_get_call(store):
    m = CallMeta(contact_ids=["contact_abc"])
    store.save_call_meta(m)
    loaded = store.get_call_meta(m.id)
    assert loaded.contact_ids == ["contact_abc"]

def test_list_calls_empty(store):
    assert store.list_calls() == []

def test_list_calls_sorted_by_date(store):
    c1 = CallMeta(contact_ids=[])
    c1.started_at = "2026-04-01T10:00:00Z"
    store.save_call_meta(c1)
    c2 = CallMeta(contact_ids=[])
    c2.started_at = "2026-04-02T10:00:00Z"
    store.save_call_meta(c2)
    calls = store.list_calls()
    assert calls[0].started_at > calls[1].started_at  # newest first

def test_save_transcript(store):
    m = CallMeta()
    store.save_call_meta(m)
    store.save_transcript(m.id, "live", "Hello world")
    text = store.get_transcript(m.id, "live")
    assert text == "Hello world"

def test_save_insights_json(store):
    m = CallMeta()
    store.save_call_meta(m)
    insights_data = {"callId": m.id, "actionItems": []}
    store.save_insights(m.id, insights_data)
    loaded = store.get_insights(m.id)
    assert loaded["callId"] == m.id

def test_get_calls_for_contact(store):
    c1 = CallMeta(contact_ids=["contact_a"])
    c2 = CallMeta(contact_ids=["contact_a", "contact_b"])
    c3 = CallMeta(contact_ids=["contact_b"])
    store.save_call_meta(c1)
    store.save_call_meta(c2)
    store.save_call_meta(c3)
    calls = store.get_calls_for_contact("contact_a")
    assert len(calls) == 2

def test_search_calls_by_keyword(store):
    m = CallMeta()
    store.save_call_meta(m)
    store.save_transcript(m.id, "final", "We discussed the PostgreSQL migration")
    results = store.search_calls("PostgreSQL")
    assert len(results) == 1
    assert results[0].id == m.id
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_storage.py -v`
Expected: FAIL — `ImportError: cannot import name 'Storage'`

- [ ] **Step 3: Implement storage.py**

```python
# backend/src/storage.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_storage.py -v`
Expected: all 13 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/storage.py backend/tests/test_storage.py
git commit -m "feat: add flat-file storage manager for contacts and calls"
```

---

### Task 4: WebSocket Server

**Files:**
- Create: `backend/src/ws_server.py`
- Create: `backend/tests/test_ws_server.py`

- [ ] **Step 1: Write tests for WebSocket server**

```python
# backend/tests/test_ws_server.py
import pytest
import json
import asyncio
import websockets
from src.ws_server import create_server
from src.storage import Storage

@pytest.fixture
def store(data_dir):
    return Storage(data_dir)

@pytest.fixture
async def server(store):
    srv = await create_server(store, host="127.0.0.1", port=0)
    port = srv.sockets[0].getsockname()[1]
    yield port
    srv.close()
    await srv.wait_closed()

async def send_cmd(port, cmd):
    async with websockets.connect(f"ws://127.0.0.1:{port}") as ws:
        await ws.send(json.dumps(cmd))
        return json.loads(await ws.recv())

@pytest.mark.asyncio
async def test_contacts_list_empty(server):
    resp = await send_cmd(server, {"type": "contacts.list"})
    assert resp["type"] == "contacts.list"
    assert resp["data"] == []

@pytest.mark.asyncio
async def test_contacts_upsert_and_get(server):
    resp = await send_cmd(server, {
        "type": "contacts.upsert",
        "data": {"name": "Sarah Chen", "company": "Acme"}
    })
    assert resp["type"] == "contacts.upsert"
    contact_id = resp["data"]["id"]

    resp = await send_cmd(server, {"type": "contacts.get", "data": {"id": contact_id}})
    assert resp["data"]["name"] == "Sarah Chen"

@pytest.mark.asyncio
async def test_contacts_list_after_add(server):
    await send_cmd(server, {
        "type": "contacts.upsert",
        "data": {"name": "Alice"}
    })
    resp = await send_cmd(server, {"type": "contacts.list"})
    assert len(resp["data"]) == 1

@pytest.mark.asyncio
async def test_calls_list_empty(server):
    resp = await send_cmd(server, {"type": "calls.list"})
    assert resp["type"] == "calls.list"
    assert resp["data"] == []

@pytest.mark.asyncio
async def test_unknown_command(server):
    resp = await send_cmd(server, {"type": "bogus.command"})
    assert resp["type"] == "error"
    assert "unknown" in resp["data"]["message"].lower()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_ws_server.py -v`
Expected: FAIL — `ImportError: cannot import name 'create_server'`

- [ ] **Step 3: Implement ws_server.py**

```python
# backend/src/ws_server.py
import json
import websockets
from src.storage import Storage
from src.models import Contact, CallMeta

async def create_server(store: Storage, host: str = "127.0.0.1", port: int = 8765):
    handler = _make_handler(store)
    server = await websockets.serve(handler, host, port)
    return server

def _make_handler(store: Storage):
    async def handler(websocket):
        async for raw in websocket:
            msg = json.loads(raw)
            msg_type = msg.get("type", "")
            data = msg.get("data", {})
            resp = _route(store, msg_type, data)
            await websocket.send(json.dumps(resp))
    return handler

def _route(store: Storage, msg_type: str, data: dict) -> dict:
    routes = {
        "contacts.list": _contacts_list,
        "contacts.get": _contacts_get,
        "contacts.upsert": _contacts_upsert,
        "calls.list": _calls_list,
        "calls.get": _calls_get,
        "calls.search": _calls_search,
    }
    fn = routes.get(msg_type)
    if not fn:
        return {"type": "error", "data": {"message": f"Unknown command: {msg_type}"}}
    return fn(store, data)

def _contacts_list(store: Storage, data: dict) -> dict:
    contacts = store.list_contacts()
    return {"type": "contacts.list", "data": [c.to_dict() for c in contacts]}

def _contacts_get(store: Storage, data: dict) -> dict:
    contact = store.get_contact(data["id"])
    if not contact:
        return {"type": "error", "data": {"message": "Contact not found"}}
    return {"type": "contacts.get", "data": contact.to_dict()}

def _contacts_upsert(store: Storage, data: dict) -> dict:
    if "id" in data and data["id"]:
        existing = store.get_contact(data["id"])
        if existing:
            existing.name = data.get("name", existing.name)
            existing.company = data.get("company", existing.company)
            existing.email = data.get("email", existing.email)
            existing.tags = data.get("tags", existing.tags)
            existing.notes = data.get("notes", existing.notes)
            store.save_contact(existing)
            return {"type": "contacts.upsert", "data": existing.to_dict()}
    contact = Contact(
        name=data.get("name", ""),
        company=data.get("company", ""),
        email=data.get("email", ""),
        tags=data.get("tags", []),
        notes=data.get("notes", ""),
    )
    store.save_contact(contact)
    return {"type": "contacts.upsert", "data": contact.to_dict()}

def _calls_list(store: Storage, data: dict) -> dict:
    calls = store.list_calls()
    return {"type": "calls.list", "data": [c.to_dict() for c in calls]}

def _calls_get(store: Storage, data: dict) -> dict:
    call = store.get_call_meta(data["id"])
    if not call:
        return {"type": "error", "data": {"message": "Call not found"}}
    result = call.to_dict()
    result["transcript"] = store.get_transcript(call.id, "final") or store.get_transcript(call.id, "live")
    result["insights"] = store.get_insights(call.id)
    return {"type": "calls.get", "data": result}

def _calls_search(store: Storage, data: dict) -> dict:
    calls = store.search_calls(data.get("keyword", ""))
    return {"type": "calls.search", "data": [c.to_dict() for c in calls]}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_ws_server.py -v`
Expected: all 5 tests PASS

- [ ] **Step 5: Run all tests together**

Run: `cd backend && venv/Scripts/python -m pytest -v`
Expected: all 24 tests PASS (6 models + 13 storage + 5 ws_server)

- [ ] **Step 6: Commit**

```bash
git add backend/src/ws_server.py backend/tests/test_ws_server.py
git commit -m "feat: add WebSocket server with contacts and calls API"
```

---

### Task 5: Update main.py and push feature branch

**Files:**
- Modify: `backend/src/main.py`

- [ ] **Step 1: Update main.py to wire everything together**

```python
# backend/src/main.py
import asyncio
import logging
from pathlib import Path
from src.config import DATA_DIR, WS_HOST, WS_PORT, LOG_DIR
from src.storage import Storage
from src.ws_server import create_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

async def run():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    store = Storage(DATA_DIR)
    server = await create_server(store, WS_HOST, WS_PORT)
    logger.info(f"WebSocket server running on ws://{WS_HOST}:{WS_PORT}")

    try:
        await asyncio.Future()  # run forever
    finally:
        server.close()
        await server.wait_closed()

def main():
    asyncio.run(run())

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run full test suite**

Run: `cd backend && venv/Scripts/python -m pytest -v`
Expected: all 24 tests PASS

- [ ] **Step 3: Commit and push**

```bash
git add backend/src/main.py
git commit -m "feat: wire main entry point to WebSocket server and storage"
git push origin dev
```

---

## Phase 1 Complete Checklist

After all tasks are done, verify:

- [ ] `cd backend && venv/Scripts/python -m pytest -v` — all 24 tests pass
- [ ] `cd backend && venv/Scripts/python -m src.main` — server starts, logs `WebSocket server running on ws://127.0.0.1:8765`
- [ ] All changes committed and pushed to `dev` branch
