
import sys
import json
from pathlib import Path

import requests


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

from scripts.kill_collector import get_event_timestamp


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_LIMIT = 51

SERVERS = {
    "eu": "https://gameinfo-ams.albiononline.com/api/gameinfo",
    "na": "https://gameinfo.albiononline.com/api/gameinfo",
    "asia": "https://gameinfo-sgp.albiononline.com/api/gameinfo",
}

OUTPUT_DIR = Path(__file__).resolve().parent / "Data" / "Output"
OUTPUT_FILE = OUTPUT_DIR / "test_killdata.json"


# --------------------------------------------------
# FETCH EVENTS
# --------------------------------------------------

def fetch_events(server, api_url):

    print(f"\n[{server.upper()}] Fetching events...")

    try:
        response = requests.get(
            f"{api_url}/events",
            params={"limit": API_LIMIT},
            timeout=30
        )

        response.raise_for_status()

        events = response.json()

        if not isinstance(events, list):
            print(f"[{server.upper()}] Invalid API response.")
            return []

        print(f"[{server.upper()}] Received: {len(events)}")

        return events

    except requests.RequestException as error:
        print(f"[{server.upper()}] API ERROR: {error}")
        return []


# --------------------------------------------------
# TEST KILL DATA
# --------------------------------------------------

def test_getkilldata():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for server, api_url in SERVERS.items():

        events = fetch_events(server, api_url)

        for event in events:

            if not isinstance(event, dict):
                continue

            timestamp = get_event_timestamp(event)

            if timestamp is None:
                continue

            # Save exactly one complete raw event.
            with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
                json.dump(
                    event,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            print("\n" + "=" * 60)
            print("KILL DATA TEST COMPLETED")
            print(f"Server: {server.upper()}")
            print(f"Event ID: {event.get('EventId')}")
            print(f"Timestamp: {timestamp}")
            print(f"Output: {OUTPUT_FILE}")
            print("=" * 60)

            return

    print("\n[ERROR] No event with a valid timestamp found.")
    print("No output file was created.")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    test_getkilldata()
