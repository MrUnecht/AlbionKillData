
import re


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

IMAGE_BASE_URL = "https://render.albiononline.com/v1/item"

GEAR_IMAGE_TIER = 8
DEFAULT_IMAGE_TIER = 8

IMAGE_QUALITY = 1
IMAGE_SIZE = 128
ITEM_ID_PATTERN = re.compile(r"^(?:T\d+_)?[A-Z0-9_]+(?:@\d+)?$")


# --------------------------------------------------
# ITEM ID
# --------------------------------------------------

def parse_item_id(item_id):
    """
    Extract tier and normalized item ID.

    Example:
    T7_POTION_REVIVE@2 -> (7, POTION_REVIVE)
    T8_MAIN_SWORD      -> (8, MAIN_SWORD)
    POTION_REVIVE      -> (None, POTION_REVIVE)
    """

    if not isinstance(item_id, str) or not item_id:
        return None, None

    item_id = item_id.split("@")[0]

    match = re.match(r"^T(\d+)_(.+)$", item_id)

    if match:
        tier = int(match.group(1))
        normalized_id = match.group(2)
    else:
        tier = None
        normalized_id = item_id

    return tier, normalized_id


# --------------------------------------------------
# ITEM CATEGORY
# --------------------------------------------------

def is_consumable(item_id):
    """
    Food and potions use their actual item tier.
    """

    return item_id.startswith((
        "POTION_",
        "FOOD_",
        "MEAL_"
    ))


# --------------------------------------------------
# IMAGE URL
# --------------------------------------------------

def get_item_image(item_id):
    """
    Generate an Albion Render Service image URL from an item ID or display name.

    Weapons and gear:
        Always T8.

    Food and potions:
        Use the actual tier from the original item ID.
        Fall back to DEFAULT_IMAGE_TIER if no tier exists.
    """

    if not isinstance(item_id, str) or not item_id:
        return None

    if not ITEM_ID_PATTERN.fullmatch(item_id):
        from scripts.item_names import get_item_image_id

        item_id = get_item_image_id(item_id)
        if not item_id:
            return None

    tier, normalized_id = parse_item_id(item_id)

    if not normalized_id:
        return None

    if is_consumable(normalized_id):

        image_tier = (
            tier if tier is not None
            else DEFAULT_IMAGE_TIER
        )

    else:
        image_tier = GEAR_IMAGE_TIER

    image_id = f"T{image_tier}_{normalized_id}"

    return (
        f"{IMAGE_BASE_URL}/{image_id}.png"
        f"?quality={IMAGE_QUALITY}"
        f"&size={IMAGE_SIZE}"
    )


# --------------------------------------------------
# WEAPON IMAGE
# --------------------------------------------------

def get_weapon_image(item_id):
    """
    Weapons always use T8 images.
    """

    return get_item_image(item_id)
