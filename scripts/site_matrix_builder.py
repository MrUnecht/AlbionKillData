import json
from pathlib import Path

from scripts.item_images import get_item_image
from scripts.item_names import get_item_id


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
MATRIX_DIR = BASE_DIR / "Data" / "Matrix"
FINALIZED_MATRIX_DIR = BASE_DIR / "Data" / "FinalizedMatrix"

GEAR_SLOTS = ["Head", "Armor", "Shoes", "OffHand", "Cape", "Potion", "Food"]


# --------------------------------------------------
# JSON HELPERS
# --------------------------------------------------

def load_matrix(file_path):
    with file_path.open("r", encoding="utf-8") as file:
        matrix = json.load(file)

    if not isinstance(matrix, dict):
        raise ValueError(f"Invalid matrix structure: {file_path.name}")
    if not isinstance(matrix.get("weapons"), dict):
        raise ValueError(f"Matrix has no weapons object: {file_path.name}")
    return matrix


def save_matrix(matrix, file_path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(matrix, file, separators=(",", ":"), ensure_ascii=False)
    temp_path.replace(file_path)


# --------------------------------------------------
# IMAGE GENERATION
# --------------------------------------------------

def get_image_url(item_id):
    return get_item_image(item_id) if item_id else None


def add_weapon_images(matrix):
    gear_images = matrix.setdefault("gearImages", {})
    mainhand_images = gear_images.setdefault("MainHand", {})

    for weapon_name in matrix["weapons"]:
        item_id = get_item_id(weapon_name)
        image_url = get_image_url(item_id)
        if image_url:
            mainhand_images[weapon_name] = image_url

    if not mainhand_images:
        gear_images.pop("MainHand", None)


# --------------------------------------------------
# MATRIX FINALIZATION
# --------------------------------------------------

def finalize_matrix(matrix):
    root_gear_images = matrix.setdefault("gearImages", {})

    for weapon in matrix["weapons"].values():
        overall = weapon["overall"]

        if overall["fights"] > 0:
            overall["winrate"] = round(
                overall["wins"] / overall["fights"] * 100, 2
            )

        player_appearances = matrix["totalKills"] * 2
        if player_appearances > 0:
            overall["pickrate"] = round(
                overall["picks"] / player_appearances * 100, 2
            )
        overall.pop("picks", None)

        for matchup in weapon["matchups"].values():
            fights = matchup["fights"]
            if fights > 0:
                matchup["winrate"] = round(
                    matchup["wins"] / fights * 100, 2
                )

            samples = matchup["ipSamples"]
            if samples > 0:
                matchup["killerAvgIP"] = round(
                    matchup["killerIPTotal"] / samples, 2
                )
                matchup["victimAvgIP"] = round(
                    matchup["victimIPTotal"] / samples, 2
                )

            matchup.pop("killerIPTotal", None)
            matchup.pop("victimIPTotal", None)
            matchup.pop("ipSamples", None)

            gear_uses = matchup.get("gearUses", {})
            gear_uses.pop("MainHand", None)
            gear_uses.pop("Bag", None)
            gear_uses.pop("Mount", None)

            for slot, slot_uses in list(gear_uses.items()):
                if slot not in GEAR_SLOTS or not isinstance(slot_uses, dict):
                    gear_uses.pop(slot, None)
                    continue

                top_items = sorted(
                    slot_uses.items(),
                    key=lambda item: (-item[1], item[0])
                )[:3]
                if not top_items:
                    gear_uses.pop(slot, None)
                    continue

                gear_uses[slot] = dict(top_items)
                root_slot_images = root_gear_images.setdefault(slot, {})
                for item_name, _uses in top_items:
                    item_id = get_item_id(item_name)
                    image_url = get_image_url(item_id)
                    if image_url and item_name not in root_slot_images:
                        root_slot_images[item_name] = image_url

    for slot in list(root_gear_images):
        if not root_gear_images[slot]:
            del root_gear_images[slot]

    matrix["totalWeapons"] = len(matrix["weapons"])
    return matrix


def build_site_matrices():
    if not MATRIX_DIR.exists():
        raise FileNotFoundError(f"Matrix directory not found: {MATRIX_DIR}")

    matrix_files = sorted(MATRIX_DIR.glob("matrix.*.json"))
    if not matrix_files:
        raise FileNotFoundError(f"No matrix files found in: {MATRIX_DIR}")

    FINALIZED_MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    finalized = 0

    for source_path in matrix_files:
        matrix = load_matrix(source_path)
        add_weapon_images(matrix)
        finalize_matrix(matrix)
        save_matrix(matrix, FINALIZED_MATRIX_DIR / source_path.name)
        finalized += 1
        print(f"[SITE MATRIX] Finalized {source_path.name}")

    print(
        f"[SITE MATRIX] Finalized {finalized} matrices into "
        f"{FINALIZED_MATRIX_DIR}"
    )
    return finalized


if __name__ == "__main__":
    build_site_matrices()
