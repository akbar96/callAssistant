# Call Assistant — Design Spec

**Date:** 2026-04-03
**Status:** Draft
**Project:** callAssistant

---

## Overview

Call Assistant is a Windows desktop application that captures live audio from any voice/video call (Teams, Google Meet, Zoom, etc.), transcribes it in real-time, stores full call history locally, and extracts key insights using a local LLM. All processing happens on-device — no cloud APIs, no token costs.

### Goals

- Transcribe all incoming/outgoing calls in real-time with a live sidebar
- Store complete call history as browsable flat files on the user's machine
- Extract action items, decisions, key facts, and sentiment from every call
- Provide per-contact context so the user walks into every call informed
- Single-installer setup — no manual dependency management
- Polished, daily-driver UI that feels like Notion/Linear, not a dev tool

### Non-Goals

- Speaker diarization (data model supports it for future addition)
- Per-app audio isolation (captures system audio; virtual audio device not required)
- Cloud sync or multi-device sharing
- Calendar integration (future-ready hook point only)

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│                 Electron App                     │
│  ┌───────────┐  ┌────────────┐  ┌────────────┐  │
│  │ Live Panel │  │ Call History│  │  Contacts  │  │
│  │ (sidebar)  │  │  Browser   │  │  Manager   │  │
│  └─────┬─────┘  └─────┬──────┘  └─────┬──────┘  │
│        └───────────────┼───────────────┘         │
│                   WebSocket                      │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────┐
│              Python Backend Service              │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │  Audio   │  │  Vosk    │  │  whisper.cpp  │  │
│  │ Capture  │→ │ Realtime │  │  Post-call    │  │
│  │ (WASAPI) │  │  STT     │  │  Refinement   │  │
│  └──────────┘  └──────────┘  └───────────────┘  │
│  ┌──────────┐  ┌──────────────────────────────┐  │
│  │  Ollama  │  │  File Storage Manager        │  │
│  │  LLM     │  │  (JSON/MD per call)          │  │
│  └──────────┘  └──────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

### Component Responsibilities

**Electron App** — UI shell. Renders all views (live panel, call history, contacts). Spawns and manages the Python backend as a child process. Communicates exclusively over a local WebSocket.

**Python Backend Service** — All audio, ML, and data logic. Runs as a single process with async task management. Exposes a WebSocket server on a local port.

**Ollama** — Managed as a separate subprocess by the Python backend. Started on demand when insight extraction is needed, shut down when idle to conserve resources.

### Communication Protocol

All communication is over a single WebSocket connection (localhost).

**Real-time events (backend → frontend):**
- `transcript.partial` — in-progress Vosk recognition (updates live)
- `transcript.final` — completed Vosk segment (appended to transcript)
- `call.processing` — post-call pipeline status updates
- `call.insights_ready` — extraction complete, insights available

**Commands (frontend → backend):**
- `call.start` — begin audio capture and transcription
- `call.end` — stop capture, trigger post-call pipeline
- `call.new` — end current call and immediately start a new one (seamless switch)
- `contacts.list` / `contacts.get` / `contacts.upsert`
- `calls.list` / `calls.get` / `calls.search`
- `settings.get` / `settings.update`

---

## Audio Capture & Transcription Pipeline

### Real-Time (During Call)

1. **Audio capture** via Windows WASAPI loopback using `pyaudiowpatch` or `sounddevice`. Captures system audio output (whatever plays through speakers/headphones).
2. Audio is chunked into ~0.5s buffers and fed to **Vosk** (English model, CPU-only).
3. Vosk returns partial and final transcript segments. Partials update the live UI; finals are appended to the persistent transcript.
4. Raw audio is simultaneously written to a temporary WAV file for post-call processing.

### Post-Call Refinement

1. When a call ends, the raw WAV is queued for **whisper.cpp** processing (base or small English model, CPU mode).
2. Whisper produces a higher-quality transcript that replaces the Vosk version as the "final" transcript.
3. The Vosk transcript is retained as `transcript_live.md` for reference.
4. On the 2012-era target hardware, expect processing time of roughly 0.5-1x the call duration for the base model.

### Insight Extraction

1. After the Whisper transcript is ready, it is sent to **Ollama** running a small local LLM (Phi-3 mini 3.8B or Llama 3.2 3B — selected during install based on available RAM).
2. The LLM receives a structured prompt including: the full transcript, the list of contacts on the call, and extraction instructions.
3. Extracted data:
   - **Action items**: tasks someone committed to, with attribution where possible
   - **Decisions**: agreements, conclusions reached
   - **Key facts**: dates, numbers, names, data points mentioned
   - **Sentiment/relationship notes**: how the call went, enthusiasm, concerns, tension
4. Results are saved to `insights.json` alongside the transcript.
5. This runs in the background — the user can start a new call or close the app while processing continues.

### Seamless Call Switching

- Clicking "New Call" in the live panel triggers `call.new` which:
  1. Saves the current call's state and metadata
  2. Splits the audio stream at the boundary — new WAV file starts
  3. Queues the ended call for post-call processing (Whisper + insights)
  4. Resets the live transcript panel and shows a fresh contact selector
- Audio capture is never interrupted — the stream is continuous, just split
- Multiple post-call jobs queue and process sequentially in the background
- A status indicator shows: "Processing 2 calls..." so the user knows work is happening

### Known Limitation

WASAPI loopback captures ALL system audio, not just the call app. If other audio sources are playing (music, videos), they get mixed into the recording and can degrade transcription quality. The practical mitigation is to avoid other audio playback during calls. Solving this without a virtual audio device is not feasible.

---

## Contact Management

### Data Model

Each contact is a JSON file in `~/CallAssistant/data/contacts/`:

```json
{
  "id": "contact_a1b2c3d4",
  "name": "Sarah Chen",
  "company": "Acme Corp",
  "email": "sarah@acme.com",
  "tags": ["client", "engineering"],
  "notes": "Leads the platform team. Prefers async follow-ups.",
  "createdAt": "2026-04-03T14:30:00Z",
  "updatedAt": "2026-04-03T14:30:00Z"
}
```

### Identification Layers (Priority Order)

1. **Manual selection** — always available. Before or during a call, the user picks from existing contacts or types a new name. Multiple contacts can be added to a single call. This is the primary and most reliable method.

2. **Name detection from transcript** — the system scans the first ~60 seconds of transcript for greeting patterns ("Hey Sarah", "Hi this is John from..."). If a match is found against existing contacts, a non-intrusive suggestion appears in the UI that the user can confirm or dismiss with one click. New names trigger a "Add as contact?" prompt.

3. **Calendar integration (future hook)** — the call `meta.json` includes a `calendarEventId` field. When calendar integration is added (via MCP or API), this field auto-populates and contacts are resolved from meeting participants. No implementation now — just the data hook.

### Cross-Referencing

- A call's `meta.json` contains an array of contact IDs (supports 1:1 and group calls)
- When viewing a contact's profile, ALL calls involving that contact are shown — both 1:1 and group
- Group calls display a badge indicating other participants
- Action items and insights are queryable per contact across all their calls
- "Prepare for call" summary aggregates: last interaction date, unresolved action items, key context from recent calls

---

## Data Storage

All data under `~/CallAssistant/`:

```
~/CallAssistant/
├── data/
│   ├── contacts/
│   │   ├── contact_a1b2c3d4.json
│   │   └── contact_e5f6g7h8.json
│   ├── calls/
│   │   ├── 2026-04-03_14-30_abcd1234/
│   │   │   ├── meta.json
│   │   │   ├── transcript_live.md
│   │   │   ├── transcript_final.md
│   │   │   ├── insights.json
│   │   │   └── audio.wav
│   │   └── 2026-04-03_16-00_efgh5678/
│   │       └── ...
│   └── config.json
├── models/
│   ├── vosk-model-en/
│   └── whisper-base.bin
├── logs/
│   └── app.log
└── CallAssistant.exe
```

### Call Metadata (`meta.json`)

```json
{
  "id": "abcd1234",
  "startedAt": "2026-04-03T14:30:00Z",
  "endedAt": "2026-04-03T15:15:00Z",
  "durationSeconds": 2700,
  "contactIds": ["contact_a1b2c3d4", "contact_e5f6g7h8"],
  "tags": ["standup", "weekly"],
  "status": "complete",
  "calendarEventId": null,
  "audioSaved": true,
  "processingState": {
    "vosk": "complete",
    "whisper": "complete",
    "insights": "complete"
  }
}
```

### Insights (`insights.json`)

```json
{
  "callId": "abcd1234",
  "extractedAt": "2026-04-03T15:20:00Z",
  "model": "phi3:mini",
  "actionItems": [
    {
      "description": "Send updated API docs to Sarah",
      "assignee": "self",
      "mentionedBy": "Sarah Chen",
      "deadline": "2026-04-04"
    }
  ],
  "decisions": [
    {
      "description": "Moving forward with PostgreSQL instead of MongoDB",
      "participants": ["Sarah Chen"]
    }
  ],
  "keyFacts": [
    {
      "fact": "Launch date moved to April 15th",
      "context": "Client requested two-week extension"
    }
  ],
  "sentiment": {
    "overall": "positive",
    "notes": "Productive meeting. Sarah expressed enthusiasm about the new API design. Minor concern raised about timeline but resolved."
  }
}
```

### Transcript Format (`transcript_final.md`)

```markdown
# Call Transcript
**Date:** 2026-04-03 14:30
**Participants:** Sarah Chen, David Park
**Duration:** 45 minutes

---

[00:00] Hey everyone, thanks for joining.

[00:05] Hi, good to be here. So about the API redesign...

[00:12] Right, so I've been thinking about the endpoint structure...
```

### Design Rationale

- **No database** — for a single user's call volume (even heavy usage: 10-15 calls/day), scanning JSON files is fast enough. Keeps the system simple, transparent, and easy to back up.
- **Markdown transcripts** — readable in any text editor, searchable with standard tools, version-control friendly.
- **Per-call folders** — easy to browse, back up individual calls, or delete unwanted recordings.
- **Audio recording is opt-in** — configurable in `config.json`. Some users may not want to store raw audio for privacy/space reasons.

---

## Electron UI

### Design Language

- **Dark theme** by default, light theme toggle
- Clean, minimal aesthetic — inspired by Notion, Linear, Arc
- Smooth transitions: transcript lines fade in, insights appear with subtle animation
- Strong typography focus — the transcript is core content and must be highly readable
- Consistent spacing, clear visual hierarchy, muted color palette with accent colors for status/actions

### View 1: Live Call Panel (Sidebar Mode)

The primary view during calls. Compact, always-on-top, dockable to screen edge.

**Layout:**
- **Top bar**: Recording indicator (pulsing dot), call duration timer, contact selector (multi-select dropdown with search + "add new" option)
- **Main area**: Live scrolling transcript. Auto-scrolls to bottom (pinned). Scroll up to browse history — auto-scroll re-engages when scrolled back to bottom.
- **Bottom bar**: Action buttons — "Add Note" (inserts a timestamped user note into the transcript), "Flag Moment" (bookmarks the current timestamp), "New Call" (seamless switch), "End Call"
- **Resize handle**: Drag to resize width. Remembers last size/position.

### View 2: Call History

Accessed from the main app window (not sidebar mode).

**Layout:**
- **Left panel**: Chronological call list with search bar and filters (date range, contact, tags). Each entry shows: date/time, contact names, duration, processing status badge.
- **Right panel**: Selected call detail:
  - Header: contacts, date, duration, tags (editable)
  - Transcript: full text with timestamps, searchable within the call
  - Insights: collapsible sections for action items, decisions, key facts, sentiment — each with distinct icon and color
  - Actions: re-process transcript, edit contact associations, delete call

### View 3: Contacts

**Layout:**
- **Left panel**: Contact list with search and tag filter
- **Right panel**: Contact detail:
  - Profile: name, company, email, tags, notes (all editable)
  - "Prepare for Call" summary box: last call date, key takeaways from last interaction, open action items
  - Call history: all calls involving this contact (1:1 and group). Group calls show a participant badge. Sorted by date, clickable to jump to call detail.
  - Aggregated insights: all open action items across calls, filterable

### View 4: Mini/Tray Mode

- Minimizing the app sends it to the system tray
- Tray icon color indicates state: grey (idle), green (capturing), orange (processing post-call)
- Left-click tray icon: pops the live sidebar back up
- Right-click tray icon: context menu — Start Capture, Stop Capture, Open Full App, Quit
- Toast notifications for: "Call processing complete", "Insights ready for [Contact Name]"

### Seamless Call Switching UX

1. User clicks "New Call" during an active call
2. A brief transition animation: current transcript slides out, fresh panel slides in
3. Contact selector is immediately focused for quick input
4. Status bar shows: "Processing: Call with Sarah Chen (14:30)..." with a progress indicator
5. User can click the processing notification to jump to that call's detail once complete

---

## Installer & Setup

### Pre-Flight Check Screen

Before any installation begins, the setup script displays:

**System Requirements:**
- Windows 10 or 11
- 8 GB RAM minimum (16 GB recommended)
- 5 GB free disk space (application + models)
- Internet connection (for initial model download)
- No admin privileges required (installs to user space)

**Automated Checks:**
The script verifies each requirement and shows status indicators:
- Green: meets or exceeds requirement
- Yellow: meets minimum, may experience slower performance (e.g., 8 GB RAM)
- Red: does not meet requirement, cannot proceed (e.g., insufficient disk space)

The user must confirm to proceed after reviewing the results.

### Installation Steps

The user runs `setup.bat` (or `setup.ps1`) from the cloned repo:

1. **Pre-flight checks** — display requirements, run automated checks, get user confirmation
2. **Python environment** — check for Python 3.10+. If not found, install embedded Python (no system-wide install, contained within the project directory)
3. **Python dependencies** — create virtual environment, install all packages (`pyaudiowpatch`, `vosk`, `websockets`, `aiofiles`, etc.)
4. **Ollama** — download and install Ollama if not present. Pull the selected LLM model (Phi-3 mini or Llama 3.2 3B based on available RAM)
5. **Speech models** — download Vosk English model (~50MB) and whisper.cpp base model (~150MB)
6. **Electron app** — run `npm install`, then `electron-builder` to produce the packaged `.exe`
7. **Data directory** — create `~/CallAssistant/` folder structure
8. **Shortcuts** — create desktop shortcut and Start Menu entry pointing to the `.exe`

Progress is displayed for each step, with download progress bars for model downloads. The installer handles resume on network failure for large downloads.

### Post-Setup

- The `.exe` is self-contained. Double-click to launch.
- Electron spawns the Python backend and manages Ollama as child processes — no separate services to start.
- Updates: `git pull` + re-run `setup.bat` for repo users.
- Uninstall: delete the project folder and `~/CallAssistant/`. No registry entries, no system-wide changes.

---

## Technology Stack

| Component | Technology | Reason |
|-----------|-----------|--------|
| Desktop shell | Electron | Proven, polished UI capability, large ecosystem |
| Frontend framework | React + Tailwind CSS | Component-based, fast iteration, consistent styling |
| Audio capture | pyaudiowpatch (WASAPI) | Best Windows loopback audio library for Python |
| Real-time STT | Vosk | Lightweight, CPU-friendly, good enough for live display |
| Post-call STT | whisper.cpp (Python bindings) | Best open-source accuracy, runs on CPU |
| Local LLM | Ollama + Phi-3 mini / Llama 3.2 3B | Free, local, good extraction quality for size |
| Backend runtime | Python 3.10+ (asyncio) | Best ML/audio ecosystem, async WebSocket server |
| Communication | WebSocket (localhost) | Real-time bidirectional, simple protocol |
| Storage | Flat files (JSON + Markdown) | No database dependency, human-readable, easy backup |
| Packaging | electron-builder + PyInstaller | Produces distributable .exe |
| Installer | PowerShell/Batch script | Native Windows, no extra dependencies |

---

## Future Considerations (Not In Scope)

These are explicitly out of scope but the architecture accommodates them:

- **Speaker diarization** — transcript segments support an optional `speaker` field. Can be added via pyannote-audio or cloud API when hardware/budget allows.
- **Calendar integration** — `calendarEventId` field in call metadata. MCP tool or direct API integration can populate this.
- **Cloud backup/sync** — the flat-file structure is trivially sync-able via Dropbox, OneDrive, or git.
- **Auto-update** — electron-builder supports auto-update. Can be wired in once the app stabilizes.
- **Custom LLM prompts** — users could customize what insights are extracted. The extraction prompt can be made configurable.
- **Voice profiles** — storing voice embeddings per contact for future diarization-based auto-identification.
