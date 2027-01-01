import json
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

from scripts.item_names import normalize_weapon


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

GEAR_SLOTS = ["Head", "Armor", "Shoes", "OffHand", "Cape", "Potion", "Food"]
EXCLUDED_WEAPONS = ["Siege Hammer"]


# --------------------------------------------------
# JSON AND FILE HELPERS
# --------------------------------------------------

def get_daily_files():
    if not KILLDATA_DIR.exists():
        raise FileNotFoundError(f"Kill database directory not found: {KILLDATA_DIR}")

    files = sorted(KILLDATA_DIR.glob("kills.*.json"))
    if not files:
        raise FileNotFoundError(f"No daily kill files found in: {KILLDATA_DIR}")
    return files


def load_json_object(file_path, description):
    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"Invalid {description} structure: {file_path.name}")
    return data


def save_json(data, file_path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, separators=(",", ":"), ensure_ascii=False)
    temp_path.replace(file_path)


def get_file_date(file_path, database):
    info = database.get("info")
    value = info.get("date") if isinstance(info, dict) else None

    if value is None:
        prefix, suffix = "kills.", ".json"
        if not file_path.name.startswith(prefix) or not file_path.name.endswith(suffix):
            raise ValueError(f"Invalid kill database filename: {file_path.name}")
        value = file_path.name[len(prefix):-len(suffix)]

    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise ValueError(
            f"Invalid info.date in {file_path.name}: {value!r}"
        ) from error


def load_pending_files(today=None):
    if today is None:
        today = datetime.now(timezone.utc).date()

    pending = []
    for file_path in get_daily_files():
        database = load_json_object(file_path, "kill database")
        info = database.get("info")
        matrix_done = isinstance(info, dict) and info.get("matrix") is True
        file_date = get_file_date(file_path, database)

        if matrix_done:
            print(f"[GENERATOR] Skipping {file_path.name}: matrix is true.")
        elif file_date >= today:
            print(f"[GENERATOR] Skipping {file_path.name}: date is today or later.")
        else:
            pending.append((file_path, file_date.isoformat()))

    return pending


def get_matrix_filename(server, fight_type, min_ip, max_ip_diff):
    return f"matrix.{server}.{fight_type}.min{min_ip}.diff{max_ip_diff}.json"


def create_matrix(server, fight_type, min_ip, max_ip_diff):
    # This is an accumulation format; final image mappings are added separately.
    return {
        "server": server,
        "fightSize": fight_type,
        "minIP": min_ip,
        "maxIPDiff": max_ip_diff,
        "totalKills": 0,
        "totalWeapons": 0,
        "weapons": {}
    }


def load_matrix(file_path):
    return load_json_object(file_path, "matrix")


def create_matrix_files_if_missing():
    MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    created = 0

    for server in SERVERS + ["all"]:
        for fight_type in FIGHT_TYPES:
            for min_ip in MIN_IP_VALUES:
                for max_ip_diff in MAX_IP_DIFF_VALUES:
                    file_path = MATRIX_DIR / get_matrix_filename(
                        server, fight_type, min_ip, max_ip_diff
                    )
                    if file_path.exists():
                        continue
                    save_json(
                        create_matrix(server, fight_type, min_ip, max_ip_diff),
                        file_path
                    )
                    created += 1

    print(f"[GENERATOR] Created {created} missing matrix files.")


# --------------------------------------------------
# KILL PROCESSING
# --------------------------------------------------

def get_item_name(item_id):
    return normalize_weapon(item_id) if item_id else None


def ensure_weapon(matrix, weapon_name):
    weapons = matrix["weapons"]
    if weapon_name not in weapons:
        weapons[weapon_name] = {
            "name": weapon_name,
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
            "gearUses": {}
        }
    return matchups[opponent_name]


def add_gear_usage(matchup, gear):
    if not isinstance(gear, dict):
        return

    for slot in GEAR_SLOTS:
        item_id = gear.get(slot)
        item_name = get_item_name(item_id)
        if not item_name:
            continue

        slot_uses = matchup["gearUses"].setdefault(slot, {})
        slot_uses[item_name] = slot_uses.get(item_name, 0) + 1


def add_ip_statistics(matchup, weapon_ip, opponent_ip):
    if weapon_ip is None or opponent_ip is None:
        return
    matchup["killerIPTotal"] += weapon_ip
    matchup["victimIPTotal"] += opponent_ip
    matchup["ipSamples"] += 1


def process_kill(matrix, kill):
    killer = kill.get("killer", {})
    victim = kill.get("victim", {})
    if not isinstance(killer, dict) or not isinstance(victim, dict):
        return False

    killer_id = killer.get("weapon")
    victim_id = victim.get("weapon")
    if not killer_id or not victim_id:
        return False

    killer_name = get_item_name(killer_id)
    victim_name = get_item_name(victim_id)
    if not killer_name or not victim_name:
        return False
    if killer_name in EXCLUDED_WEAPONS or victim_name in EXCLUDED_WEAPONS:
        return False

    try:
        killer_ip = float(killer.get("ip"))
        victim_ip = float(victim.get("ip"))
    except (TypeError, ValueError):
        return False

    killer_weapon = ensure_weapon(matrix, killer_name)
    victim_weapon = ensure_weapon(matrix, victim_name)
    killer_weapon["overall"]["picks"] += 1
    victim_weapon["overall"]["picks"] += 1

    if killer_name == victim_name:
        matchup = ensure_matchup(killer_weapon, victim_name)
        matchup["fights"] += 1
        add_ip_statistics(matchup, killer_ip, victim_ip)
        add_gear_usage(matchup, killer.get("gear", {}))
        matrix["totalKills"] += 1
        return True

    killer_matchup = ensure_matchup(killer_weapon, victim_name)
    killer_matchup["wins"] += 1
    killer_matchup["fights"] += 1
    killer_weapon["overall"]["wins"] += 1
    killer_weapon["overall"]["fights"] += 1
    add_ip_statistics(killer_matchup, killer_ip, victim_ip)
    add_gear_usage(killer_matchup, killer.get("gear", {}))

    victim_matchup = ensure_matchup(victim_weapon, killer_name)
    victim_matchup["losses"] += 1
    victim_matchup["fights"] += 1
    victim_weapon["overall"]["losses"] += 1
    victim_weapon["overall"]["fights"] += 1
    add_ip_statistics(victim_matchup, victim_ip, killer_ip)
    add_gear_usage(victim_matchup, victim.get("gear", {}))

    matrix["totalKills"] += 1
    return True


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
    return max_ip_diff == 0 or abs(killer_ip - victim_ip) <= max_ip_diff


def get_kills_for_matrix(daily_kills, server, fight_type):
    if server != "all":
        yield from daily_kills[server][fight_type]
    elif fight_type in ("1vs1", "2vs2"):
        for current_server in SERVERS:
            yield from daily_kills[current_server][fight_type]
    else:
        for current_server in SERVERS:
            for current_fight_type in FIGHT_TYPES:
                yield from daily_kills[current_server][current_fight_type]


def update_matrix_for_daily_file(daily_kills, server, fight_type, min_ip, max_ip_diff):
    file_path = MATRIX_DIR / get_matrix_filename(
        server, fight_type, min_ip, max_ip_diff
    )
    matrix = load_matrix(file_path)

    for weapon in matrix.get("weapons", {}).values():
        if "picks" not in weapon.get("overall", {}):
            raise ValueError(
                f"{file_path.name} is finalized and cannot be incrementally "
                "updated. Use raw accumulation matrices in Data/Matrix."
            )
        for matchup in weapon.get("matchups", {}).values():
            matchup.pop("gearImages", None)

    processed = 0
    for kill in get_kills_for_matrix(daily_kills, server, fight_type):
        if passes_ip_filter(kill, min_ip, max_ip_diff) and process_kill(matrix, kill):
            processed += 1

    save_json(matrix, file_path)
    return processed


# --------------------------------------------------
# DUPLICATE TRACKING
# --------------------------------------------------

def create_duplicate_database():
    MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    database_path = MATRIX_DIR / ".matrix_generator_seen_ids.sqlite3"
    if database_path.exists():
        database_path.unlink()

    connection = sqlite3.connect(database_path)
    connection.execute(
        "CREATE TABLE seen_events "
        "(server TEXT NOT NULL, event_id TEXT NOT NULL, "
        "PRIMARY KEY (server, event_id))"
    )
    connection.commit()
    return connection, database_path


def seed_seen_event_ids(connection, files):
    for file_path in files:
        database = load_json_object(file_path, "kill database")
        info = database.get("info")
        if not isinstance(info, dict) or info.get("matrix") is not True:
            continue

        for server in SERVERS:
            server_data = database.get(server, {})
            if not isinstance(server_data, dict):
                continue
            for fight_type in FIGHT_TYPES:
                kills = server_data.get(fight_type, [])
                if not isinstance(kills, list):
                    continue
                for kill in kills:
                    if isinstance(kill, dict) and kill.get("eventID") is not None:
                        connection.execute(
                            "INSERT OR IGNORE INTO seen_events "
                            "(server, event_id) VALUES (?, ?)",
                            (server, str(kill["eventID"]))
                        )
    connection.commit()


def prepare_daily_kills(database, connection, file_name):
    daily_kills = {
        server: {fight_type: [] for fight_type in FIGHT_TYPES}
        for server in SERVERS
    }
    loaded = 0
    duplicates = 0

    for server in SERVERS:
        server_data = database.get(server, {})
        if not isinstance(server_data, dict):
            continue
        for fight_type in FIGHT_TYPES:
            kills = server_data.get(fight_type, [])
            if not isinstance(kills, list):
                continue
            for kill in kills:
                if not isinstance(kill, dict):
                    continue
                event_id = kill.get("eventID")
                if event_id is not None:
                    cursor = connection.execute(
                        "INSERT OR IGNORE INTO seen_events "
                        "(server, event_id) VALUES (?, ?)",
                        (server, str(event_id))
                    )
                    if cursor.rowcount == 0:
                        duplicates += 1
                        continue
                daily_kills[server][fight_type].append(kill)
                loaded += 1

    connection.commit()
    print(
        f"[GENERATOR] {file_name}: {loaded} unique kills, "
        f"{duplicates} duplicate kills skipped."
    )
    return daily_kills, loaded, duplicates


# --------------------------------------------------
# PROCESS DAILY FILES
# --------------------------------------------------

def mark_file_processed(file_path, file_date):
    database = load_json_object(file_path, "kill database")
    info = database.get("info")
    if not isinstance(info, dict):
        info = {}
        database["info"] = info
    info["date"] = file_date
    info["matrix"] = True
    save_json(database, file_path)


def process_file(file_path, file_date, connection):
    database = load_json_object(file_path, "kill database")
    daily_kills, loaded, duplicates = prepare_daily_kills(
        database, connection, file_path.name
    )

    processed = 0
    for server in SERVERS + ["all"]:
        for fight_type in FIGHT_TYPES:
            for min_ip in MIN_IP_VALUES:
                for max_ip_diff in MAX_IP_DIFF_VALUES:
                    processed += update_matrix_for_daily_file(
                        daily_kills, server, fight_type, min_ip, max_ip_diff
                    )

    mark_file_processed(file_path, file_date)
    print(
        f"[GENERATOR] {file_path.name}: {loaded} unique, "
        f"{duplicates} duplicate, {processed} records processed."
    )


def generate_matrices():
    pending = load_pending_files()
    if not pending:
        print("[GENERATOR] No eligible kill files to process.")
        return 0

    create_matrix_files_if_missing()
    connection, database_path = create_duplicate_database()
    try:
        all_files = get_daily_files()
        seed_seen_event_ids(connection, all_files)
        for file_path, file_date in pending:
            process_file(file_path, file_date, connection)
    finally:
        connection.close()
        if database_path.exists():
            database_path.unlink()

    print(f"[GENERATOR] Processed {len(pending)} kill files.")
    return len(pending)


if __name__ == "__main__":
    generate_matrices()
