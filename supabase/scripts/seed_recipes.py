"""Sample recipes for local/dev testing of the optimizer, built from the USDA seed
ingredients (seed_ingredients.py). Not a curated catalog -- just enough variety to
exercise the solver. The first 23 use the original 15 ingredients; the 25 added for
Entrega 2 (especificaciones/06-exclusion-ingredientes.md) use each new ingredient at
least twice and keep enough recipes without animal protein, without dairy and without
grains for plans to stay possible when a whole category is turned off.

Quantities are in grams (raw ingredient weight), matching the base unit of
ingredient_nutrients.amount_per_100_units and purchase_unit_size (see
set_prices_olimpica.py for why that unit choice matters).
"""

RECIPES: list[dict] = [
    {
        "name": "Pollo con arroz y brócoli",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Chicken breast, raw", 150),
            ("White rice, raw", 75),
            ("Broccoli, raw", 100),
        ],
    },
    {
        "name": "Salmón con batata",
        "prep_time_minutes": 20,
        "ingredients": [
            ("Salmon, raw", 150),
            ("Sweet potato, raw", 200),
            ("Olive oil", 10),
        ],
    },
    {
        "name": "Lentejas con espinaca",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Lentils, raw", 80),
            ("Spinach, raw", 60),
            ("Olive oil", 10),
        ],
    },
    {
        "name": "Tofu salteado con arroz y brócoli",
        "prep_time_minutes": 20,
        "ingredients": [
            ("Tofu, raw", 150),
            ("White rice, raw", 75),
            ("Broccoli, raw", 100),
            ("Olive oil", 10),
        ],
    },
    {
        "name": "Yogurt con avena",
        "prep_time_minutes": 5,
        "ingredients": [
            ("Greek yogurt, plain", 200),
            ("Rolled oats", 50),
        ],
    },
    {
        "name": "Carne molida con batata",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Ground beef, 85% lean, raw", 150),
            ("Sweet potato, raw", 200),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Huevos revueltos con espinaca",
        "prep_time_minutes": 10,
        "ingredients": [
            ("Egg, whole, raw", 120),
            ("Spinach, raw", 60),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Frijoles negros con arroz",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Black beans, raw", 80),
            ("White rice, raw", 75),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Salmón con arroz y brócoli",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Salmon, raw", 150),
            ("White rice, raw", 75),
            ("Broccoli, raw", 100),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Pollo con batata y espinaca",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Chicken breast, raw", 150),
            ("Sweet potato, raw", 200),
            ("Spinach, raw", 60),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Lentejas con arroz",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Lentils, raw", 80),
            ("White rice, raw", 75),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Tofu con lentejas y espinaca",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Tofu, raw", 150),
            ("Lentils, raw", 60),
            ("Spinach, raw", 60),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Huevos con batata",
        "prep_time_minutes": 15,
        "ingredients": [
            ("Egg, whole, raw", 120),
            ("Sweet potato, raw", 150),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Avena con leche",
        "prep_time_minutes": 5,
        "ingredients": [
            ("Rolled oats", 60),
            ("Whole milk", 250),
        ],
    },
    {
        "name": "Avena con yogurt y leche",
        "prep_time_minutes": 5,
        "ingredients": [
            ("Rolled oats", 50),
            ("Greek yogurt, plain", 150),
            ("Whole milk", 100),
        ],
    },
    {
        "name": "Carne molida con arroz y brócoli",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Ground beef, 85% lean, raw", 150),
            ("White rice, raw", 75),
            ("Broccoli, raw", 100),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Pollo con lentejas y espinaca",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Chicken breast, raw", 150),
            ("Lentils, raw", 80),
            ("Spinach, raw", 60),
        ],
    },
    {
        "name": "Frijoles negros con batata",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Black beans, raw", 80),
            ("Sweet potato, raw", 200),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Tofu con batata y brócoli",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Tofu, raw", 150),
            ("Sweet potato, raw", 150),
            ("Broccoli, raw", 100),
            ("Olive oil", 5),
        ],
    },
    {
        "name": "Ensalada de huevo y espinaca",
        "prep_time_minutes": 10,
        "ingredients": [
            ("Egg, whole, raw", 120),
            ("Spinach, raw", 80),
            ("Olive oil", 10),
        ],
    },
    {
        "name": "Salmón con lentejas y espinaca",
        "prep_time_minutes": 25,
        "ingredients": [
            ("Salmon, raw", 150),
            ("Lentils, raw", 80),
            ("Spinach, raw", 60),
        ],
    },
    {
        "name": "Carne molida con lentejas y espinaca",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Ground beef, 85% lean, raw", 150),
            ("Lentils, raw", 80),
            ("Spinach, raw", 60),
        ],
    },
    {
        "name": "Pollo con frijoles negros y arroz",
        "prep_time_minutes": 30,
        "ingredients": [
            ("Chicken breast, raw", 150),
            ("Black beans, raw", 80),
            ("White rice, raw", 75),
        ],
    },
]

# Canonical names of the ingredients added in Entrega 2, so the recipes below stay readable.
PORK = "Pork, fresh, loin, whole, separable lean and fat, raw"
TUNA = "Fish, tuna, light, canned in water, drained solids (Includes foods for USDA's Food Distribution Program)"
THIGH = "Chicken, broilers or fryers, dark meat, thigh, meat only, raw"
TILAPIA = "Fish, tilapia, raw"
CHICKPEAS = "Chickpeas (garbanzo beans, bengal gram), mature seeds, raw"
RED_BEANS = "Beans, kidney, red, mature seeds, raw"
QUESO = "Cheese, fresh, queso fresco"
MOZZARELLA = "Cheese, mozzarella, whole milk, low moisture"
PASTA = "Pasta, dry, enriched"
BREAD = "Bread, whole-wheat, commercially prepared"
AREPA_FLOUR = "Cornmeal, degermed, enriched, white"
QUINOA = "Quinoa, uncooked"
TOMATO = "Tomatoes, red, ripe, raw, year round average"
ONION = "Onions, raw"
CARROT = "Carrots, raw"
PEPPER = "Peppers, sweet, red, raw"
POTATO = "Potatoes, flesh and skin, raw"
PLANTAIN = "Plantains, green, raw"
CASSAVA = "Cassava, raw"
BANANA = "Bananas, raw"
MANGO = "Mangos, raw"
ORANGE = "Oranges, raw, all commercial varieties"
AVOCADO = "Avocados, raw, all commercial varieties"
VEG_OIL = "Oil, soybean, salad or cooking"
PEANUTS = "Peanuts, all types, dry-roasted, with salt"


def _recipe(name: str, prep_time_minutes: int, *ingredients: tuple[str, float]) -> dict:
    return {"name": name, "prep_time_minutes": prep_time_minutes, "ingredients": list(ingredients)}


RECIPES += [
    # Desayunos
    _recipe("Arepa con queso campesino y huevo", 15, (AREPA_FLOUR, 80), (QUESO, 50), ("Egg, whole, raw", 100), (VEG_OIL, 5)),
    _recipe("Arepa con aguacate y tomate", 15, (AREPA_FLOUR, 80), (AVOCADO, 80), (TOMATO, 60), (VEG_OIL, 5)),
    _recipe("Tostadas integrales con aguacate y huevo", 10, (BREAD, 80), (AVOCADO, 70), ("Egg, whole, raw", 100)),
    _recipe("Pan integral con maní y banano", 5, (BREAD, 80), (PEANUTS, 30), (BANANA, 120)),
    _recipe("Avena con banano y maní", 10, ("Rolled oats", 60), ("Whole milk", 250), (BANANA, 120), (PEANUTS, 20)),
    _recipe("Batido de mango con yogurt y avena", 5, (MANGO, 200), ("Greek yogurt, plain", 150), ("Rolled oats", 30)),
    _recipe("Ensalada de frutas con queso campesino", 10, (MANGO, 150), (BANANA, 100), (ORANGE, 150), (QUESO, 40)),
    # Almuerzos y cenas con proteína animal
    _recipe("Calentado de fríjol rojo con arroz y huevo", 40, (RED_BEANS, 70), ("White rice, raw", 60), ("Egg, whole, raw", 100), (ONION, 30), (VEG_OIL, 10)),
    _recipe("Sudado de pollo con papa y yuca", 45, (THIGH, 150), (POTATO, 150), (CASSAVA, 100), (TOMATO, 80), (ONION, 40)),
    _recipe("Muslos de pollo al horno con papa y zanahoria", 50, (THIGH, 150), (POTATO, 200), (CARROT, 80), (VEG_OIL, 10)),
    _recipe("Lomo de cerdo con papa y ensalada", 35, (PORK, 150), (POTATO, 200), (TOMATO, 80), (ONION, 30), (VEG_OIL, 10)),
    _recipe("Lomo de cerdo con plátano y arroz", 40, (PORK, 150), (PLANTAIN, 150), ("White rice, raw", 60), (VEG_OIL, 10)),
    _recipe("Tilapia con patacón y ensalada", 35, (TILAPIA, 180), (PLANTAIN, 150), (TOMATO, 80), (ONION, 30), (VEG_OIL, 15)),
    _recipe("Tilapia con yuca y aguacate", 40, (TILAPIA, 180), (CASSAVA, 200), (AVOCADO, 60), (TOMATO, 60)),
    _recipe("Ensalada de atún con papa y zanahoria", 25, (TUNA, 112), (POTATO, 200), (CARROT, 60), (ONION, 30), ("Olive oil", 10)),
    _recipe("Sándwich integral de atún", 10, (TUNA, 112), (BREAD, 80), (TOMATO, 50), (ONION, 20)),
    _recipe("Quinua con pollo y verduras", 30, ("Chicken breast, raw", 120), (QUINOA, 70), (PEPPER, 60), (CARROT, 60), ("Olive oil", 10)),
    _recipe("Espagueti a la boloñesa", 35, (PASTA, 90), ("Ground beef, 85% lean, raw", 120), (TOMATO, 120), (ONION, 40), (CARROT, 40), ("Olive oil", 10)),
    _recipe("Espagueti con pollo, pimentón y mozzarella", 30, (PASTA, 90), ("Chicken breast, raw", 120), (PEPPER, 80), (ONION, 30), (MOZZARELLA, 30), ("Olive oil", 10)),
    # Sin proteína animal
    _recipe("Pasta con mozzarella, espinaca y tomate", 25, (PASTA, 90), (MOZZARELLA, 60), ("Spinach, raw", 60), (TOMATO, 80), ("Olive oil", 10)),
    _recipe("Fríjoles rojos con plátano y aguacate", 50, (RED_BEANS, 80), (PLANTAIN, 150), (AVOCADO, 70), (ONION, 30), (TOMATO, 40)),
    _recipe("Garbanzos guisados con arroz", 50, (CHICKPEAS, 80), ("White rice, raw", 60), (TOMATO, 80), (ONION, 40), (CARROT, 50), (VEG_OIL, 10)),
    _recipe("Ensalada de garbanzos y quinua", 30, (CHICKPEAS, 70), (QUINOA, 50), (TOMATO, 80), (PEPPER, 60), (ONION, 30), ("Olive oil", 10)),
    _recipe("Ensalada de lentejas con naranja y zanahoria", 35, ("Lentils, raw", 80), (ORANGE, 150), (CARROT, 60), (ONION, 20), ("Olive oil", 10)),
    _recipe("Tofu salteado con pimentón y papa", 25, ("Tofu, raw", 150), (PEPPER, 80), (ONION, 40), (POTATO, 150), (VEG_OIL, 10)),
]
