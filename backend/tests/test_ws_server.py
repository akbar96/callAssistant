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

@pytest.mark.asyncio
async def test_call_start(server):
    resp = await send_cmd(server, {
        "type": "call.start",
        "data": {"contactIds": ["contact_a"]}
    })
    assert resp["type"] == "call.start"
    assert resp["data"]["status"] == "recording"
    assert "contact_a" in resp["data"]["contactIds"]

@pytest.mark.asyncio
async def test_call_end(server):
    await send_cmd(server, {"type": "call.start", "data": {}})
    resp = await send_cmd(server, {"type": "call.end", "data": {}})
    assert resp["type"] == "call.end"
    assert resp["data"]["status"] == "ended"

@pytest.mark.asyncio
async def test_call_new_switches(server):
    resp1 = await send_cmd(server, {
        "type": "call.start",
        "data": {"contactIds": ["contact_a"]}
    })
    first_id = resp1["data"]["id"]
    resp2 = await send_cmd(server, {
        "type": "call.new",
        "data": {"contactIds": ["contact_b"]}
    })
    assert resp2["type"] == "call.new"
    assert resp2["data"]["id"] != first_id
    assert resp2["data"]["status"] == "recording"
