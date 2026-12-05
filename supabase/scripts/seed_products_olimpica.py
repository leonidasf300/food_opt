"""The Olímpica product pinned for each seed ingredient (especificaciones/06-exclusion-ingredientes.md, Entrega 2).

Chosen by hand on 2026-12-05 from olimpica.com's public catalog API, following the spec's
rules: generic or store brand in a family size where there is one, available, never just
"the first result" (searches return combos and unrelated products). For the original 15,
the closest match to the exito.com product they used to be priced from.

The price is NOT stored here: set_prices_olimpica.py reads it from the store each run.
What is pinned here is which product, and how many grams one unit of it is.

grams = grams in ONE purchase unit, i.e. one unit of `quantity` in the store's cart.
- Products the store sells by weight ("X Kg", measurement_unit Gramo x 1000) are one kg
  per unit: 1000 g. set_prices_olimpica.py checks this against the product's own
  measurement_unit/unit_multiplier whenever the store publishes them.
- Liquids are in mL, treated as ~g (USDA reports oil and milk per 100 g by mass; the
  error is small: olive oil ~0.92 g/mL, milk ~1.03 g/mL).
- Estimates, where the package weight isn't the weight of the food:
  - Eggs: 30 per tray at ~50 g each = 1500 g.
  - Canned tuna: 160 g net, of which ~112 g drained solids (~70%, a typical drained
    weight for tuna in water; the store doesn't publish it). USDA's entry is drained.
  - Pork loin ("Bandeja X Kg"): the store publishes no measurement_unit for it; the name
    says it's sold per kg, so 1000 g. To confirm in the cart (Entrega 3).

Black beans: Olímpica's "Frijol Caraota" (caraota is the Venezuelan/Colombian name for
the black bean), not "Cabeza Negra", which in Colombia usually means black-eyed peas.
"""

from __future__ import annotations

from typing import NamedTuple


class Product(NamedTuple):
    sku_id: str        # items[].itemId
    seller_id: str     # items[].sellers[].sellerId of the offer used
    grams: float       # grams per purchase unit (see module docstring)
    label_es: str      # purchase_unit_label (shown in the app)
    label_en: str      # purchase_unit_label_en


# ingredient name (EN, canonical, as in seed_ingredients.py) -> pinned product
PRODUCTS: dict[str, Product] = {
    # --- the original 15 ---
    "Chicken breast, raw": Product("7516", "1", 1000, "1 kg (pechuga blanca sin piel)", "1 kg (skinless white breast)"),
    "Salmon, raw": Product("2693", "1", 1000, "1 kg (filete fresco)", "1 kg (fresh fillet)"),
    "Egg, whole, raw": Product("2321998", "1", 1500, "Cubeta x30 tipo A (~1500 g)", "Tray of 30, grade A (~1500 g)"),
    "White rice, raw": Product("566554", "1", 5000, "Bolsa 5 kg (DIANA)", "5 kg bag (DIANA)"),
    "Lentils, raw": Product("990477", "1", 1000, "Bolsa 1 kg (OLIMPICA)", "1 kg bag (OLIMPICA)"),
    "Broccoli, raw": Product("633", "1", 1000, "1 kg", "1 kg"),
    "Spinach, raw": Product("3620", "1", 300, "Bolsa 300 g", "300 g bag"),
    "Olive oil": Product("2244049", "1", 450, "Botella 450 ml (OLIMPICA)", "450 ml bottle (OLIMPICA)"),
    "Whole milk": Product("2154211", "1", 900, "Bolsa 900 ml (OLIMPICA)", "900 ml bag (OLIMPICA)"),
    "Greek yogurt, plain": Product("2176429", "1", 500, "Vaso 500 g natural (YIA LIFE)", "500 g tub, plain (YIA LIFE)"),
    "Black beans, raw": Product("2000090", "1", 500, "Bolsa 500 g caraota (OLIMPICA)", "500 g bag, black beans (OLIMPICA)"),
    "Sweet potato, raw": Product("696", "1", 1000, "1 kg", "1 kg"),
    "Rolled oats": Product("2313165", "1", 1100, "Bolsa 1100 g (QUAKER)", "1100 g bag (QUAKER)"),
    "Tofu, raw": Product("2185023", "1", 400, "Paquete 400 g natural (APETEI)", "400 g pack, plain (APETEI)"),
    "Ground beef, 85% lean, raw": Product("19496", "1", 1000, "1 kg (carne molida de res)", "1 kg (ground beef)"),
    # --- the 25 new ones ---
    "Pork, fresh, loin, whole, separable lean and fat, raw": Product("903445", "1", 1000, "1 kg (lomo cañón, OLIMPICA)", "1 kg (boneless loin, OLIMPICA)"),
    "Fish, tuna, light, canned in water, drained solids (Includes foods for USDA's Food Distribution Program)": Product("2318353", "1", 112, "Lata 160 g en agua (~112 g escurrido, OLIMPICA)", "160 g can in water (~112 g drained, OLIMPICA)"),
    "Chicken, broilers or fryers, dark meat, thigh, meat only, raw": Product("11591", "1", 1000, "1 kg (contramuslo deshuesado, MERCAPOLLO)", "1 kg (boneless thigh, MERCAPOLLO)"),
    "Fish, tilapia, raw": Product("6458", "1", 1000, "1 kg (filete)", "1 kg (fillet)"),
    "Chickpeas (garbanzo beans, bengal gram), mature seeds, raw": Product("2000054", "1", 1000, "Bolsa 1 kg (OLIMPICA)", "1 kg bag (OLIMPICA)"),
    "Beans, kidney, red, mature seeds, raw": Product("999047", "1", 1000, "Bolsa 1 kg cargamanto rojo (OLIMPICA)", "1 kg bag, red cargamanto (OLIMPICA)"),
    "Cheese, fresh, queso fresco": Product("540630", "1", 450, "Paquete 450 g (queso campesino)", "450 g pack (fresh farmer's cheese)"),
    "Cheese, mozzarella, whole milk, low moisture": Product("80791", "1", 450, "Paquete 450 g (COLANTA)", "450 g pack (COLANTA)"),
    "Pasta, dry, enriched": Product("1467431", "1", 1000, "Bolsa 1 kg espagueti (PUGLIESE)", "1 kg bag, spaghetti (PUGLIESE)"),
    "Bread, whole-wheat, commercially prepared": Product("1039428", "1", 600, "Bolsa 600 g tajado integral (OLIMPICA)", "600 g sliced whole-wheat loaf (OLIMPICA)"),
    "Cornmeal, degermed, enriched, white": Product("1427096", "1", 1000, "Bolsa 1 kg harina precocida blanca (MEDALLA DE ORO)", "1 kg bag, precooked white corn flour (MEDALLA DE ORO)"),
    "Quinoa, uncooked": Product("2071596", "1", 300, "Bolsa 300 g (DORIA)", "300 g bag (DORIA)"),
    "Tomatoes, red, ripe, raw, year round average": Product("3573", "1", 1000, "1 kg (tomate chonto)", "1 kg (plum tomato)"),
    "Onions, raw": Product("613", "1", 1000, "1 kg (cebolla cabezona blanca)", "1 kg (white onion)"),
    "Carrots, raw": Product("625", "1", 1000, "1 kg", "1 kg"),
    "Peppers, sweet, red, raw": Product("9858", "1", 1000, "1 kg (pimentón rojo)", "1 kg (red bell pepper)"),
    "Potatoes, flesh and skin, raw": Product("5207", "1", 1500, "Bolsa 1,5 kg papa pastusa (OLIMPICA)", "1.5 kg bag, pastusa potato (OLIMPICA)"),
    "Plantains, green, raw": Product("730", "1", 1000, "1 kg", "1 kg"),
    "Cassava, raw": Product("624", "1", 1000, "1 kg", "1 kg"),
    "Bananas, raw": Product("750", "1", 1000, "1 kg", "1 kg"),
    "Mangos, raw": Product("653", "1", 1000, "1 kg (mango Tommy)", "1 kg (Tommy mango)"),
    "Oranges, raw, all commercial varieties": Product("794", "1", 1000, "1 kg (naranja Valencia)", "1 kg (Valencia orange)"),
    "Avocados, raw, all commercial varieties": Product("6950", "1", 1000, "1 kg (aguacate Hass)", "1 kg (Hass avocado)"),
    "Oil, soybean, salad or cooking": Product("2273828", "1", 900, "Botella 900 ml mezcla vegetal (MEDALLA DE ORO)", "900 ml bottle, vegetable blend (MEDALLA DE ORO)"),
    "Peanuts, all types, dry-roasted, with salt": Product("1107985", "1", 200, "Bolsa 200 g salado (MANITOBA)", "200 g bag, salted (MANITOBA)"),
}
