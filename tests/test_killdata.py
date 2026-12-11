
import json
from pathlib import Path

import requests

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

OUTPUT_DIR = Path(__file__).resolve().parent / "Data" / "Debug"

# Number of complete raw events to print/save per server
MAX_SAMPLES = 3


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def get_timestamp_candidates(event):
    """Find fields that might contain a timestamp."""

    candidates = {}

    for key, value in event.items():
        key_lower = key.lower()

        if "time" in key_lower or "date" in key_lower:
            candidates[key] = value

    return candidates


def fetch_events(server, api_url):
    print(f"\n{'=' * 70}")
    print(f"SERVER: {server.upper()}")
    print(f"{'=' * 70}")

    url = f"{api_url}/events"

    try:
        response = requests.get(
            url,
            params={"limit": API_LIMIT},
            timeout=30
        )

        print(f"HTTP Status: {response.status_code}")
        response.raise_for_status()

        events = response.json()

        if not isinstance(events, list):
            print("ERROR: API response is not a list!")
            print(json.dumps(events, indent=4))
            return []

        print(f"Received events: {len(events)}")

        return events

    except requests.RequestException as error:
        print(f"REQUEST ERROR: {error}")
        return []


# --------------------------------------------------
# TEST
# --------------------------------------------------

def test_getkilldata():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for server, api_url in SERVERS.items():

        events = fetch_events(server, api_url)

        if not events:
            continue

        valid_events = []
        missing_events = []

        for event in events:

            # Use the same timestamp extraction as the collector
            timestamp = get_event_timestamp(event)

            if timestamp is None:
                missing_events.append(event)
            else:
                valid_events.append({
                    "event": event,
                    "parsed_timestamp": timestamp
                })

        print("\nRESULTS")
        print(f"Valid timestamps:   {len(valid_events)}")
        print(f"Missing timestamps: {len(missing_events)}")

        # Show one correctly parsed event
        if valid_events:
            print("\n--- VALID EVENT EXAMPLE ---")

            print(json.dumps(
                valid_events[0],
                indent=4,
                ensure_ascii=False
            ))

        # Show complete raw events that failed timestamp extraction
        if missing_events:

            print("\n--- MISSING TIMESTAMP EVENTS ---")

            samples = missing_events[:MAX_SAMPLES]

            for index, event in enumerate(samples, start=1):

                print(f"\nMISSING EVENT {index}")
                print(f"Event ID: {event.get('EventId', event.get('eventId', 'UNKNOWN'))}")

                print("Available keys:")
                print(list(event.keys()))

                print("Possible timestamp fields:")
                print(json.dumps(
                    get_timestamp_candidates(event),
                    indent=4,
                    ensure_ascii=False
                ))

                print("Complete raw API event:")
                print(json.dumps(
                    event,
                    indent=4,
                    ensure_ascii=False
                ))

            # Save the complete missing events for later inspection
            output_file = OUTPUT_DIR / f"missing_timestamp_{server}.json"

            with open(output_file, "w", encoding="utf-8") as file:
                json.dump(
                    samples,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            print(f"\nSaved raw samples to: {output_file}")

        print("\n" + "-" * 70)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    test_getkilldata()
