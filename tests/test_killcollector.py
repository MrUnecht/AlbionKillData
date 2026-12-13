
from scripts.kill_collector import collect_all_servers


# --------------------------------------------------
# TEST KILL COLLECTOR
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("           ALBION KILL COLLECTOR TEST")
    print("=" * 60)

    try:

        total_new = collect_all_servers()

        print("\n" + "=" * 60)
        print("KILL COLLECTION COMPLETED")
        print(f"New kills collected: {total_new}")
        print("=" * 60)

    except Exception as error:

        print("\n[KILL COLLECTOR TEST] ERROR:")
        print(error)

        raise
