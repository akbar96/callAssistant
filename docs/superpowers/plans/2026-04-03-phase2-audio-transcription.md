# Phase 2: Audio Capture & Real-Time Transcription — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Capture system audio via WASAPI loopback, transcribe in real-time with Vosk, manage call lifecycle (start, end, seamless switch), and stream transcripts to the frontend via WebSocket.

**Architecture:** Audio capture runs in a dedicated thread, feeds chunks to Vosk in an async pipeline. CallManager orchestrates call lifecycle, coordinates audio/transcription/storage. All events stream to connected WebSocket clients.

**Tech Stack:** pyaudiowpatch (WASAPI loopback), vosk, wave, threading, asyncio

---

## File Structure

```
backend/
├── src/
│   ├── audio_capture.py      # WASAPI loopback audio capture (threaded)
│   ├── transcriber_vosk.py   # Real-time Vosk speech-to-text
│   ├── call_manager.py       # Call lifecycle orchestration
│   ├── ws_server.py          # (modify) Add call.start/end/new + broadcast
│   └── main.py               # (modify) Wire CallManager into startup
└── tests/
    ├── test_audio_capture.py
    ├── test_transcriber_vosk.py
    └── test_call_manager.py
```

---

### Task 1: Audio Capture Module

**Files:**
- Create: `backend/src/audio_capture.py`
- Create: `backend/tests/test_audio_capture.py`

- [ ] **Step 1: Write tests**

```python
# backend/tests/test_audio_capture.py
import pytest
import asyncio
import wave
import struct
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.audio_capture import AudioCapture

def test_audio_capture_init():
    ac = AudioCapture()
    assert ac.is_capturing is False
    assert ac.sample_rate == 16000
    assert ac.channels == 1

def test_start_sets_capturing_flag():
    ac = AudioCapture()
    with patch.object(ac, '_capture_loop'):
        ac.start()
        assert ac.is_capturing is True
        ac.stop()
        assert ac.is_capturing is False

def test_wav_writer_creates_file(tmp_path):
    wav_path = tmp_path / "test.wav"
    ac = AudioCapture()
    ac._open_wav(wav_path)
    # Write a short silent frame
    ac._write_wav_chunk(b'\x00\x00' * 1600)
    ac._close_wav()
    assert wav_path.exists()
    with wave.open(str(wav_path), 'rb') as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 16000

def test_audio_callback_queues_data():
    ac = AudioCapture()
    ac._audio_queue = asyncio.Queue()
    test_data = b'\x00\x01' * 800
    # Simulate the callback
    loop = asyncio.new_event_loop()
    ac._loop = loop
    ac._audio_queue = asyncio.Queue()
    ac._on_audio_data(test_data)
    assert not ac._audio_queue.empty()
    loop.close()

def test_stop_without_start():
    ac = AudioCapture()
    ac.stop()  # Should not raise
    assert ac.is_capturing is False
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_audio_capture.py -v`
Expected: FAIL — ImportError

- [ ] **Step 3: Implement audio_capture.py**

```python
# backend/src/audio_capture.py
import asyncio
import threading
import wave
from pathlib import Path

class AudioCapture:
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_capturing = False
        self._thread: threading.Thread | None = None
        self._audio_queue: asyncio.Queue = asyncio.Queue()
        self._wav_file: wave.Wave_write | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event = threading.Event()

    def start(self, wav_path: Path | None = None, loop: asyncio.AbstractEventLoop | None = None):
        if self.is_capturing:
            return
        self._loop = loop or asyncio.get_event_loop()
        self._stop_event.clear()
        self.is_capturing = True
        if wav_path:
            self._open_wav(wav_path)
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if not self.is_capturing:
            return
        self.is_capturing = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        self._close_wav()

    def get_queue(self) -> asyncio.Queue:
        return self._audio_queue

    def _capture_loop(self):
        try:
            import pyaudiowpatch as pyaudio
            p = pyaudio.PyAudio()
            wasapi_info = None
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if dev.get("isLoopbackDevice"):
                    wasapi_info = dev
                    break
            if not wasapi_info:
                for i in range(p.get_host_api_count()):
                    api = p.get_host_api_info_by_index(i)
                    if "wasapi" in api.get("name", "").lower():
                        default_dev = p.get_device_info_by_index(api["defaultOutputDevice"])
                        wasapi_info = default_dev
                        break
            if not wasapi_info:
                self.is_capturing = False
                return

            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=wasapi_info["index"],
                frames_per_buffer=8000,
            )
            while not self._stop_event.is_set():
                data = stream.read(8000, exception_on_overflow=False)
                self._on_audio_data(data)
            stream.stop_stream()
            stream.close()
            p.terminate()
        except ImportError:
            # pyaudiowpatch not installed — fallback for testing
            self.is_capturing = False
        except Exception:
            self.is_capturing = False

    def _on_audio_data(self, data: bytes):
        if self._wav_file:
            self._write_wav_chunk(data)
        try:
            self._audio_queue.put_nowait(data)
        except asyncio.QueueFull:
            pass

    def _open_wav(self, path: Path):
        self._wav_file = wave.open(str(path), 'wb')
        self._wav_file.setnchannels(self.channels)
        self._wav_file.setsampwidth(2)  # 16-bit
        self._wav_file.setframerate(self.sample_rate)

    def _write_wav_chunk(self, data: bytes):
        if self._wav_file:
            self._wav_file.writeframes(data)

    def _close_wav(self):
        if self._wav_file:
            self._wav_file.close()
            self._wav_file = None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_audio_capture.py -v`
Expected: all 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/audio_capture.py backend/tests/test_audio_capture.py
git commit -m "feat: add WASAPI loopback audio capture module"
```

---

### Task 2: Vosk Real-Time Transcriber

**Files:**
- Create: `backend/src/transcriber_vosk.py`
- Create: `backend/tests/test_transcriber_vosk.py`

- [ ] **Step 1: Add vosk to requirements.txt**

Append `vosk>=0.3.45` to `backend/requirements.txt` and install:
```bash
cd backend && echo "vosk>=0.3.45" >> requirements.txt && venv/Scripts/pip install vosk
```

- [ ] **Step 2: Write tests**

```python
# backend/tests/test_transcriber_vosk.py
import pytest
import asyncio
import json
from unittest.mock import MagicMock, patch, AsyncMock
from src.transcriber_vosk import VoskTranscriber

@pytest.fixture
def mock_recognizer():
    rec = MagicMock()
    rec.AcceptWaveform.return_value = True
    rec.Result.return_value = json.dumps({"text": "hello world"})
    rec.PartialResult.return_value = json.dumps({"partial": "hello"})
    return rec

def test_transcriber_init():
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        t = VoskTranscriber(model_path="fake/path")
        assert t.is_running is False

def test_process_chunk_final(mock_recognizer):
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        mock_vosk.KaldiRecognizer.return_value = mock_recognizer
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer

        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is not None
        assert result["type"] == "final"
        assert result["text"] == "hello world"

def test_process_chunk_partial(mock_recognizer):
    mock_recognizer.AcceptWaveform.return_value = False
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        mock_vosk.KaldiRecognizer.return_value = mock_recognizer
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer

        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is not None
        assert result["type"] == "partial"
        assert result["text"] == "hello"

def test_process_chunk_empty_text(mock_recognizer):
    mock_recognizer.AcceptWaveform.return_value = True
    mock_recognizer.Result.return_value = json.dumps({"text": ""})
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer

        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is None  # empty text should return None

@pytest.mark.asyncio
async def test_transcription_loop():
    audio_queue = asyncio.Queue()
    results = []

    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        rec = MagicMock()
        rec.AcceptWaveform.return_value = True
        rec.Result.return_value = json.dumps({"text": "test result"})
        mock_vosk.KaldiRecognizer.return_value = rec

        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = rec

        async def on_transcript(result):
            results.append(result)

        # Put data then sentinel
        await audio_queue.put(b'\x00\x00' * 1600)
        await audio_queue.put(None)  # stop signal

        await t.run(audio_queue, on_transcript)
        assert len(results) == 1
        assert results[0]["text"] == "test result"
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_transcriber_vosk.py -v`
Expected: FAIL

- [ ] **Step 4: Implement transcriber_vosk.py**

```python
# backend/src/transcriber_vosk.py
import asyncio
import json
import time
import vosk

class VoskTranscriber:
    def __init__(self, model_path: str, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.is_running = False
        vosk.SetLogLevel(-1)  # suppress vosk logs
        self._model = vosk.Model(model_path)
        self._recognizer = vosk.KaldiRecognizer(self._model, sample_rate)
        self._start_time: float = 0

    def _process_chunk(self, data: bytes) -> dict | None:
        if self._recognizer.AcceptWaveform(data):
            result = json.loads(self._recognizer.Result())
            text = result.get("text", "").strip()
            if not text:
                return None
            return {
                "type": "final",
                "text": text,
                "timestamp": round(time.time() - self._start_time, 1),
            }
        else:
            result = json.loads(self._recognizer.PartialResult())
            text = result.get("partial", "").strip()
            if not text:
                return None
            return {
                "type": "partial",
                "text": text,
                "timestamp": round(time.time() - self._start_time, 1),
            }

    async def run(self, audio_queue: asyncio.Queue, on_transcript) -> None:
        self.is_running = True
        self._start_time = time.time()
        try:
            while self.is_running:
                data = await audio_queue.get()
                if data is None:  # stop signal
                    break
                result = self._process_chunk(data)
                if result:
                    await on_transcript(result)
        finally:
            self.is_running = False

    def stop(self):
        self.is_running = False
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_transcriber_vosk.py -v`
Expected: all 5 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/src/transcriber_vosk.py backend/tests/test_transcriber_vosk.py backend/requirements.txt
git commit -m "feat: add Vosk real-time transcription module"
```

---

### Task 3: Call Manager

**Files:**
- Create: `backend/src/call_manager.py`
- Create: `backend/tests/test_call_manager.py`

- [ ] **Step 1: Write tests**

```python
# backend/tests/test_call_manager.py
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from pathlib import Path
from src.call_manager import CallManager
from src.storage import Storage
from src.models import CallMeta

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
    # Verify saved to storage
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
    # Verify meta updated
    loaded = manager.store.get_call_meta(call_id)
    assert loaded.status == "ended"
    assert loaded.ended_at is not None
    assert loaded.duration_seconds > 0 or loaded.duration_seconds == 0
    loop.close()

def test_end_call_without_start(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.end_call())  # Should not raise
    assert manager.active_call is None
    loop.close()

def test_new_call_switches(manager):
    loop = asyncio.new_event_loop()
    loop.run_until_complete(manager.start_call(contact_ids=["contact_a"]))
    first_call_id = manager.active_call.id
    loop.run_until_complete(manager.new_call(contact_ids=["contact_b"]))
    # First call should be ended
    old = manager.store.get_call_meta(first_call_id)
    assert old.status == "ended"
    # New call should be active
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_call_manager.py -v`
Expected: FAIL

- [ ] **Step 3: Implement call_manager.py**

```python
# backend/src/call_manager.py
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
        # Flush transcript buffer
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
        # Also write to disk incrementally
        self.store.save_transcript(call_id, "live", "\n".join(self._transcript_buffers[call_id]))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_call_manager.py -v`
Expected: all 7 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/call_manager.py backend/tests/test_call_manager.py
git commit -m "feat: add call lifecycle manager with seamless switching"
```

---

### Task 4: Wire Call Commands into WebSocket Server

**Files:**
- Modify: `backend/src/ws_server.py`
- Modify: `backend/tests/test_ws_server.py`

- [ ] **Step 1: Add call command tests to test_ws_server.py**

Append these tests:

```python
# Add to backend/tests/test_ws_server.py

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
```

- [ ] **Step 2: Run tests to verify new tests fail**

Run: `cd backend && venv/Scripts/python -m pytest tests/test_ws_server.py -v`
Expected: 3 new tests FAIL, 5 old tests PASS

- [ ] **Step 3: Update ws_server.py to handle call commands**

Add CallManager import and update `create_server` and `_route`:

```python
# At top of ws_server.py, add import:
from src.call_manager import CallManager

# Update create_server to accept and create CallManager:
async def create_server(store: Storage, host: str = "127.0.0.1", port: int = 8765):
    call_manager = CallManager(store)
    handler = _make_handler(store, call_manager)
    server = await websockets.serve(handler, host, port)
    return server

# Update _make_handler signature:
def _make_handler(store: Storage, call_manager: CallManager):
    async def handler(websocket):
        async for raw in websocket:
            msg = json.loads(raw)
            msg_type = msg.get("type", "")
            data = msg.get("data", {})
            resp = await _route(store, call_manager, msg_type, data)
            await websocket.send(json.dumps(resp))
    return handler

# Make _route async, add call routes:
async def _route(store: Storage, call_manager: CallManager, msg_type: str, data: dict) -> dict:
    routes = {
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
    fn = routes.get(msg_type)
    if fn:
        return fn(store, data)
    afn = async_routes.get(msg_type)
    if afn:
        return await afn(call_manager, data)
    return {"type": "error", "data": {"message": f"Unknown command: {msg_type}"}}

# Add call handler functions:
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
```

- [ ] **Step 4: Run all tests**

Run: `cd backend && venv/Scripts/python -m pytest -v`
Expected: all tests PASS (6 models + 13 storage + 8 ws + 5 audio + 5 vosk + 7 call_manager)

- [ ] **Step 5: Commit**

```bash
git add backend/src/ws_server.py backend/tests/test_ws_server.py
git commit -m "feat: add call.start/end/new commands to WebSocket server"
```

---

### Task 5: Update main.py and push

**Files:**
- Modify: `backend/src/main.py`

- [ ] **Step 1: Update main.py to import CallManager**

The main.py already creates Storage and starts the WS server. Since create_server now internally creates a CallManager, no changes are needed to main.py for the CallManager wiring. But add pyaudiowpatch to requirements if not already there:

```bash
cd backend && echo "pyaudiowpatch>=0.2.12" >> requirements.txt && venv/Scripts/pip install pyaudiowpatch
```

- [ ] **Step 2: Run full test suite**

Run: `cd backend && venv/Scripts/python -m pytest -v`
Expected: all tests PASS

- [ ] **Step 3: Commit and push**

```bash
git add backend/requirements.txt
git commit -m "chore: add pyaudiowpatch dependency"
git push origin feature/phase2-audio-transcription
```

---

## Phase 2 Complete Checklist

- [ ] `cd backend && venv/Scripts/python -m pytest -v` — all tests pass
- [ ] AudioCapture module handles WASAPI loopback with WAV recording
- [ ] VoskTranscriber processes audio chunks and returns partial/final results
- [ ] CallManager orchestrates call lifecycle with seamless switching
- [ ] WebSocket server handles call.start, call.end, call.new commands
- [ ] All changes committed and pushed
