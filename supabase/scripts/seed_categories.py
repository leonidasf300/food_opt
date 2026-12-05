"""Category of each seed ingredient (see migration 20261205162946_ingredient_categories_and_exclusions.sql).

Keys are the canonical English USDA names already in the DB (seed_ingredients.py). Values
must be one of the keys allowed by the ingredients_category_valid check; the display names
for each key live in the frontend (frontend/src/lib/i18n/messages.ts). Keep this in sync
when seed_ingredients.py grows -- set_categories.py reports any name it can't find.
"""

CATEGORIES: tuple[str, ...] = (
    "animal_protein",
    "plant_protein",
    "dairy",
    "grains",
    "vegetables",
    "tubers",
    "fruits",
    "fats",
)

# ingredient name (EN, canonical) -> category key
INGREDIENT_CATEGORIES: dict[str, str] = {
    "Chicken breast, raw": "animal_protein",
    "Salmon, raw": "animal_protein",
    "Egg, whole, raw": "animal_protein",
    "Ground beef, 85% lean, raw": "animal_protein",
    "Lentils, raw": "plant_protein",
    "Black beans, raw": "plant_protein",
    "Tofu, raw": "plant_protein",
    "Whole milk": "dairy",
    "Greek yogurt, plain": "dairy",
    "White rice, raw": "grains",
    "Rolled oats": "grains",
    "Broccoli, raw": "vegetables",
    "Spinach, raw": "vegetables",
    "Sweet potato, raw": "tubers",
    "Olive oil": "fats",
}
