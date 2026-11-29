"""Run Studio on IPv4 loopback."""
import argparse

import uvicorn

from studio.app import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be in 1024–65535")
    uvicorn.run(create_app(port=args.port), host="127.0.0.1", port=args.port,
                proxy_headers=False, access_log=False, server_header=False)


if __name__ == "__main__":
    main()
