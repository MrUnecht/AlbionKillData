
import sys
import webbrowser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.item_images import get_item_image


# --------------------------------------------------
# TEST ITEMS
# --------------------------------------------------

test_items = [
    "Roasted Whitefog Snapper",
]


# --------------------------------------------------
# TEST
# --------------------------------------------------

for item_id in test_items:

    print("\n" + "=" * 60)

    image_url = get_item_image(item_id)

    print(f"Item ID: {item_id}")

    if not image_url:
        print("ERROR: Could not generate image URL!")
        continue

    print(f"Image:   {image_url}")

    webbrowser.open(image_url)
