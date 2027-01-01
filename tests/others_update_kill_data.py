import json
import re
from pathlib import Path


TEST_DIR = Path(__file__).resolve().parent
INPUT_DIR = TEST_DIR / "Data" / "KillData"
DATABASE_FILENAME = re.compile(r"^kills\.(\d{4}-\d{2}-\d{2})\.json$")


def get_file_date(file_path):
    match = DATABASE_FILENAME.fullmatch(file_path.name)
    if not match:
        raise ValueError(f"Invalid kill database filename: {file_path.name}")

    # Validate the date and return it in canonical YYYY-MM-DD format.
    from datetime import date

    return date.fromisoformat(match.group(1)).isoformat()


def add_info(file_path):
    file_date = get_file_date(file_path)

    with file_path.open("r", encoding="utf-8") as file:
        database = json.load(file)

    if not isinstance(database, dict):
        raise ValueError(f"Kill database must be a JSON object: {file_path}")

    info = database.get("info")
    if not isinstance(info, dict):
        info = {}
        database["info"] = info

    info["date"] = file_date
    if not isinstance(info.get("matrix"), bool):
        info["matrix"] = False

    temp_file = file_path.with_suffix(file_path.suffix + ".tmp")
    try:
        with temp_file.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(
                database,
                file,
                separators=(",", ":"),
                ensure_ascii=False
            )

        temp_file.replace(file_path)
    finally:
        if temp_file.exists():
            temp_file.unlink()


def main():
    files = sorted(INPUT_DIR.glob("kills.*.json"))

    for file_path in files:
        add_info(file_path)
        print(f"Updated {file_path.name}")

    print(f"Updated {len(files)} kill database files.")


if __name__ == "__main__":
    main()
