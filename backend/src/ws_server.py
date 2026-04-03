import json
import websockets
from src.storage import Storage
from src.models import Contact, CallMeta
from src.call_manager import CallManager

async def create_server(store: Storage, host: str = "127.0.0.1", port: int = 8765):
    call_manager = CallManager(store)
    handler = _make_handler(store, call_manager)
    server = await websockets.serve(handler, host, port)
    return server

def _make_handler(store: Storage, call_manager: CallManager):
    async def handler(websocket):
        async for raw in websocket:
            msg = json.loads(raw)
            msg_type = msg.get("type", "")
            data = msg.get("data", {})
            resp = await _route(store, call_manager, msg_type, data)
            await websocket.send(json.dumps(resp))
    return handler

async def _route(store: Storage, call_manager: CallManager, msg_type: str, data: dict) -> dict:
    sync_routes = {
        "contacts.list": _contacts_list,
        "contacts.get": _contacts_get,
        "contacts.upsert": _contacts_upsert,
        "calls.list": _calls_list,
        "calls.get": _calls_get,
        "calls.search": _calls_search,
    }
    async_routes = {
        "call.start": _call_start,
        "call.end": _call_end,
        "call.new": _call_new,
    }
    fn = sync_routes.get(msg_type)
    if fn:
        return fn(store, data)
    afn = async_routes.get(msg_type)
    if afn:
        return await afn(call_manager, data)
    return {"type": "error", "data": {"message": f"Unknown command: {msg_type}"}}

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

# --- Call lifecycle handlers (new) ---

async def _call_start(call_manager: CallManager, data: dict) -> dict:
    meta = await call_manager.start_call(
        contact_ids=data.get("contactIds", []),
        tags=data.get("tags", []),
    )
    return {"type": "call.start", "data": meta.to_dict()}

async def _call_end(call_manager: CallManager, data: dict) -> dict:
    meta = await call_manager.end_call()
    if not meta:
        return {"type": "error", "data": {"message": "No active call"}}
    return {"type": "call.end", "data": meta.to_dict()}

async def _call_new(call_manager: CallManager, data: dict) -> dict:
    meta = await call_manager.new_call(
        contact_ids=data.get("contactIds", []),
        tags=data.get("tags", []),
    )
    return {"type": "call.new", "data": meta.to_dict()}
