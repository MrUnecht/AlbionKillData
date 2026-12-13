
import json

from pathlib import Path
from collections import defaultdict

from scripts.item_names import normalize_weapon
from scripts.item_images import get_item_image


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

KILLDATA_FILE = BASE_DIR / "Data" / "KillData" / "kills.json"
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
# JSON
# --------------------------------------------------

def load_kill_database():

    if not KILLDATA_FILE.exists():
        raise FileNotFoundError(
            f"Kill database not found: {KILLDATA_FILE}"
        )

    print("[MATRIX] Loading kill database...")

    with open(KILLDATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid kill database structure.")

    return data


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

    # Count weapon appearances (both players)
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
# FINALIZE MATRIX
# --------------------------------------------------

def finalize_matrix(matrix):

    for weapon in matrix["weapons"].values():

        # --------------------------------------------------
        # OVERALL WINRATE
        # --------------------------------------------------

        overall = weapon["overall"]

        if overall["fights"] > 0:

            overall["winrate"] = round(
                overall["wins"] / overall["fights"] * 100,
                2
            )

        # --------------------------------------------------
        # OVERALL PICKRATE
        # --------------------------------------------------

        total_player_appearances = matrix["totalKills"] * 2

        if total_player_appearances > 0:

            overall["pickrate"] = round(
                overall["picks"] / total_player_appearances * 100,
                2
            )

        del overall["picks"]

        # --------------------------------------------------
        # INDIVIDUAL MATCHUPS
        # --------------------------------------------------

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
# FILTER
# --------------------------------------------------

def passes_ip_filter(kill, min_ip, max_ip_diff):

    killer = kill.get("killer", {})
    victim = kill.get("victim", {})

    try:
        killer_ip = float(killer.get("ip"))
        victim_ip = float(victim.get("ip"))
    except (TypeError, ValueError):
        return False

    # Both players must meet the minimum IP.
    if killer_ip < min_ip or victim_ip < min_ip:
        return False

    # 0 means no maximum IP difference.
    if max_ip_diff > 0:

        difference = abs(killer_ip - victim_ip)

        if difference > max_ip_diff:
            return False

    return True


# --------------------------------------------------
# MATRIX GENERATION
# --------------------------------------------------

def get_matrix_filename(server, fight_type, min_ip, max_ip_diff):

    return (
        f"matrix.{server}.{fight_type}."
        f"min{min_ip}.diff{max_ip_diff}.json"
    )


def build_server_matrices(server, database):

    print(f"\n[MATRIX] Processing {server.upper()}...")

    server_data = database.get(server, {})

    if not isinstance(server_data, dict):
        print(f"[MATRIX] No data for {server.upper()}.")
        return 0

    generated = 0

    for fight_type in FIGHT_TYPES:

        kills = server_data.get(fight_type, [])

        if not isinstance(kills, list):
            print(
                f"[MATRIX] Invalid data: "
                f"{server.upper()} / {fight_type}"
            )
            continue

        print(
            f"[MATRIX] {server.upper()} {fight_type}: "
            f"{len(kills)} stored kills"
        )

        # Create all 25 matrices for this fight type.
        matrices = {}

        for min_ip in MIN_IP_VALUES:

            for max_ip_diff in MAX_IP_DIFF_VALUES:

                matrices[(min_ip, max_ip_diff)] = create_matrix(
                    server,
                    fight_type,
                    min_ip,
                    max_ip_diff
                )

        # Process every kill once and distribute it
        # to all matching filter combinations.
        for kill in kills:

            for min_ip in MIN_IP_VALUES:

                for max_ip_diff in MAX_IP_DIFF_VALUES:

                    if not passes_ip_filter(
                        kill,
                        min_ip,
                        max_ip_diff
                    ):
                        continue

                    matrix = matrices[(min_ip, max_ip_diff)]

                    process_kill(
                        matrix,
                        kill
                    )

        # Finalize and save all 25 matrices.
        for (min_ip, max_ip_diff), matrix in matrices.items():

            finalize_matrix(matrix)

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

    return generated



# --------------------------------------------------
# BUILD COMBINED SERVER MATRICES
# --------------------------------------------------

def build_combined_matrices(database):

    print("\n[MATRIX] Processing ALL SERVERS...")

    generated = 0

    # Combine kills from EU, NA and ASIA.
    combined_data = {}

    for fight_type in FIGHT_TYPES:

        combined_data[fight_type] = []

        for server in SERVERS:

            server_data = database.get(server, {})

            if not isinstance(server_data, dict):
                continue

            kills = server_data.get(fight_type, [])

            if isinstance(kills, list):
                combined_data[fight_type].extend(kills)

    # Create the three combined fight types.
    combined_fight_types = {
        "1vs1": combined_data["1vs1"],
        "2vs2": combined_data["2vs2"],
        "others": (
            combined_data["1vs1"]
            + combined_data["2vs2"]
            + combined_data["others"]
        )
    }

    for fight_type, kills in combined_fight_types.items():

        print(
            f"[MATRIX] ALL SERVERS {fight_type}: "
            f"{len(kills)} stored kills"
        )

        matrices = {}

        # Create all 25 IP filter combinations.
        for min_ip in MIN_IP_VALUES:

            for max_ip_diff in MAX_IP_DIFF_VALUES:

                matrices[(min_ip, max_ip_diff)] = create_matrix(
                    "all",
                    fight_type,
                    min_ip,
                    max_ip_diff
                )

        # Distribute kills into matching matrices.
        for kill in kills:

            for min_ip in MIN_IP_VALUES:

                for max_ip_diff in MAX_IP_DIFF_VALUES:

                    if not passes_ip_filter(
                        kill,
                        min_ip,
                        max_ip_diff
                    ):
                        continue

                    matrix = matrices[(min_ip, max_ip_diff)]

                    process_kill(matrix, kill)

        # Finalize and save.
        for (min_ip, max_ip_diff), matrix in matrices.items():

            finalize_matrix(matrix)

            filename = get_matrix_filename(
                "all",
                fight_type,
                min_ip,
                max_ip_diff
            )

            save_matrix(
                matrix,
                MATRIX_DIR / filename
            )

            generated += 1

    print(
        f"[MATRIX] Generated {generated} combined matrices."
    )

    return generated


# --------------------------------------------------
# BUILD ALL MATRICES
# --------------------------------------------------

def build_all_matrices():

    MATRIX_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("              ALBION MATRIX BUILDER")
    print("=" * 60)

    database = load_kill_database()

    total_generated = 0

    # Individual server matrices
    for server in SERVERS:

        total_generated += build_server_matrices(
            server,
            database
        )

    # Combined EU + NA + ASIA matrices
    total_generated += build_combined_matrices(database)

    print("\n" + "=" * 60)
    print(f"[MATRIX] Generated {total_generated} matrix files.")
    print(f"[MATRIX] Output directory: {MATRIX_DIR}")
    print("=" * 60)

    return total_generated


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    build_all_matrices()

