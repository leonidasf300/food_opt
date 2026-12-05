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
    "Pork, fresh, loin, whole, separable lean and fat, raw": "animal_protein",
    "Fish, tuna, light, canned in water, drained solids (Includes foods for USDA's Food Distribution Program)": "animal_protein",
    "Chicken, broilers or fryers, dark meat, thigh, meat only, raw": "animal_protein",
    "Fish, tilapia, raw": "animal_protein",
    "Chickpeas (garbanzo beans, bengal gram), mature seeds, raw": "plant_protein",
    "Beans, kidney, red, mature seeds, raw": "plant_protein",
    "Cheese, fresh, queso fresco": "dairy",
    "Cheese, mozzarella, whole milk, low moisture": "dairy",
    "Pasta, dry, enriched": "grains",
    "Bread, whole-wheat, commercially prepared": "grains",
    "Cornmeal, degermed, enriched, white": "grains",
    "Quinoa, uncooked": "grains",
    "Tomatoes, red, ripe, raw, year round average": "vegetables",
    "Onions, raw": "vegetables",
    "Carrots, raw": "vegetables",
    "Peppers, sweet, red, raw": "vegetables",
    "Potatoes, flesh and skin, raw": "tubers",
    "Plantains, green, raw": "tubers",
    "Cassava, raw": "tubers",
    "Bananas, raw": "fruits",
    "Mangos, raw": "fruits",
    "Oranges, raw, all commercial varieties": "fruits",
    "Avocados, raw, all commercial varieties": "fruits",
    "Oil, soybean, salad or cooking": "fats",
    "Peanuts, all types, dry-roasted, with salt": "fats",
}
