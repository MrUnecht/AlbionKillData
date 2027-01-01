
import sys
from pathlib import Path


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parent

sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# IMPORT MATRIX BUILDER
# --------------------------------------------------

import scripts.matrix_builder as matrix_builder


# --------------------------------------------------
# TEST CONFIGURATION
# --------------------------------------------------

INPUT_DIR = TEST_DIR / "Data" / "KillData"
OUTPUT_DIR = TEST_DIR / "Data" / "Matrix"

# Redirect matrix builder paths to test directories.
matrix_builder.KILLDATA_DIR = INPUT_DIR
matrix_builder.MATRIX_DIR = OUTPUT_DIR


# --------------------------------------------------
# TEST MATRIX GENERATION
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("          ALBION MATRIX GENERATION TEST")
    print("=" * 60)

    print(f"\nInput directory:  {INPUT_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")

    try:

        total_generated = matrix_builder.build_all_matrices()

        print("\n" + "=" * 60)
        print("MATRIX GENERATION COMPLETED")
        print(f"Generated matrices: {total_generated}")
        print(f"Output directory: {OUTPUT_DIR}")
        print("=" * 60)

    except Exception as error:

        print("\n[MATRIX TEST] ERROR:")
        print(error)

        raise
