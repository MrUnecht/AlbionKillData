from scripts.item_names import normalize_weapon

test_ids = [
    "T6_MEAL_STEW",
]

for item_id in test_ids:
    print(item_id, "->", normalize_weapon(item_id))