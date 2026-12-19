
import gc
import json
import sqlite3

from pathlib import Path

from scripts.item_names import normalize_weapon
from scripts.item_images import get_item_image


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

KILLDATA_DIR = BASE_DIR / "Data" / "KillData"
MATRIX_DIR = BASE_DIR / "Data" / "Matrix"

SERVERS = ["eu", "na", "asia"]

FIGHT_TYPES = ["1vs1", "2vs2", "others"]

MIN_IP_VALUES = [1200, 1300, 1400, 1500, 1600]

MAX_IP_DIFF_VALUES = [0, 100, 200, 300, 400]

GEAR_SLOTS = [
    "Head",
    "Armor",
    "Shoes",
    "OffHand",
    "Cape",
    "Bag",
    "Mount",
    "Potion",
    "Food"
]


# --------------------------------------------------
# JSON HELPERS
# --------------------------------------------------

def get_daily_files():

    if not KILLDATA_DIR.exists():
        raise FileNotFoundError(
            f"Kill database directory not found: {KILLDATA_DIR}"
        )

    files = sorted(KILLDATA_DIR.glob("kills.*.json"))

    if not files:
        raise FileNotFoundError(
            f"No daily kill files found in: {KILLDATA_DIR}"
        )

    return files


def load_daily_database(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            f"Invalid database structure: {file_path.name}"
        )

    return data


def load_matrix(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        matrix = json.load(file)

    if not isinstance(matrix, dict):
        raise ValueError(
            f"Invalid matrix structure: {file_path.name}"
        )

    return matrix


def save_matrix(matrix, file_path):

    temp_path = file_path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(
            matrix,
            file,
            separators=(",", ":"),
            ensure_ascii=False
        )

    temp_path.replace(file_path)


# --------------------------------------------------
# ITEM HELPERS
# --------------------------------------------------

def get_weapon_name(item_id):

    if not item_id:
        return None

    return normalize_weapon(item_id)


def get_gear_name(item_id):

    if not item_id:
        return None

    return normalize_weapon(item_id)


def get_weapon_image_url(item_id):

    if not item_id:
        return None

    return get_item_image(item_id)


def get_gear_image_url(item_id):

    if not item_id:
        return None

    return get_item_image(item_id)


# --------------------------------------------------
# MATRIX STRUCTURE
# --------------------------------------------------

def create_matrix(server, fight_type, min_ip, max_ip_diff):

    return {
        "server": server,
        "fightSize": fight_type,
        "minIP": min_ip,
        "maxIPDiff": max_ip_diff,
        "totalKills": 0,
        "totalWeapons": 0,
        "weapons": {}
    }


def get_matrix_filename(server, fight_type, min_ip, max_ip_diff):

    return (
        f"matrix.{server}.{fight_type}."
        f"min{min_ip}.diff{max_ip_diff}.json"
    )


def initialize_all_matrices():

    print("\n[MATRIX] Initializing 300 empty matrix files...")

    generated = 0

    for server in SERVERS + ["all"]:

        for fight_type in FIGHT_TYPES:

            for min_ip in MIN_IP_VALUES:

                for max_ip_diff in MAX_IP_DIFF_VALUES:

                    matrix = create_matrix(
                        server,
                        fight_type,
                        min_ip,
                        max_ip_diff
                    )

                    filename = get_matrix_filename(
                        server,
                        fight_type,
                        min_ip,
                        max_ip_diff
                    )

                    save_matrix(
                        matrix,
                        MATRIX_DIR / filename
                    )

                    generated += 1

        print(f"[MATRIX] Initialized {server.upper()} matrices.")

    print(f"[MATRIX] Initialized {generated} matrices.")

    return generated


# --------------------------------------------------
# WEAPON AND MATCHUP STRUCTURE
# --------------------------------------------------

def ensure_weapon(matrix, weapon_name, weapon_id):

    weapons = matrix["weapons"]

    if weapon_name not in weapons:

        weapons[weapon_name] = {
            "name": weapon_name,
            "image": get_weapon_image_url(weapon_id),
            "overall": {
                "wins": 0,
                "losses": 0,
                "fights": 0,
                "winrate": 0,
                "picks": 0,
                "pickrate": 0
            },
            "matchups": {}
        }

    return weapons[weapon_name]


def ensure_matchup(weapon, opponent_name):

    matchups = weapon["matchups"]

    if opponent_name not in matchups:

        matchups[opponent_name] = {
            "wins": 0,
            "losses": 0,
            "fights": 0,
            "winrate": 0,

            "killerIPTotal": 0,
            "victimIPTotal": 0,
            "ipSamples": 0,

            "killerAvgIP": 0,
            "victimAvgIP": 0,

            "gearUses": {},
            "gearImages": {}
        }

    return matchups[opponent_name]


# --------------------------------------------------
# GEAR STATISTICS
# --------------------------------------------------

def add_gear_usage(matchup, gear):

    if not isinstance(gear, dict):
        return

    for slot in GEAR_SLOTS:

        item_id = gear.get(slot)

        if not item_id:
            continue

        item_name = get_gear_name(item_id)

        if not item_name:
            continue

        slot_uses = matchup["gearUses"].setdefault(slot, {})

        slot_uses[item_name] = (
            slot_uses.get(item_name, 0) + 1
        )

        slot_images = matchup["gearImages"].setdefault(slot, {})

        if item_name not in slot_images:

            slot_images[item_name] = get_gear_image_url(item_id)


# --------------------------------------------------
# IP STATISTICS
# --------------------------------------------------

def add_ip_statistics(matchup, weapon_ip, opponent_ip):

    if weapon_ip is None or opponent_ip is None:
        return

    matchup["killerIPTotal"] += weapon_ip
    matchup["victimIPTotal"] += opponent_ip
    matchup["ipSamples"] += 1


# --------------------------------------------------
# PROCESS SINGLE KILL
# --------------------------------------------------

def process_kill(matrix, kill):

    killer = kill.get("killer", {})
    victim = kill.get("victim", {})

    if not isinstance(killer, dict) or not isinstance(victim, dict):
        return False

    killer_id = killer.get("weapon")
    victim_id = victim.get("weapon")

    killer_ip = killer.get("ip")
    victim_ip = victim.get("ip")

    if not killer_id or not victim_id:
        return False

    try:
        killer_ip = float(killer_ip)
        victim_ip = float(victim_ip)
    except (TypeError, ValueError):
        return False

    killer_name = get_weapon_name(killer_id)
    victim_name = get_weapon_name(victim_id)

    if not killer_name or not victim_name:
        return False

    killer_weapon = ensure_weapon(
        matrix,
        killer_name,
        killer_id
    )

    victim_weapon = ensure_weapon(
        matrix,
        victim_name,
        victim_id
    )

    killer_weapon["overall"]["picks"] += 1
    victim_weapon["overall"]["picks"] += 1

    # --------------------------------------------------
    # MIRROR MATCHUP
    # --------------------------------------------------

    if killer_name == victim_name:

        matchup = ensure_matchup(
            killer_weapon,
            victim_name
        )

        matchup["fights"] += 1

        add_ip_statistics(
            matchup,
            killer_ip,
            victim_ip
        )

        add_gear_usage(
            matchup,
            killer.get("gear", {})
        )

        matrix["totalKills"] += 1

        return True

    # --------------------------------------------------
    # KILLER PERSPECTIVE
    # --------------------------------------------------

    killer_matchup = ensure_matchup(
        killer_weapon,
        victim_name
    )

    killer_matchup["wins"] += 1
    killer_matchup["fights"] += 1

    killer_weapon["overall"]["wins"] += 1
    killer_weapon["overall"]["fights"] += 1

    add_ip_statistics(
        killer_matchup,
        killer_ip,
        victim_ip
    )

    add_gear_usage(
        killer_matchup,
        killer.get("gear", {})
    )

    # --------------------------------------------------
    # VICTIM PERSPECTIVE
    # --------------------------------------------------

    victim_matchup = ensure_matchup(
        victim_weapon,
        killer_name
    )

    victim_matchup["losses"] += 1
    victim_matchup["fights"] += 1

    victim_weapon["overall"]["losses"] += 1
    victim_weapon["overall"]["fights"] += 1

    add_ip_statistics(
        victim_matchup,
        victim_ip,
        killer_ip
    )

    matrix["totalKills"] += 1

    return True


# --------------------------------------------------
# IP FILTER
# --------------------------------------------------

def passes_ip_filter(kill, min_ip, max_ip_diff):

    killer = kill.get("killer", {})
    victim = kill.get("victim", {})

    if not isinstance(killer, dict) or not isinstance(victim, dict):
        return False

    try:
        killer_ip = float(killer.get("ip"))
        victim_ip = float(victim.get("ip"))
    except (TypeError, ValueError):
        return False

    if killer_ip < min_ip or victim_ip < min_ip:
        return False

    if max_ip_diff > 0:

        difference = abs(killer_ip - victim_ip)

        if difference > max_ip_diff:
            return False

    return True


# --------------------------------------------------
# SQLITE DUPLICATE TRACKING
# --------------------------------------------------

def create_duplicate_database():

    database_path = MATRIX_DIR / ".matrix_builder_seen_ids.sqlite3"

    if database_path.exists():
        database_path.unlink()

    connection = sqlite3.connect(database_path)

    connection.execute("""
        CREATE TABLE seen_events (
            server TEXT NOT NULL,
            event_id TEXT NOT NULL,
            PRIMARY KEY (server, event_id)
        )
    """)

    connection.commit()

    return connection, database_path


def is_new_event(connection, server, event_id):

    if event_id is None:
        return True

    cursor = connection.execute(
        """
        INSERT OR IGNORE INTO seen_events (server, event_id)
        VALUES (?, ?)
        """,
        (server, str(event_id))
    )

    return cursor.rowcount == 1


# --------------------------------------------------
# PREPARE DAILY KILLS
# --------------------------------------------------

def prepare_daily_kills(daily_database, connection, file_name):

    daily_kills = {
        server: {
            fight_type: []
            for fight_type in FIGHT_TYPES
        }
        for server in SERVERS
    }

    loaded = 0
    duplicates = 0

    print(f"\n[MATRIX] Reading kills from {file_name}...")

    for server in SERVERS:

        server_data = daily_database.get(server, {})

        if not isinstance(server_data, dict):
            continue

        for fight_type in FIGHT_TYPES:

            kills = server_data.get(fight_type, [])

            if not isinstance(kills, list):
                continue

            print(
                f"[MATRIX] {server.upper()} {fight_type}: "
                f"{len(kills)} stored kills"
            )

            for kill in kills:

                if not isinstance(kill, dict):
                    continue

                event_id = kill.get("eventID")

                if not is_new_event(
                    connection,
                    server,
                    event_id
                ):
                    duplicates += 1
                    continue

                daily_kills[server][fight_type].append(kill)
                loaded += 1

    connection.commit()

    print(
        f"[MATRIX] {file_name}: "
        f"{loaded} unique kills, "
        f"{duplicates} duplicates skipped."
    )

    return daily_kills, loaded, duplicates


# --------------------------------------------------
# GET KILLS FOR A MATRIX
# --------------------------------------------------

def get_kills_for_matrix(daily_kills, server, fight_type):

    if server != "all":

        return daily_kills[server][fight_type]

    # Combined 1vs1 and 2vs2 matrices contain
    # the corresponding fight type from every server.

    if fight_type in ("1vs1", "2vs2"):

        combined = []

        for current_server in SERVERS:

            combined.extend(
                daily_kills[current_server][fight_type]
            )

        return combined

    # Combined "all/others" contains every fight type
    # from every server.

    combined = []

    for current_server in SERVERS:

        for current_fight_type in FIGHT_TYPES:

            combined.extend(
                daily_kills[current_server][current_fight_type]
            )

    return combined


# --------------------------------------------------
# UPDATE ONE MATRIX WITH ONE DAILY FILE
# --------------------------------------------------

def update_matrix_for_daily_file(
    daily_kills,
    server,
    fight_type,
    min_ip,
    max_ip_diff
):

    filename = get_matrix_filename(
        server,
        fight_type,
        min_ip,
        max_ip_diff
    )

    file_path = MATRIX_DIR / filename

    # Only one matrix is loaded into memory here.
    matrix = load_matrix(file_path)

    kills = get_kills_for_matrix(
        daily_kills,
        server,
        fight_type
    )

    processed = 0

    for kill in kills:

        if not passes_ip_filter(
            kill,
            min_ip,
            max_ip_diff
        ):
            continue

        if process_kill(matrix, kill):
            processed += 1

    # Save the updated matrix immediately.
    save_matrix(matrix, file_path)

    # Release the matrix before loading the next one.
    del matrix

    return processed


# --------------------------------------------------
# PROCESS ALL MATRICES FOR ONE DAILY FILE
# --------------------------------------------------

def process_daily_file(daily_kills, file_name):

    print("\n" + "-" * 60)
    print(f"[MATRIX] Updating matrices with {file_name}")
    print("-" * 60)

    updated = 0
    processed = 0

    total_matrices = (
        len(SERVERS + ["all"])
        * len(FIGHT_TYPES)
        * len(MIN_IP_VALUES)
        * len(MAX_IP_DIFF_VALUES)
    )

    current = 0

    for server in SERVERS + ["all"]:

        for fight_type in FIGHT_TYPES:

            for min_ip in MIN_IP_VALUES:

                for max_ip_diff in MAX_IP_DIFF_VALUES:

                    current += 1

                    matrix_processed = update_matrix_for_daily_file(
                        daily_kills,
                        server,
                        fight_type,
                        min_ip,
                        max_ip_diff
                    )

                    processed += matrix_processed
                    updated += 1

        print(
            f"[MATRIX] Updated {server.upper()} matrices."
        )

    print(
        f"[MATRIX] {file_name}: "
        f"{updated}/{total_matrices} matrices updated, "
        f"{processed} kill records processed across matrices."
    )

    return updated, processed


# --------------------------------------------------
# FINALIZE MATRIX
# --------------------------------------------------

def finalize_matrix(matrix):

    for weapon in matrix["weapons"].values():

        overall = weapon["overall"]

        if overall["fights"] > 0:

            overall["winrate"] = round(
                overall["wins"] / overall["fights"] * 100,
                2
            )

        total_player_appearances = matrix["totalKills"] * 2

        if total_player_appearances > 0:

            overall["pickrate"] = round(
                overall["picks"] / total_player_appearances * 100,
                2
            )

        # Picks are only needed while accumulating data.
        del overall["picks"]

        for matchup in weapon["matchups"].values():

            fights = matchup["fights"]

            if fights > 0:

                matchup["winrate"] = round(
                    matchup["wins"] / fights * 100,
                    2
                )

            samples = matchup["ipSamples"]

            if samples > 0:

                matchup["killerAvgIP"] = round(
                    matchup["killerIPTotal"] / samples,
                    2
                )

                matchup["victimAvgIP"] = round(
                    matchup["victimIPTotal"] / samples,
                    2
                )

            del matchup["killerIPTotal"]
            del matchup["victimIPTotal"]
            del matchup["ipSamples"]

    matrix["totalWeapons"] = len(matrix["weapons"])

    return matrix


# --------------------------------------------------
# FINALIZE AND SAVE ALL MATRICES
# --------------------------------------------------

def finalize_all_matrices():

    print("\n" + "=" * 60)
    print("[MATRIX] FINALIZING ALL MATRICES")
    print("=" * 60)

    finalized = 0

    for server in SERVERS + ["all"]:

        for fight_type in FIGHT_TYPES:

            for min_ip in MIN_IP_VALUES:

                for max_ip_diff in MAX_IP_DIFF_VALUES:

                    filename = get_matrix_filename(
                        server,
                        fight_type,
                        min_ip,
                        max_ip_diff
                    )

                    file_path = MATRIX_DIR / filename

                    # Load one matrix.
                    matrix = load_matrix(file_path)

                    # Calculate final statistics.
                    finalize_matrix(matrix)

                    # Save finalized matrix.
                    save_matrix(matrix, file_path)

                    # Release it before continuing.
                    del matrix

                    finalized += 1

        print(
            f"[MATRIX] Finalized {server.upper()} matrices."
        )

    print(f"[MATRIX] Finalized {finalized} matrices.")

    return finalized


# --------------------------------------------------
# BUILD ALL MATRICES
# --------------------------------------------------

def build_all_matrices():

    clean_matrix_directory()

    MATRIX_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("              ALBION MATRIX BUILDER")
    print("=" * 60)

    files = get_daily_files()

    print(f"\n[MATRIX] Found {len(files)} daily files.")
    print(f"[MATRIX] Input directory: {KILLDATA_DIR}")
    print(f"[MATRIX] Output directory: {MATRIX_DIR}")

    # --------------------------------------------------
    # INITIALIZE OUTPUT FILES
    # --------------------------------------------------

    initialize_all_matrices()

    # --------------------------------------------------
    # INITIALIZE DISK-BASED DUPLICATE TRACKING
    # --------------------------------------------------

    connection, duplicate_database_path = (
        create_duplicate_database()
    )

    total_loaded = 0
    total_duplicates = 0
    total_matrix_updates = 0
    total_processed = 0

    try:

        # --------------------------------------------------
        # PROCESS DAILY FILES ONE BY ONE
        # --------------------------------------------------

        for index, file_path in enumerate(files, start=1):

            print("\n" + "=" * 60)
            print(
                f"[MATRIX] DAILY FILE {index}/{len(files)}"
            )
            print(f"[MATRIX] {file_path.name}")
            print("=" * 60)

            # Load only one daily kill database.
            daily_database = load_daily_database(file_path)

            # Remove duplicate event IDs across all daily files.
            daily_kills, loaded, duplicates = prepare_daily_kills(
                daily_database,
                connection,
                file_path.name
            )

            total_loaded += loaded
            total_duplicates += duplicates

            # The original JSON database is no longer needed.
            del daily_database
            gc.collect()

            # Update each matrix individually on disk.
            updated, processed = process_daily_file(
                daily_kills,
                file_path.name
            )

            total_matrix_updates += updated
            total_processed += processed

            # Release the daily kill data.
            del daily_kills
            gc.collect()

            print(
                f"[MATRIX] Released daily data for "
                f"{file_path.name}."
            )

    finally:

        connection.close()

        if duplicate_database_path.exists():
            duplicate_database_path.unlink()

    # --------------------------------------------------
    # FINALIZE ALL MATRICES
    # --------------------------------------------------

    total_finalized = finalize_all_matrices()

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("MATRIX GENERATION COMPLETED")
    print("=" * 60)

    print(f"[MATRIX] Daily files processed: {len(files)}")
    print(f"[MATRIX] Unique kills loaded: {total_loaded}")
    print(f"[MATRIX] Duplicate kills skipped: {total_duplicates}")
    print(f"[MATRIX] Matrix updates: {total_matrix_updates}")
    print(f"[MATRIX] Kill records processed across matrices: {total_processed}")
    print(f"[MATRIX] Matrices finalized: {total_finalized}")
    print(f"[MATRIX] Output directory: {MATRIX_DIR}")

    print("=" * 60)

    return total_finalized

# --------------------------------------------------
# CLEAN MATRIX DIRECTORY
# --------------------------------------------------
def clean_matrix_directory():

    MATRIX_DIR.mkdir(parents=True, exist_ok=True)

    deleted = 0

    for file_path in MATRIX_DIR.glob("matrix.*.json"):
        file_path.unlink()
        deleted += 1

    print(f"[MATRIX] Removed {deleted} existing matrix files.")

# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    build_all_matrices()
