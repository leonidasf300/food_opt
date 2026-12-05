"""Read the current Olímpica price of every pinned product and store it on its ingredient.

Replaces set_prices_co.py (prices read by hand from exito.com on 2026-09-22). Which
product each ingredient maps to is still a manual decision, pinned in
seed_products_olimpica.py; this script only reads that product's current price, so
refreshing prices = running it again.

Source: Olímpica's public VTEX APIs, two requests per ingredient with a pause between
ingredients, plain identifying User-Agent, no other headers:
  1. GET  /api/catalog_system/pub/products/search?fq=skuId:<itemId>  -- product name,
     availability, and the package size it publishes (to cross-check the pinned grams).
  2. POST /api/checkout/pub/orderForms/simulation?sc=1  (one item, quantity 1, seller,
     country COL, no postal code, no session) -- the PRICE, from the cart's own pricing.
If the store answers with anything other than JSON (a block page, a challenge) or an
HTTP error, the script stops and reports instead of retrying.

Which price: the REGULAR price the store's cart engine gives with no session (no
campaign): listPrice when it differs from price (a promotion). It matches the catalog
search's ListPrice. Checked on 2026-12-05 by opening a cart link (Entrega 3): a browser
session gets the store's default location (Barranquilla, zip 08001) with the campaign
"promociones-costa", and that campaign lowers some products sold by weight (tomato
20,000 -> 4,500, broccoli 13,980 -> 9,800, avocado 13,200 -> 11,900; pork loin went
up, 24,000 -> 28,950). That is a session-bound promotion, so it isn't stored: the
cart total the user sees in the store can differ from the app's.

Which city: the store's DEFAULT location, which is Barranquilla (the site says "Estás
viendo productos para Barranquilla"; sales channel 1). The spec asked for Medellín, but
the city lives in the store's session (chosen in its own selector), not in any
parameter these APIs take: the simulation with any postal code (Medellín 050001, and
also Bogotá or Barranquilla) answers seller 1's items with no price. Decided on
2026-12-05 to accept the store's default location (Barranquilla).

Writes, per ingredient (matched by name, source = 'usda'):
  purchase_unit_label / _size / _price, retailer = 'olimpica', retailer_sku_id,
  retailer_seller_id, retailer_product_name, price_updated_at = now().
purchase_unit_size is in grams, liquids included (see seed_products_olimpica.py).
Saved plans keep their old shopping-list prices; nothing is recalculated.

Usage: same env as the other scripts (.env with SUPABASE_DB_URL, or the local default --
see the CLAUDE.md warning about leaving SUPABASE_DB_URL uncommented). Run after the
ingredients exist (import_usda.py / import_usda_csv.py).
    python set_prices_olimpica.py
"""

from __future__ import annotations

import os
import time

import psycopg
import requests
from dotenv import load_dotenv

from seed_products_olimpica import PRODUCTS, Product

load_dotenv()

DEFAULT_LOCAL_DB_URL = "postgresql://postgres:postgres@127.0.0.1:58322/postgres"
CATALOG_URL = "https://www.olimpica.com/api/catalog_system/pub/products/search"
SIMULATION_URL = "https://www.olimpica.com/api/checkout/pub/orderForms/simulation"
SALES_CHANNEL = "1"  # the store's default; same value the cart link uses (frontend/src/lib/cartLink.ts)
USER_AGENT = "food-opt price refresh (local script)"
PAUSE_SECONDS = 1.5


class StoreBlocked(RuntimeError):
    """The store answered with something that isn't catalog JSON: stop, don't work around it."""


def _json(response: requests.Response):
    if response.status_code != 200 or "json" not in response.headers.get("content-type", ""):
        raise StoreBlocked(f"HTTP {response.status_code}, content-type {response.headers.get('content-type')!r}")
    return response.json()


def fetch_offer(session: requests.Session, product: Product) -> dict:
    results = _json(session.get(CATALOG_URL, params={"fq": f"skuId:{product.sku_id}"}, timeout=20))
    if not results:
        raise LookupError("product not found")
    item_data = results[0]
    item = next((i for i in item_data["items"] if i["itemId"] == product.sku_id), None)
    if item is None:
        raise LookupError("SKU not in the product's items")
    seller = next((s for s in item["sellers"] if s["sellerId"] == product.seller_id), None)
    if seller is None:
        raise LookupError(f"no offer from seller {product.seller_id}")
    offer = seller["commertialOffer"]
    if not offer.get("IsAvailable"):
        raise LookupError("not available")
    simulation = _json(
        session.post(
            SIMULATION_URL,
            params={"sc": SALES_CHANNEL},
            json={"items": [{"id": product.sku_id, "quantity": 1, "seller": product.seller_id}], "country": "COL"},
            timeout=20,
        )
    )
    sim_item = next((i for i in simulation.get("items", []) if i["id"] == product.sku_id), None)
    if sim_item is None or sim_item.get("availability") != "available" or not sim_item.get("price"):
        raise LookupError(f"cart doesn't price it ({sim_item and sim_item.get('availability')})")
    # Amounts come in cents. Regular price, not the promotion: listPrice when it's higher.
    price = max(sim_item["price"], sim_item.get("listPrice") or 0) / 100
    return {
        "price": price,
        "catalog_price": offer["Price"],
        "name": item_data["productName"],
        "package": _published_grams(item_data),
    }


def _published_grams(item_data: dict) -> float | None:
    """Grams per unit from the product's own measurement fields, when it publishes them sensibly."""
    unit = (item_data.get("measurement_unit") or [None])[0]
    multiplier = (item_data.get("unit_multiplier") or [None])[0]
    try:
        if unit in ("Gramo", "Mililitro"):
            return float(multiplier)
        if multiplier and str(multiplier).lower() == "ml":  # some products have the two fields swapped
            return float(unit)
    except (TypeError, ValueError):
        pass
    return None


def main() -> int:
    db_url = os.environ.get("SUPABASE_DB_URL", DEFAULT_LOCAL_DB_URL)
    print(f"Target: {'LOCAL' if db_url == DEFAULT_LOCAL_DB_URL else 'SUPABASE_DB_URL from env (NOT local)'}")
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    updated, problems = 0, []
    # prepare_threshold=None: required against Supabase's transaction-mode pooler.
    with psycopg.connect(db_url, autocommit=True, prepare_threshold=None) as conn, conn.cursor() as cur:
        for i, (name, product) in enumerate(PRODUCTS.items()):
            if i:
                time.sleep(PAUSE_SECONDS)
            try:
                offer = fetch_offer(session, product)
            except StoreBlocked as exc:
                print(f"STOPPED at {name!r}: the store didn't answer with catalog data ({exc}).")
                problems.append((name, "stopped: store blocked"))
                break
            except (LookupError, requests.RequestException) as exc:
                problems.append((name, f"sku {product.sku_id}: {exc}"))
                continue
            published = offer["package"]
            if published is not None and published != product.grams:
                note = f" (store publishes {published:g} per unit; pinned {product.grams:g} g on purpose?)"
            else:
                note = ""
            cur.execute(
                """
                update public.ingredients
                set purchase_unit_label = %s, purchase_unit_size = %s, purchase_unit_price = %s,
                    retailer = 'olimpica', retailer_sku_id = %s, retailer_seller_id = %s,
                    retailer_product_name = %s, price_updated_at = now()
                where name = %s and source = 'usda'
                """,
                (product.label_es, product.grams, offer["price"], product.sku_id, product.seller_id, offer["name"], name),
            )
            if cur.rowcount == 0:
                problems.append((name, "ingredient not in the DB (run the import first)"))
                continue
            updated += 1
            differs = f"  [catalog search says {offer['catalog_price']:,.0f}]" if offer["catalog_price"] != offer["price"] else ""
            print(f"  {offer['price']:>9,.0f} COP  {product.grams:>6g} g  {offer['name']}{note}{differs}")

    print(f"Updated {updated}/{len(PRODUCTS)} ingredients.")
    for name, reason in problems:
        print(f"  NOT UPDATED {name!r}: {reason}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
