import sys
from pathlib import Path


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# IMPORT COLLECTOR
# --------------------------------------------------

import scripts.kill_collector as kill_collector


# --------------------------------------------------
# TEST CONFIGURATION
# --------------------------------------------------

OUTPUT_DIR = Path(__file__).resolve().parent / "Data" / "Output"

kill_collector.DATA_DIR = OUTPUT_DIR
kill_collector.KILLDATA_FILE = OUTPUT_DIR / "test_killcollector.json"


# --------------------------------------------------
# TEST KILL COLLECTOR
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("           ALBION KILL COLLECTOR TEST")
    print("=" * 60)

    print(f"\nOutput directory: {OUTPUT_DIR}")

    try:

        total_new = kill_collector.collect_all_servers()

        print("\n" + "=" * 60)
        print("KILL COLLECTION COMPLETED")
        print(f"New kills collected: {total_new}")
        print(f"Output file: {kill_collector.KILLDATA_FILE}")
        print("=" * 60)

    except Exception as error:

        print("\n[KILL COLLECTOR TEST] ERROR:")
        print(error)

        raise