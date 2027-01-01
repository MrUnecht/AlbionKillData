import json
import sys
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parent
KILLDATA_DIR = TEST_DIR / "Data" / "KillData"
OUTPUT_DIR = TEST_DIR / "Data" / "Matrix"
OUTPUT_FILE = OUTPUT_DIR / "matrix.maxsize.all.others.min1200.diff0.json"
READABLE_OUTPUT_FILE = OUTPUT_DIR / "matrix.maxsize.all.others.min1200.diff0.readable.json"

sys.path.insert(0, str(PROJECT_ROOT))

from scripts.item_names import normalize_weapon

SERVERS = ("eu", "na", "asia")
FIGHT_TYPES = ("1vs1", "2vs2", "others")
GEAR_SLOTS = ("Head", "Armor", "Shoes", "OffHand", "Cape", "Potion", "Food")

SAMPLE_IP = 1600.0
EXCLUDED_WEAPONS = {"Siege Hammer"}


# --------------------------------------------------
# READ REAL KILL DATA
# --------------------------------------------------

def get_kill_files():
    if not KILLDATA_DIR.exists():
        raise FileNotFoundError(f"Kill data directory not found: {KILLDATA_DIR}")

    files = sorted(KILLDATA_DIR.glob("kills.*.json"))
    if not files:
        raise FileNotFoundError(f"No daily kill files found in: {KILLDATA_DIR}")
    return files


def collect_real_items():
    weapons = set()
    gear_by_slot = {slot: set() for slot in GEAR_SLOTS}
    kills_read = 0

    for file_path in get_kill_files():
        with file_path.open("r", encoding="utf-8") as file:
            database = json.load(file)

        if not isinstance(database, dict):
            raise ValueError(f"Invalid kill database: {file_path.name}")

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
                    kills_read += 1

                    for player_key in ("killer", "victim"):
                        player = kill.get(player_key, {})
                        if not isinstance(player, dict):
                            continue

                        weapon_id = player.get("weapon")
                        weapon_name = normalize_weapon(weapon_id)
                        if weapon_name and weapon_name not in EXCLUDED_WEAPONS:
                            weapons.add(weapon_name)

                        gear = player.get("gear", {})
                        if not isinstance(gear, dict):
                            continue
                        for slot in GEAR_SLOTS:
                            item_name = normalize_weapon(gear.get(slot))
                            if item_name:
                                gear_by_slot[slot].add(item_name)

    if not weapons:
        raise ValueError(f"No weapons found in kill files under {KILLDATA_DIR}")

    return sorted(weapons), {
        slot: sorted(items)
        for slot, items in gear_by_slot.items()
    }, kills_read


# --------------------------------------------------
# BUILD THE MAXIMUM ALL-SERVER MATRIX
# --------------------------------------------------

def create_gear_uses(gear_by_slot):
    return {
        slot: {item_name: 1 for item_name in items}
        for slot, items in gear_by_slot.items()
        if items
    }


def create_matchup(weapon_index, opponent_index, gear_uses):
    if weapon_index == opponent_index:
        wins, losses = 0, 0
    elif weapon_index < opponent_index:
        wins, losses = 1, 0
    else:
        wins, losses = 0, 1

    return {
        "wins": wins,
        "losses": losses,
        "fights": 1,
        "winrate": wins * 100,
        "killerIPTotal": SAMPLE_IP,
        "victimIPTotal": SAMPLE_IP,
        "ipSamples": 1,
        "killerAvgIP": SAMPLE_IP,
        "victimAvgIP": SAMPLE_IP,
        "gearUses": gear_uses
    }


def create_maximum_matrix(weapons, gear_by_slot):
    weapon_count = len(weapons)
    gear_uses = create_gear_uses(gear_by_slot)

    matrix = {
        "server": "all",
        "fightSize": "others",
        "minIP": 1200,
        "maxIPDiff": 0,
        "totalKills": weapon_count * (weapon_count + 1) // 2,
        "totalWeapons": weapon_count,
        "weapons": {}
    }

    for weapon_index, weapon_name in enumerate(weapons):
        wins = weapon_count - weapon_index - 1
        losses = weapon_index
        matchups = {
            opponent_name: create_matchup(
                weapon_index,
                opponent_index,
                gear_uses
            )
            for opponent_index, opponent_name in enumerate(weapons)
        }

        matrix["weapons"][weapon_name] = {
            "name": weapon_name,
            "overall": {
                "wins": wins,
                "losses": losses,
                "fights": max(weapon_count - 1, 0),
                "winrate": (
                    round(wins / (weapon_count - 1) * 100, 2)
                    if weapon_count > 1 else 0
                ),
                "picks": weapon_count + 1,
                "pickrate": 0
            },
            "matchups": matchups
        }

    return matrix


def write_matrix(matrix):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for output_file, formatting in (
        (OUTPUT_FILE, {"separators": (",", ":")}),
        (READABLE_OUTPUT_FILE, {"indent": 4})
    ):
        temp_file = output_file.with_suffix(output_file.suffix + ".tmp")
        with temp_file.open("w", encoding="utf-8") as file:
            json.dump(matrix, file, ensure_ascii=False, **formatting)
        temp_file.replace(output_file)


def main():
    weapons, gear_by_slot, kills_read = collect_real_items()
    matrix = create_maximum_matrix(weapons, gear_by_slot)
    write_matrix(matrix)

    matchup_count = len(weapons) ** 2
    gear_entries_per_matchup = sum(len(items) for items in gear_by_slot.values())
    compact_size = OUTPUT_FILE.stat().st_size
    readable_size = READABLE_OUTPUT_FILE.stat().st_size

    print("=" * 60)
    print("MAXIMUM ALL-SERVER MATRIX FILE SIZE TEST")
    print("=" * 60)
    print(f"Kill records read:          {kills_read:,}")
    print(f"Real weapon names:          {len(weapons):,}")
    print(f"Weapon matchups:            {matchup_count:,}")
    print(f"Observed real gear names:   {gear_entries_per_matchup:,}")
    print(f"Gear usage entries:         {matchup_count * gear_entries_per_matchup:,}")
    print(f"Compact file:               {OUTPUT_FILE}")
    print(
        f"Compact size:               {compact_size:,} bytes "
        f"({compact_size / (1024 * 1024):.2f} MiB)"
    )
    print(f"Readable file:              {READABLE_OUTPUT_FILE}")
    print(
        f"Readable size:              {readable_size:,} bytes "
        f"({readable_size / (1024 * 1024):.2f} MiB)"
    )


if __name__ == "__main__":
    main()
