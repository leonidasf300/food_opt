"""Starter ingredient list for the first USDA import pass.

Not a curated catalog -- just enough common ingredients (protein/grain/veg/fat staples)
to have real nutrient data to build and test recipes against. Extend freely.

Each entry pins an exact USDA fdcId rather than a search query: free-text search
against FDC's relevance ranking is not reproducible (a "sweet potato, raw" query
matched "Sweet Potato puffs, frozen" over the actual raw entry, for example) --
look up the fdcId once at https://fdc.nal.usda.gov/food-search, verify the
description, and pin it here.
"""

SEED_INGREDIENTS: list[tuple[str, int]] = [
    ("Chicken breast, raw", 2646170),
    ("Salmon, raw", 173686),
    ("Egg, whole, raw", 171287),
    ("White rice, raw", 168877),
    ("Lentils, raw", 172420),
    ("Broccoli, raw", 747447),
    ("Spinach, raw", 168462),
    ("Olive oil", 171413),
    ("Whole milk", 746782),
    ("Greek yogurt, plain", 2259794),
    ("Black beans, raw", 173734),
    ("Sweet potato, raw", 168482),
    ("Rolled oats", 2346396),
    ("Tofu, raw", 172475),
    ("Ground beef, 85% lean, raw", 171796),
    # --- Entrega 2 (especificaciones/06-exclusion-ingredientes.md), added 2026-12-05 ---
    # All from the SR Legacy dataset, imported from its public CSV download by
    # import_usda_csv.py (the FDC API wasn't reachable from here). Name = the USDA
    # description of the pinned fdcId, each checked to be the raw or dry food. Where the
    # store product is processed (canned tuna, roasted salted peanuts, precooked arepa
    # flour, sliced bread) the fdcId matches that product, not a raw equivalent.
    ("Pork, fresh, loin, whole, separable lean and fat, raw", 167818),
    ("Fish, tuna, light, canned in water, drained solids (Includes foods for USDA's Food Distribution Program)", 173709),
    ("Chicken, broilers or fryers, dark meat, thigh, meat only, raw", 173627),
    ("Fish, tilapia, raw", 175176),
    ("Chickpeas (garbanzo beans, bengal gram), mature seeds, raw", 173756),
    ("Beans, kidney, red, mature seeds, raw", 173744),
    ("Cheese, fresh, queso fresco", 172223),
    ("Cheese, mozzarella, whole milk, low moisture", 170846),
    ("Pasta, dry, enriched", 169736),
    ("Bread, whole-wheat, commercially prepared", 172688),
    ("Cornmeal, degermed, enriched, white", 168922),
    ("Quinoa, uncooked", 168874),
    ("Tomatoes, red, ripe, raw, year round average", 170457),
    ("Onions, raw", 170000),
    ("Carrots, raw", 170393),
    ("Peppers, sweet, red, raw", 170108),
    ("Potatoes, flesh and skin, raw", 170026),
    ("Plantains, green, raw", 168215),
    ("Cassava, raw", 169985),
    ("Bananas, raw", 173944),
    ("Mangos, raw", 169910),
    ("Oranges, raw, all commercial varieties", 169097),
    ("Avocados, raw, all commercial varieties", 171705),
    ("Oil, soybean, salad or cooking", 171411),
    ("Peanuts, all types, dry-roasted, with salt", 174262),
]
