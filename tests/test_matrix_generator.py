import sys
from pathlib import Path


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

TEST_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TEST_DIR.parent

sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# IMPORT GENERATOR
# --------------------------------------------------

import scripts.matrix_generator as matrix_generator


# --------------------------------------------------
# TEST CONFIGURATION
# --------------------------------------------------

INPUT_DIR = TEST_DIR / "Data" / "KillData"
OUTPUT_DIR = TEST_DIR / "Data" / "Matrix"

# Redirect the imported generator to test data.
matrix_generator.KILLDATA_DIR = INPUT_DIR
matrix_generator.MATRIX_DIR = OUTPUT_DIR


# --------------------------------------------------
# RUN MATRIX GENERATOR
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("       ALBION MATRIX GENERATOR TEST")
    print("=" * 60)

    print(f"\nInput directory:  {INPUT_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")

    try:
        processed = matrix_generator.generate_matrices()

        print("\n" + "=" * 60)
        print("MATRIX GENERATION COMPLETED")
        print(f"Kill files processed: {processed}")
        print(f"Output directory: {OUTPUT_DIR}")
        print("=" * 60)

    except Exception as error:
        print("\n[MATRIX GENERATOR TEST] ERROR:")
        print(error)
        raise
