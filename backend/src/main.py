import asyncio
from src.ws_server import start_server

def main():
    asyncio.run(start_server())

if __name__ == "__main__":
    main()
