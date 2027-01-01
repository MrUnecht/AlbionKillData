
import json
import re
import requests

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
ITEMS_FILE = BASE_DIR / "Data" / "Items" / "items.json"

ITEMS_URL = (
    "https://raw.githubusercontent.com/"
    "ao-data/ao-bin-dumps/master/formatted/items.json"
)

LANGUAGE = "EN-US"

# Remove these prefixes from localized weapon names.
TIER_PREFIXES = (
    "Novice's ",
    "Beginner's ",
    "Journeyman's ",
    "Adept's ",
    "Expert's ",
    "Master's ",
    "Grandmaster's ",
    "Elder's "
)


def download_item_database():
    ITEMS_FILE.parent.mkdir(parents=True, exist_ok=True)

    print("[ITEMS] Downloading item database...")

    response = requests.get(ITEMS_URL, timeout=60)
    response.raise_for_status()

    ITEMS_FILE.write_bytes(response.content)


def normalize_item_id(item_id):
    """Remove tier and enchantment from an Albion item ID."""

    if not item_id:
        return None

    item_id = item_id.split("@")[0]
    item_id = re.sub(r"^T\d+_", "", item_id)

    return item_id


def remove_tier_prefix(name):
    """Remove tier-specific prefixes from localized names."""

    if not name:
        return name

    for prefix in TIER_PREFIXES:
        if name.startswith(prefix):
            return name[len(prefix):]

    return name


def load_item_database():
    if not ITEMS_FILE.exists():
        download_item_database()

    with open(ITEMS_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    item_names = {}
    item_ids_by_name = {}
    item_image_ids_by_name = {}

    for item in data:
        item_id = item.get("UniqueName")

        if not item_id:
            continue

        localized_names = item.get("LocalizedNames") or {}
        name = localized_names.get(LANGUAGE)

        if not name:
            continue

        normalized_id = normalize_item_id(item_id)

        if not normalized_id:
            continue

        display_name = remove_tier_prefix(name)

        # Keep the first matching localized name for each normalized ID.
        if normalized_id not in item_names:
            item_names[normalized_id] = display_name

        # Reverse lookup: display name -> normalized item ID.
        item_ids_by_name.setdefault(display_name, normalized_id)

        # Keep a tiered original ID for item image lookup. Consumable image
        # tiers matter, while gear and weapon images are promoted to T8 later.
        item_image_ids_by_name.setdefault(display_name, item_id)

    print(f"[ITEMS] Loaded {len(item_names)} normalized item names.")

    return item_names, item_ids_by_name, item_image_ids_by_name


ITEM_NAMES, ITEM_IDS_BY_NAME, ITEM_IMAGE_IDS_BY_NAME = load_item_database()


def normalize_weapon(item_id):
    if not item_id:
        return None

    normalized_id = normalize_item_id(item_id)

    name = ITEM_NAMES.get(normalized_id)

    if name:
        return name

    print(f"[ITEMS] Unknown item ID: {item_id}")
    return item_id


def get_item_id(item_name):
    """Get the normalized Albion item ID from its localized name."""
    if not item_name:
        return None

    return ITEM_IDS_BY_NAME.get(item_name)


def get_item_image_id(item_name):
    """Get a tier-preserving Albion item ID from its display name."""
    if not item_name:
        return None

    return ITEM_IMAGE_IDS_BY_NAME.get(item_name)
