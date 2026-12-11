
import webbrowser

from scripts.item_images import get_item_image


# --------------------------------------------------
# TEST ITEMS
# --------------------------------------------------

test_items = [
    "T6_MEAL_STEW",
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
