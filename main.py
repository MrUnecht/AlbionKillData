
import time
import traceback

from scripts.kill_collector import collect_all_servers
from scripts.matrix_builder import build_all_matrices


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

POLL_INTERVAL = 30


# --------------------------------------------------
# MAIN LOOP
# --------------------------------------------------

def main():

    print("=" * 60)
    print("           ALBION ONLINE KILL DATA SYSTEM")
    print("=" * 60)

    print(f"Collection interval: {POLL_INTERVAL} seconds")

    cycle = 0

    try:

        while True:

            cycle += 1

            print("\n" + "=" * 60)
            print(f"STARTING CYCLE #{cycle}")
            print("=" * 60)

            start_time = time.time()

            # --------------------------------------------------
            # 1. COLLECT KILL DATA
            # --------------------------------------------------

            print("\n[MAIN] Starting kill collector...")

            try:
                collect_all_servers()
            except Exception:
                print("[MAIN] Kill collector failed:")
                traceback.print_exc()

            # --------------------------------------------------
            # 2. GENERATE ALL MATRICES
            # --------------------------------------------------

            print("\n[MAIN] Starting matrix generation...")

            try:
                build_all_matrices()
            except Exception:
                print("[MAIN] Matrix generation failed:")
                traceback.print_exc()

            # --------------------------------------------------
            # 3. WAIT
            # --------------------------------------------------

            elapsed = time.time() - start_time

            print("\n" + "-" * 60)
            print(f"[MAIN] Cycle #{cycle} completed.")
            print(f"[MAIN] Runtime: {elapsed:.1f} seconds")
            print(f"[MAIN] Next cycle in {POLL_INTERVAL} seconds.")
            print("-" * 60)

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("\n[MAIN] Shutdown requested.")

    print("[MAIN] System stopped.")


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    main()

