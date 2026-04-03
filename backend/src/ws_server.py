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
