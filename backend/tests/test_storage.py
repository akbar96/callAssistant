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
