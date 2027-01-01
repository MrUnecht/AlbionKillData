
import shutil
import threading
import time
import webbrowser

from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DASHBOARD_DIR = BASE_DIR / "dashboard"
DATA_DIR = BASE_DIR / "Data" / "FinalizedMatrix"
SITE_DIR = BASE_DIR / "site"

HOST = "127.0.0.1"
PORT = 8000

DASHBOARD_FILES = [
    "index.html",
    "style.css",
    "dashboard.js",
]


# --------------------------------------------------
# BUILD WEBSITE
# --------------------------------------------------

def build_site():

    print("=" * 60)
    print("          ALBION KILL DATA - WEBSITE TEST")
    print("=" * 60)

    # Create site directory
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    print("\n[1/3] Copying dashboard files...")

    for filename in DASHBOARD_FILES:

        source = DASHBOARD_DIR / filename
        destination = SITE_DIR / filename

        if not source.exists():
            raise FileNotFoundError(f"Missing dashboard file: {source}")

        shutil.copy2(source, destination)

        print(f"  Copied: {filename}")

    # Copy matrix JSON files
    print("\n[2/3] Copying matrix data...")

    target_data_dir = SITE_DIR / "Data" / "Matrix"
    target_data_dir.mkdir(parents=True, exist_ok=True)

    if not DATA_DIR.exists():
        raise FileNotFoundError(f"Matrix directory not found: {DATA_DIR}")

    matrix_files = list(DATA_DIR.glob("*.json"))

    for file in matrix_files:
        shutil.copy2(file, target_data_dir / file.name)

    print(f"  Copied {len(matrix_files)} matrix files.")

    if not matrix_files:
        print("  WARNING: No matrix JSON files found!")

    print("\n[3/3] Website successfully prepared.")

    print(f"\nWebsite directory: {SITE_DIR}")


# --------------------------------------------------
# START WEB SERVER
# --------------------------------------------------

def start_server():

    class QuietHandler(SimpleHTTPRequestHandler):

        def log_message(self, format, *args):
            print(f"[HTTP] {args[0]}")

    handler = lambda *args, **kwargs: QuietHandler(
        *args,
        directory=str(SITE_DIR),
        **kwargs
    )

    server = ThreadingHTTPServer((HOST, PORT), handler)

    url = f"http://{HOST}:{PORT}/"

    print("\n" + "=" * 60)
    print("WEBSITE SERVER RUNNING")
    print("=" * 60)
    print(f"\nURL: {url}")
    print("\nPress CTRL+C to stop the server.")

    # Open browser after server starts
    threading.Timer(1, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nStopping website server...")

    finally:
        server.server_close()
        print("Server stopped.")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    try:
        build_site()
        start_server()

    except OSError as error:
        print(f"\nERROR: {error}")

    except Exception as error:
        print(f"\nUNEXPECTED ERROR: {error}")
        raise
