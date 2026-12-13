from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converter.registry import route_capabilities


def main() -> int:
    parser = argparse.ArgumentParser(description="DocuConvert conversion engine")
    parser.add_argument("--capabilities", action="store_true", help="Print currently available conversion routes")
    parser.add_argument("--init-database", action="store_true", help="Create the private SQLite database and schema")
    arguments = parser.parse_args()
    if arguments.init_database:
        from converter.worker import connect

        connection = connect()
        connection.close()
        print("DocuConvert database initialized.")
        return 0
    if arguments.capabilities:
        json.dump({"routes": route_capabilities()}, sys.stdout)
        sys.stdout.write("\n")
        return 0
    parser.error("Use --capabilities, --init-database, or run converter/worker.py to process queued jobs.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
