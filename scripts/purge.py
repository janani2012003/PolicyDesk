"""Erase question text older than the retention period. Run daily from a scheduler."""

import argparse
import time

from dotenv import load_dotenv

from app.config import load_settings
from app.db import Database
from app.retention import purge_old_text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=90)
    days = parser.parse_args().days
    load_dotenv()
    database = Database(load_settings().database_path)
    print(f"Erased text from {purge_old_text(database, days, time.time())} old records.")


if __name__ == "__main__":
    main()
