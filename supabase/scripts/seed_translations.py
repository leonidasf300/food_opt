"""ES/EN display names for the seed catalog (see migration 20261110230000_add_name_translations.sql).

Keys are the canonical names already in the DB: ingredients by their English USDA name
(seed_ingredients.py), recipes by their Spanish name (seed_recipes.py). Keep these in
sync when either seed file grows -- set_translations.py reports any name it can't find.
"""

from seed_products_olimpica import PRODUCTS

# ingredient name (EN, canonical) -> Spanish display name
INGREDIENT_NAMES_ES: dict[str, str] = {
    "Chicken breast, raw": "Pechuga de pollo, cruda",
    "Salmon, raw": "Salmón, crudo",
    "Egg, whole, raw": "Huevo entero, crudo",
    "White rice, raw": "Arroz blanco, crudo",
    "Lentils, raw": "Lentejas, crudas",
    "Broccoli, raw": "Brócoli, crudo",
    "Spinach, raw": "Espinaca, cruda",
    "Olive oil": "Aceite de oliva",
    "Whole milk": "Leche entera",
    "Greek yogurt, plain": "Yogur griego natural",
    "Black beans, raw": "Frijoles negros, crudos",
    "Sweet potato, raw": "Batata, cruda",
    "Rolled oats": "Avena en hojuelas",
    "Tofu, raw": "Tofu, crudo",
    "Ground beef, 85% lean, raw": "Carne molida de res, 85% magra, cruda",
    "Pork, fresh, loin, whole, separable lean and fat, raw": "Lomo de cerdo, crudo",
    "Fish, tuna, light, canned in water, drained solids (Includes foods for USDA's Food Distribution Program)": "Atún en agua, escurrido",
    "Chicken, broilers or fryers, dark meat, thigh, meat only, raw": "Muslo de pollo sin piel, crudo",
    "Fish, tilapia, raw": "Tilapia, cruda",
    "Chickpeas (garbanzo beans, bengal gram), mature seeds, raw": "Garbanzos, crudos",
    "Beans, kidney, red, mature seeds, raw": "Fríjol rojo, crudo",
    "Cheese, fresh, queso fresco": "Queso campesino",
    "Cheese, mozzarella, whole milk, low moisture": "Queso mozzarella",
    "Pasta, dry, enriched": "Pasta seca (espagueti)",
    "Bread, whole-wheat, commercially prepared": "Pan tajado integral",
    "Cornmeal, degermed, enriched, white": "Harina de maíz blanco precocida (arepa)",
    "Quinoa, uncooked": "Quinua, cruda",
    "Tomatoes, red, ripe, raw, year round average": "Tomate, crudo",
    "Onions, raw": "Cebolla, cruda",
    "Carrots, raw": "Zanahoria, cruda",
    "Peppers, sweet, red, raw": "Pimentón rojo, crudo",
    "Potatoes, flesh and skin, raw": "Papa con cáscara, cruda",
    "Plantains, green, raw": "Plátano verde, crudo",
    "Cassava, raw": "Yuca, cruda",
    "Bananas, raw": "Banano",
    "Mangos, raw": "Mango",
    "Oranges, raw, all commercial varieties": "Naranja",
    "Avocados, raw, all commercial varieties": "Aguacate",
    "Oil, soybean, salad or cooking": "Aceite vegetal",
    "Peanuts, all types, dry-roasted, with salt": "Maní tostado con sal",
}

# ingredient name (EN, canonical) -> English purchase-unit label. The Spanish label (and
# the English one) live next to the pinned store product in seed_products_olimpica.py, so
# a product change updates both.
PURCHASE_LABELS_EN: dict[str, str] = {name: product.label_en for name, product in PRODUCTS.items()}

# recipe name (ES, canonical) -> English display name
RECIPE_NAMES_EN: dict[str, str] = {
    "Avena con leche": "Oats with milk",
    "Avena con yogurt y leche": "Oats with yogurt and milk",
    "Carne molida con arroz y brócoli": "Ground beef with rice and broccoli",
    "Carne molida con batata": "Ground beef with sweet potato",
    "Carne molida con lentejas y espinaca": "Ground beef with lentils and spinach",
    "Ensalada de huevo y espinaca": "Egg and spinach salad",
    "Frijoles negros con arroz": "Black beans with rice",
    "Frijoles negros con batata": "Black beans with sweet potato",
    "Huevos con batata": "Eggs with sweet potato",
    "Huevos revueltos con espinaca": "Scrambled eggs with spinach",
    "Lentejas con arroz": "Lentils with rice",
    "Lentejas con espinaca": "Lentils with spinach",
    "Pollo con arroz y brócoli": "Chicken with rice and broccoli",
    "Pollo con batata y espinaca": "Chicken with sweet potato and spinach",
    "Pollo con frijoles negros y arroz": "Chicken with black beans and rice",
    "Pollo con lentejas y espinaca": "Chicken with lentils and spinach",
    "Salmón con arroz y brócoli": "Salmon with rice and broccoli",
    "Salmón con batata": "Salmon with sweet potato",
    "Salmón con lentejas y espinaca": "Salmon with lentils and spinach",
    "Tofu con batata y brócoli": "Tofu with sweet potato and broccoli",
    "Tofu con lentejas y espinaca": "Tofu with lentils and spinach",
    "Tofu salteado con arroz y brócoli": "Stir-fried tofu with rice and broccoli",
    "Yogurt con avena": "Yogurt with oats",
    "Arepa con queso campesino y huevo": "Arepa with farmer's cheese and egg",
    "Arepa con aguacate y tomate": "Arepa with avocado and tomato",
    "Tostadas integrales con aguacate y huevo": "Whole-wheat toast with avocado and egg",
    "Pan integral con maní y banano": "Whole-wheat bread with peanuts and banana",
    "Avena con banano y maní": "Oats with banana and peanuts",
    "Batido de mango con yogurt y avena": "Mango smoothie with yogurt and oats",
    "Ensalada de frutas con queso campesino": "Fruit salad with farmer's cheese",
    "Calentado de fríjol rojo con arroz y huevo": "Red bean calentado with rice and egg",
    "Sudado de pollo con papa y yuca": "Chicken stew with potato and cassava",
    "Muslos de pollo al horno con papa y zanahoria": "Baked chicken thighs with potato and carrot",
    "Lomo de cerdo con papa y ensalada": "Pork loin with potato and salad",
    "Lomo de cerdo con plátano y arroz": "Pork loin with plantain and rice",
    "Tilapia con patacón y ensalada": "Tilapia with patacón and salad",
    "Tilapia con yuca y aguacate": "Tilapia with cassava and avocado",
    "Ensalada de atún con papa y zanahoria": "Tuna salad with potato and carrot",
    "Sándwich integral de atún": "Whole-wheat tuna sandwich",
    "Quinua con pollo y verduras": "Quinoa with chicken and vegetables",
    "Espagueti a la boloñesa": "Spaghetti bolognese",
    "Espagueti con pollo, pimentón y mozzarella": "Spaghetti with chicken, bell pepper and mozzarella",
    "Pasta con mozzarella, espinaca y tomate": "Pasta with mozzarella, spinach and tomato",
    "Fríjoles rojos con plátano y aguacate": "Red beans with plantain and avocado",
    "Garbanzos guisados con arroz": "Stewed chickpeas with rice",
    "Ensalada de garbanzos y quinua": "Chickpea and quinoa salad",
    "Ensalada de lentejas con naranja y zanahoria": "Lentil salad with orange and carrot",
    "Tofu salteado con pimentón y papa": "Stir-fried tofu with bell pepper and potato",
}
