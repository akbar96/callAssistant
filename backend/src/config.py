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
