
import json
import requests

from datetime import datetime, timezone
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "Data" / "KillData"

API_LIMIT = 51

SERVERS = {
    "eu": "https://gameinfo-ams.albiononline.com/api/gameinfo",
    "na": "https://gameinfo.albiononline.com/api/gameinfo",
    "asia": "https://gameinfo-sgp.albiononline.com/api/gameinfo"
}

FIGHT_TYPES = [
    "1vs1",
    "2vs2",
    "others"
]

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
# DAILY DATABASE
# --------------------------------------------------

def get_current_date():

    return datetime.now(timezone.utc).date().isoformat()


def get_database_file():

    current_date = get_current_date()

    return DATA_DIR / f"kills.{current_date}.json"


def get_database_date(file_path):

    prefix = "kills."
    suffix = ".json"
    filename = file_path.name

    if not filename.startswith(prefix) or not filename.endswith(suffix):
        raise ValueError(f"Invalid kill database filename: {filename}")

    database_date = filename[len(prefix):-len(suffix)]

    try:
        return datetime.fromisoformat(database_date).date().isoformat()
    except ValueError as error:
        raise ValueError(
            f"Invalid date in kill database filename: {filename}"
        ) from error


def create_empty_database(database_date=None):

    if database_date is None:
        database_date = get_current_date()

    database = {
        server: {
            fight_type: []
            for fight_type in FIGHT_TYPES
        }
        for server in SERVERS
    }

    database["info"] = {
        "date": database_date,
        "matrix": False
    }

    return database


def load_database(file_path):

    database_date = get_database_date(file_path)

    if not file_path.exists():
        print("[DATABASE] Creating new daily database.")
        return create_empty_database(database_date)

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Kill database must contain a JSON object.")

    info = data.get("info")
    metadata_changed = not isinstance(info, dict)
    if not isinstance(info, dict):
        info = {}
        data["info"] = info

    if info.get("date") != database_date:
        metadata_changed = True
    info["date"] = database_date
    if not isinstance(info.get("matrix"), bool):
        metadata_changed = True
        info["matrix"] = False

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

    if metadata_changed:
        save_database(file_path, data)

    return data


def save_database(file_path, data):

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = file_path.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            separators=(",", ":"),
            ensure_ascii=False
        )

    temp_file.replace(file_path)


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
# TIMESTAMP
# --------------------------------------------------

import re


def parse_event_date(value):

    if value is None:
        return None

    try:

        if isinstance(value, (int, float)):

            timestamp = float(value)

            # Milliseconds -> seconds
            if abs(timestamp) >= 10_000_000_000:
                timestamp /= 1000

            return datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc
            ).date()

        if isinstance(value, str):

            value = value.strip()

            if not value:
                return None

            # Handle Unix timestamps stored as strings
            try:
                return parse_event_date(float(value))
            except ValueError:
                pass

            # Handle ISO timestamps with nanosecond precision.
            # Python datetime supports a maximum of 6 fractional digits.
            value = re.sub(
                r"(\.\d{6})\d+",
                r"\1",
                value
            )

            # Convert Z to an explicit UTC offset
            value = value.replace("Z", "+00:00")

            parsed = datetime.fromisoformat(value)

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)

            return parsed.astimezone(timezone.utc).date()

    except (
        ValueError,
        TypeError,
        OverflowError,
        OSError
    ):
        return None

    return None


def get_event_timestamp(event):

    timestamp = get_value(
        event,
        "TimeStamp",
        "Timestamp",
        "timestamp"
    )

    parsed_date = parse_event_date(timestamp)

    if parsed_date is None:
        return None

    return parsed_date.isoformat()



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
            f"Total stored today: {total_stored}"
        )

        return total_new

    except requests.RequestException as error:

        print(f"[{server.upper()}] API error: {error}")

        return 0

    except (ValueError, TypeError, KeyError) as error:

        print(f"[{server.upper()}] Data error: {error}")

        return 0


# --------------------------------------------------
# COLLECT ALL SERVERS
# --------------------------------------------------

def collect_all_servers():

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    database_file = get_database_file()

    print("=" * 60)
    print("              ALBION KILL COLLECTOR")
    print("=" * 60)

    print(f"Date (UTC): {get_current_date()}")
    print(f"Database: {database_file}")
    print("Retention: Disabled")
    print("Excluded equipment tiers: T2 and T3")
    print("Ignored equipment slots: Bag and Mount")

    database = load_database(database_file)

    total_new = 0

    for server, api_url in SERVERS.items():

        new_kills = collect_server(
            server,
            api_url,
            database
        )

        total_new += new_kills

    if total_new > 0 or not database_file.exists():

        print("\n[COLLECTOR] Saving daily database...")

        database.setdefault("info", {})["matrix"] = False

        save_database(
            database_file,
            database
        )

    else:

        print("\n[COLLECTOR] No new kills. Database unchanged.")

    print(f"\n[COLLECTOR] New kills: {total_new}")
    print(f"[COLLECTOR] Database: {database_file.name}")

    return total_new


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    collect_all_servers()
