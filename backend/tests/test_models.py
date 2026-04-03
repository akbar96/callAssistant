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
