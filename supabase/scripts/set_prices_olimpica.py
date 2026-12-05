"""Read the current Olímpica price of every pinned product and store it on its ingredient.

Replaces set_prices_co.py (prices read by hand from exito.com on 2026-09-22). Which
product each ingredient maps to is still a manual decision, pinned in
seed_products_olimpica.py; this script only reads that product's current price, so
refreshing prices = running it again.

Source: Olímpica's public VTEX catalog API, one request per ingredient with a pause in
between, plain identifying User-Agent, no other headers:
    GET https://www.olimpica.com/api/catalog_system/pub/products/search?fq=skuId:<itemId>
If the store answers with anything other than JSON (a block page, a challenge) or an
HTTP error, the script stops and reports instead of retrying.

Which price: the CATALOG price of seller "1" (Olímpica itself), regular price, not the
promotion (ListPrice when it differs from Price). The spec asked for the Medellín price
via VTEX's checkout simulation (POST /api/checkout/pub/orderForms/simulation with
country COL + postal code 050001). Tried on 2026-12-05: with a Medellín postal code it
answers every item as unavailable (withoutPriceFulfillment for seller 1, withoutStock for
the regional sellers the region lookup returns) and gives no price; it only prices items
with no postal code, which is the same default sales channel as the catalog. So the
price stored is the catalog price, not a confirmed Medellín price.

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
USER_AGENT = "food-opt price refresh (local script)"
PAUSE_SECONDS = 1.5


class StoreBlocked(RuntimeError):
    """The store answered with something that isn't catalog JSON: stop, don't work around it."""


def fetch_offer(session: requests.Session, product: Product) -> dict:
    response = session.get(CATALOG_URL, params={"fq": f"skuId:{product.sku_id}"}, timeout=20)
    if response.status_code != 200 or "json" not in response.headers.get("content-type", ""):
        raise StoreBlocked(f"HTTP {response.status_code}, content-type {response.headers.get('content-type')!r}")
    results = response.json()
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
    # Regular price, not the promotion: ListPrice when it's set and higher than Price.
    price = max(offer["Price"], offer.get("ListPrice") or 0)
    if price <= 0:
        raise LookupError("no price")
    return {
        "price": price,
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
            print(f"  {offer['price']:>9,.0f} COP  {product.grams:>6g} g  {offer['name']}{note}")

    print(f"Updated {updated}/{len(PRODUCTS)} ingredients.")
    for name, reason in problems:
        print(f"  NOT UPDATED {name!r}: {reason}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
