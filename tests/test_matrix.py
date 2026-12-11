
from scripts.matrix_builder import build_all_matrices


# --------------------------------------------------
# TEST MATRIX GENERATION
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("          ALBION MATRIX GENERATION TEST")
    print("=" * 60)

    try:
        total_generated = build_all_matrices()

        print("\n" + "=" * 60)
        print("MATRIX GENERATION COMPLETED")
        print(f"Generated matrices: {total_generated}")
        print("=" * 60)

    except Exception as error:
        print("\n[MATRIX TEST] ERROR:")
        print(error)
        raise
