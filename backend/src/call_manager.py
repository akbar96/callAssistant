import asyncio
from datetime import datetime, timezone
from src.models import CallMeta
from src.storage import Storage

class CallManager:
    def __init__(self, store: Storage):
        self.store = store
        self.active_call: CallMeta | None = None
        self._transcript_buffers: dict[str, list[str]] = {}

    @property
    def is_in_call(self) -> bool:
        return self.active_call is not None

    async def start_call(self, contact_ids: list[str] | None = None, tags: list[str] | None = None) -> CallMeta:
        meta = CallMeta(
            contact_ids=contact_ids or [],
            tags=tags or [],
        )
        self.store.save_call_meta(meta)
        self._transcript_buffers[meta.id] = []
        self.active_call = meta
        return meta

    async def end_call(self) -> CallMeta | None:
        if not self.active_call:
            return None
        meta = self.active_call
        meta.status = "ended"
        meta.ended_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        started = datetime.fromisoformat(meta.started_at.replace("Z", "+00:00"))
        ended = datetime.fromisoformat(meta.ended_at.replace("Z", "+00:00"))
        meta.duration_seconds = int((ended - started).total_seconds())
        self.store.save_call_meta(meta)
        if meta.id in self._transcript_buffers:
            lines = self._transcript_buffers.pop(meta.id)
            if lines:
                self.store.save_transcript(meta.id, "live", "\n".join(lines))
        self.active_call = None
        return meta

    async def new_call(self, contact_ids: list[str] | None = None, tags: list[str] | None = None) -> CallMeta:
        await self.end_call()
        return await self.start_call(contact_ids=contact_ids, tags=tags)

    def add_contact(self, contact_id: str) -> None:
        if self.active_call and contact_id not in self.active_call.contact_ids:
            self.active_call.contact_ids.append(contact_id)
            self.store.save_call_meta(self.active_call)

    def append_transcript(self, call_id: str, line: str) -> None:
        if call_id not in self._transcript_buffers:
            self._transcript_buffers[call_id] = []
        self._transcript_buffers[call_id].append(line)
        self.store.save_transcript(call_id, "live", "\n".join(self._transcript_buffers[call_id]))
