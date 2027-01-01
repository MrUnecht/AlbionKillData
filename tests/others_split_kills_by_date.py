
import json
from pathlib import Path
from collections import defaultdict


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

TEST_DIR = Path(__file__).resolve().parent

INPUT_FILE = TEST_DIR / "Data" / "KillData" / "kills.json"
OUTPUT_DIR = TEST_DIR / "Data" / "Others"

SERVERS = ("eu", "na", "asia")
FIGHT_TYPES = ("1vs1", "2vs2", "others")


# --------------------------------------------------
# LOAD OLD DATABASE
# --------------------------------------------------

def load_old_database():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# CREATE EMPTY DAILY DATABASE
# --------------------------------------------------

def create_empty_database():

    return {
        server: {
            fight_type: []
            for fight_type in FIGHT_TYPES
        }
        for server in SERVERS
    }


# --------------------------------------------------
# VALIDATE DATE
# --------------------------------------------------

def get_kill_date(kill):

    timestamp = kill.get("timestamp")

    if not timestamp:
        return None

    # Expected format: YYYY-MM-DD
    try:
        from datetime import date

        return date.fromisoformat(str(timestamp)).isoformat()

    except (ValueError, TypeError):
        return None


# --------------------------------------------------
# SPLIT KILLS BY DATE
# --------------------------------------------------

def split_kills_by_date(old_database):

    daily_databases = defaultdict(create_empty_database)

    total_kills = 0
    skipped_kills = 0

    for server in SERVERS:

        server_data = old_database.get(server, {})

        if not isinstance(server_data, dict):
            print(f"[WARNING] Invalid server data: {server}")
            continue

        for fight_type in FIGHT_TYPES:

            kills = server_data.get(fight_type, [])

            if not isinstance(kills, list):
                print(
                    f"[WARNING] Invalid kill list: "
                    f"{server} / {fight_type}"
                )
                continue

            for kill in kills:

                if not isinstance(kill, dict):
                    skipped_kills += 1
                    continue

                kill_date = get_kill_date(kill)

                if kill_date is None:
                    skipped_kills += 1
                    continue

                daily_databases[kill_date][server][fight_type].append(kill)

                total_kills += 1

    return daily_databases, total_kills, skipped_kills


# --------------------------------------------------
# SAVE DAILY DATABASES
# --------------------------------------------------

def save_daily_databases(daily_databases):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for kill_date, database in sorted(daily_databases.items()):

        output_file = OUTPUT_DIR / f"kills.{kill_date}.json"
        temp_file = output_file.with_suffix(".json.tmp")

        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(
                database,
                file,
                indent=4,
                ensure_ascii=False
            )

        temp_file.replace(output_file)

        total = sum(
            len(database[server][fight_type])
            for server in SERVERS
            for fight_type in FIGHT_TYPES
        )

        print(f"[SAVED] {output_file.name} ({total} kills)")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("       KILL DATABASE DATE MIGRATION TEST")
    print("=" * 60)

    print(f"\nInput:  {INPUT_FILE}")
    print(f"Output: {OUTPUT_DIR}")

    print("\nLoading old database...")

    old_database = load_old_database()

    print("Splitting kills by date...")

    daily_databases, total_kills, skipped_kills = (
        split_kills_by_date(old_database)
    )

    print("\nSaving daily databases...")

    save_daily_databases(daily_databases)

    print("\n" + "=" * 60)
    print("MIGRATION COMPLETED")
    print(f"Daily files created: {len(daily_databases)}")
    print(f"Kills migrated:      {total_kills}")
    print(f"Kills skipped:       {skipped_kills}")
    print("=" * 60)
