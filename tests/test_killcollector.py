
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

OUTPUT_DIR = Path(__file__).resolve().parent / "Data" / "KillData"

# Redirect all collector output to the test directory.
kill_collector.DATA_DIR = OUTPUT_DIR


# --------------------------------------------------
# TEST KILL COLLECTOR
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("           ALBION KILL COLLECTOR TEST")
    print("=" * 60)

    print(f"\nOutput directory: {OUTPUT_DIR}")

    try:

        # Run the collector.
        total_new = kill_collector.collect_all_servers()

        # Determine today's output file.
        output_file = kill_collector.get_database_file()

        print("\n" + "=" * 60)
        print("KILL COLLECTION COMPLETED")
        print(f"New kills collected: {total_new}")
        print(f"Output file: {output_file}")
        print("=" * 60)

    except Exception as error:

        print("\n[KILL COLLECTOR TEST] ERROR:")
        print(error)

        raise
