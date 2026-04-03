import pytest
import asyncio
from src.call_manager import CallManager
from src.storage import Storage

@pytest.fixture
def store(data_dir):
    return Storage(data_dir)

@pytest.fixture
def manager(store):
    return CallManager(store)

def test_init_no_active_call(manager):
    assert manager.active_call is None
    assert manager.is_in_call is False

def test_start_call_creates_meta(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call(contact_ids=["contact_a"]))
    assert manager.active_call is not None
    assert manager.is_in_call is True
    assert manager.active_call.contact_ids == ["contact_a"]
    assert manager.active_call.status == "recording"
    loaded = manager.store.get_call_meta(manager.active_call.id)
    assert loaded is not None
    loop.close()

def test_end_call(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call())
    call_id = manager.active_call.id
    loop.run_until_complete(manager.end_call())
    assert manager.active_call is None
    assert manager.is_in_call is False
    loaded = manager.store.get_call_meta(call_id)
    assert loaded.status == "ended"
    assert loaded.ended_at is not None
    loop.close()

def test_end_call_without_start(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.end_call())
    assert manager.active_call is None
    loop.close()

def test_new_call_switches(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call(contact_ids=["contact_a"]))
    first_call_id = manager.active_call.id
    loop.run_until_complete(manager.new_call(contact_ids=["contact_b"]))
    old = manager.store.get_call_meta(first_call_id)
    assert old.status == "ended"
    assert manager.active_call is not None
    assert manager.active_call.id != first_call_id
    assert manager.active_call.contact_ids == ["contact_b"]
    loop.close()

def test_add_contact_to_active_call(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call(contact_ids=["contact_a"]))
    manager.add_contact("contact_b")
    assert "contact_b" in manager.active_call.contact_ids
    loop.close()

def test_append_transcript_line(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call())
    call_id = manager.active_call.id
    manager.append_transcript(call_id, "[00:05] Hello there")
    manager.append_transcript(call_id, "[00:10] How are you")
    text = manager.store.get_transcript(call_id, "live")
    assert "Hello there" in text
    assert "How are you" in text
    loop.close()
