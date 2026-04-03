import asyncio
import logging
from src.config import DATA_DIR, WS_HOST, WS_PORT, LOG_DIR
from src.storage import Storage
from src.ws_server import create_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

async def run():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    store = Storage(DATA_DIR)
    server = await create_server(store, WS_HOST, WS_PORT)
    logger.info(f"WebSocket server running on ws://{WS_HOST}:{WS_PORT}")

    try:
        await asyncio.Future()  # run forever
    finally:
        server.close()
        await server.wait_closed()

def main():
    asyncio.run(run())

if __name__ == "__main__":
    main()
