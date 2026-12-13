
import json
import requests

from datetime import date, datetime, timedelta, timezone
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Data" / "KillData"
KILLDATA_FILE = DATA_DIR / "kills.json"

API_LIMIT = 51
RETENTION_DAYS = 60

SERVERS = {
    "eu": "https://gameinfo-ams.albiononline.com/api/gameinfo",
    "na": "https://gameinfo.albiononline.com/api/gameinfo",
    "asia": "https://gameinfo-sgp.albiononline.com/api/gameinfo"
}

FIGHT_TYPES = ["1vs1", "2vs2", "others"]

# Bag and Mount intentionally removed.
GEAR_SLOTS = [
    "MainHand",
    "OffHand",
    "Head",
    "Armor",
    "Shoes",
    "Cape",
    "Potion",
    "Food"
]

EXCLUDED_TIERS = ("T2_", "T3_")


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def create_empty_database():
    return {
        server: {
            fight_type: []
            for fight_type in FIGHT_TYPES
        }
        for server in SERVERS
    }


def load_database():

    if not KILLDATA_FILE.exists():
        return create_empty_database()

    with open(KILLDATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Kill database must contain a JSON object.")

    for server in SERVERS:

        if server not in data:
            data[server] = {}

        if not isinstance(data[server], dict):
            raise ValueError(
                f"Invalid database structure for server: {server}"
            )

        for fight_type in FIGHT_TYPES:

            if fight_type not in data[server]:
                data[server][fight_type] = []

            if not isinstance(data[server][fight_type], list):
                raise ValueError(
                    f"Invalid category: {server}/{fight_type}"
                )

    return data


def save_database(data):

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    temp_file = KILLDATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            separators=(",", ":"),
            ensure_ascii=False
        )

    temp_file.replace(KILLDATA_FILE)


# --------------------------------------------------
# TIMESTAMPS / 30-DAY RETENTION
# --------------------------------------------------

def parse_event_date(value):
    """
    Converts a timestamp into a date.

    Supports:
    - YYYY-MM-DD
    - ISO timestamps, including Albion's 9-digit fractions
    - Unix timestamps in seconds
    - Unix timestamps in milliseconds

    Only the UTC calendar date is retained.
    """

    if value is None:
        return None

    try:

        if isinstance(value, (int, float)):
            timestamp = float(value)

            if timestamp > 10_000_000_000:
                timestamp /= 1000

            return datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc
            ).date()

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            # Handle numeric timestamps stored as strings.
            try:
                timestamp = float(value)

                if timestamp > 10_000_000_000:
                    timestamp /= 1000

                return datetime.fromtimestamp(
                    timestamp,
                    tz=timezone.utc
                ).date()

            except ValueError:
                pass

            # ISO timestamps and existing YYYY-MM-DD values.
            # Only the first 10 characters are needed.
            return date.fromisoformat(value[:10])

    except (ValueError, TypeError, OverflowError, OSError):
        return None

    return None


def get_event_timestamp(event):
    """
    Extracts the Albion event date.

    Albion uses the top-level field 'TimeStamp'.
    Returns YYYY-MM-DD.
    """

    timestamp = get_value(
        event,
        "timestamp",
        "TimeStamp",
        "Timestamp"
    )

    parsed_date = parse_event_date(timestamp)

    if parsed_date is None:
        return None

    return parsed_date.isoformat()


def remove_expired_kills(database, cutoff_date):
    """
    Removes kills older than the cutoff date.

    Existing full ISO timestamps are supported and automatically
    normalized to dates when evaluated.

    Entries without a valid timestamp are removed.
    """

    removed = 0

    for server in SERVERS:

        for fight_type in FIGHT_TYPES:

            valid_kills = []

            for kill in database[server][fight_type]:

                if not isinstance(kill, dict):
                    removed += 1
                    continue

                kill_date = parse_event_date(
                    kill.get("timestamp")
                )

                if kill_date is None or kill_date < cutoff_date:
                    removed += 1
                    continue

                # Normalize old timestamps to YYYY-MM-DD.
                kill["timestamp"] = kill_date.isoformat()

                valid_kills.append(kill)

            database[server][fight_type] = valid_kills

    if removed > 0:
        print(
            f"[DATABASE] Removed {removed} expired or "
            f"undated kills."
        )

    return removed


# --------------------------------------------------
# DATABASE CLEANUP
# --------------------------------------------------

def remove_unused_gear_slots(database):
    """
    Remove Bag and Mount from existing stored kills.
    Returns True if the database was changed.
    """

    changed = False

    for server in SERVERS:

        for fight_type in FIGHT_TYPES:

            for kill in database[server][fight_type]:

                if not isinstance(kill, dict):
                    continue

                killer = kill.get("killer")

                if not isinstance(killer, dict):
                    continue

                gear = killer.get("gear")

                if not isinstance(gear, dict):
                    continue

                for slot in ("Bag", "Mount"):

                    if slot in gear:
                        del gear[slot]
                        changed = True

    if changed:
        print("[DATABASE] Removed old Bag and Mount entries.")

    return changed


# --------------------------------------------------
# DATA HELPERS
# --------------------------------------------------

def get_value(data, *keys, default=None):

    if not isinstance(data, dict):
        return default

    normalized = {
        str(key).lower(): value
        for key, value in data.items()
    }

    for key in keys:

        value = normalized.get(key.lower())

        if value is not None:
            return value

    return default


def get_item_id(item):

    if not isinstance(item, dict):
        return None

    return get_value(item, "Type")


def get_equipment(player):

    equipment = get_value(
        player,
        "Equipment",
        default={}
    )

    return {
        slot: get_item_id(
            get_value(equipment, slot)
        )
        for slot in GEAR_SLOTS
    }


def get_weapon_id(player):

    equipment = get_value(
        player,
        "Equipment",
        default={}
    )

    main_hand = get_value(
        equipment,
        "MainHand",
        default={}
    )

    return get_item_id(main_hand)


# --------------------------------------------------
# TIER FILTER
# --------------------------------------------------

def has_low_tier_gear(player):
    """
    Returns True if the player has any T2 or T3 item
    in the equipment slots we actually track.

    Bag and Mount are intentionally ignored.
    """

    equipment = get_value(
        player,
        "Equipment",
        default={}
    )

    for slot in GEAR_SLOTS:

        item = get_value(equipment, slot)
        item_id = get_item_id(item)

        if not item_id:
            continue

        if item_id.startswith(EXCLUDED_TIERS):
            return True

    return False


# --------------------------------------------------
# FIGHT CLASSIFICATION
# --------------------------------------------------

def classify_fight(event):

    participants = get_value(
        event,
        "NumberOfParticipants"
    )

    group_members = get_value(
        event,
        "GroupMemberCount"
    )

    if participants == 1 and group_members == 1:
        return "1vs1"

    if participants == 2 and group_members == 2:
        return "2vs2"

    return "others"


# --------------------------------------------------
# KILL VALIDATION
# --------------------------------------------------

def is_valid_kill(event):

    if not isinstance(event, dict):
        return False

    event_type = get_value(
        event,
        "Type",
        default="KILL"
    )

    killer = get_value(event, "Killer")
    victim = get_value(event, "Victim")
    event_id = get_value(event, "EventId")

    if (
        event_type != "KILL"
        or not isinstance(killer, dict)
        or not isinstance(victim, dict)
        or event_id is None
    ):
        return False

    if has_low_tier_gear(killer):
        return False

    if has_low_tier_gear(victim):
        return False

    return True


# --------------------------------------------------
# KILL DATA
# --------------------------------------------------

def get_kill_data(event, timestamp):

    killer = get_value(
        event,
        "Killer",
        default={}
    )

    victim = get_value(
        event,
        "Victim",
        default={}
    )

    return {
        "eventID": get_value(event, "EventId"),
        "timestamp": timestamp,

        "killer": {
            "ip": get_value(
                killer,
                "AverageItemPower"
            ),
            "weapon": get_weapon_id(killer),
            "gear": get_equipment(killer)
        },

        "victim": {
            "ip": get_value(
                victim,
                "AverageItemPower"
            ),
            "weapon": get_weapon_id(victim)
        }
    }


# --------------------------------------------------
# COLLECTOR
# --------------------------------------------------

def collect_server(server, api_url, database):

    print(f"\n[{server.upper()}] Fetching latest kills...")

    try:

        response = requests.get(
            f"{api_url}/events",
            params={"limit": API_LIMIT},
            timeout=30
        )

        response.raise_for_status()

        events = response.json()

        if not isinstance(events, list):
            raise ValueError("Unexpected API response.")

        existing_ids = {
            str(kill["eventID"])
            for fight_type in FIGHT_TYPES
            for kill in database[server][fight_type]
            if (
                isinstance(kill, dict)
                and kill.get("eventID") is not None
            )
        }

        new_counts = {
            fight_type: 0
            for fight_type in FIGHT_TYPES
        }

        excluded_low_tier = 0
        missing_timestamps = 0

        for event in events:

            if not isinstance(event, dict):
                continue

            event_id = get_value(event, "EventId")

            if event_id is None:
                continue

            event_id_string = str(event_id)

            if event_id_string in existing_ids:
                continue

            if not is_valid_kill(event):

                killer = get_value(event, "Killer")
                victim = get_value(event, "Victim")

                if (
                    isinstance(killer, dict)
                    and isinstance(victim, dict)
                    and (
                        has_low_tier_gear(killer)
                        or has_low_tier_gear(victim)
                    )
                ):
                    excluded_low_tier += 1

                continue

            # Store only YYYY-MM-DD.
            timestamp = get_event_timestamp(event)

            if timestamp is None:
                missing_timestamps += 1

            fight_type = classify_fight(event)

            kill_data = get_kill_data(
                event,
                timestamp
            )

            database[server][fight_type].append(kill_data)

            existing_ids.add(event_id_string)

            new_counts[fight_type] += 1

        total_new = sum(new_counts.values())

        total_stored = sum(
            len(database[server][fight_type])
            for fight_type in FIGHT_TYPES
        )

        print(
            f"[{server.upper()}] "
            f"Received: {len(events)} | "
            f"New: {total_new} | "
            f"Excluded T2/T3: {excluded_low_tier} | "
            f"Missing timestamps: {missing_timestamps} | "
            f"1v1: {new_counts['1vs1']} | "
            f"2v2: {new_counts['2vs2']} | "
            f"Others: {new_counts['others']} | "
            f"Total stored: {total_stored}"
        )

        return total_new

    except requests.RequestException as error:

        print(
            f"[{server.upper()}] API error: {error}"
        )

        return 0

    except (ValueError, TypeError, KeyError) as error:

        print(
            f"[{server.upper()}] Data error: {error}"
        )

        return 0


# --------------------------------------------------
# COLLECT ALL SERVERS
# --------------------------------------------------

def collect_all_servers():

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 60)
    print("              ALBION KILL COLLECTOR")
    print("=" * 60)

    print(f"Database: {KILLDATA_FILE}")
    print(f"Retention: {RETENTION_DAYS} days")
    print("Timestamp format: YYYY-MM-DD")
    print("Excluded equipment tiers: T2 and T3")
    print("Ignored equipment slots: Bag and Mount")

    database = load_database()

    # Clean existing gear slots.
    database_changed = remove_unused_gear_slots(database)

    total_new = 0

    # 1. Collect new kills from all servers first.
    for server, api_url in SERVERS.items():

        new_kills = collect_server(
            server,
            api_url,
            database
        )

        total_new += new_kills

    # 2. Remove old kills using dates only.
    cutoff_date = (
        datetime.now(timezone.utc).date()
        - timedelta(days=RETENTION_DAYS)
    )

    removed_kills = remove_expired_kills(
        database,
        cutoff_date
    )

    database_changed = (
        database_changed
        or removed_kills > 0
        or total_new > 0
    )

    # 3. Save if anything changed.
    if database_changed:

        print("\n[COLLECTOR] Saving database...")

        save_database(database)

    else:

        print(
            "\n[COLLECTOR] No changes. Database unchanged."
        )

    print(
        f"\n[COLLECTOR] New kills: {total_new}"
    )

    print(
        f"[COLLECTOR] Removed expired/undated kills: "
        f"{removed_kills}"
    )

    return total_new


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    collect_all_servers()
