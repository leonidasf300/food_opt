"""Fill ingredients.category from seed_categories.py.

Data, not schema: like set_translations.py, a migration would run before the import
scripts create these rows and silently update zero of them. Run it after import_usda.py.
Idempotent -- plain UPDATEs matched by name. Only touches USDA (seed) ingredients.

Usage: same env as the other scripts (.env with SUPABASE_DB_URL, or the local default --
see the CLAUDE.md warning about leaving SUPABASE_DB_URL uncommented).
    python set_categories.py
"""

from __future__ import annotations

import os

import psycopg
from dotenv import load_dotenv

from seed_categories import CATEGORIES, INGREDIENT_CATEGORIES

load_dotenv()

DEFAULT_LOCAL_DB_URL = "postgresql://postgres:postgres@127.0.0.1:58322/postgres"


def main() -> int:
    unknown = {name: key for name, key in INGREDIENT_CATEGORIES.items() if key not in CATEGORIES}
    if unknown:
        for name, key in unknown.items():
            print(f"  unknown category {key!r} for {name!r}")
        return 1

    db_url = os.environ.get("SUPABASE_DB_URL", DEFAULT_LOCAL_DB_URL)
    print(f"Target: {'LOCAL' if db_url == DEFAULT_LOCAL_DB_URL else 'SUPABASE_DB_URL from env (NOT local)'}")
    missing: list[str] = []
    updated = 0
    # prepare_threshold=None: required against Supabase's transaction-mode pooler.
    with psycopg.connect(db_url, autocommit=True, prepare_threshold=None) as conn:
        with conn.cursor() as cur:
            for name, category in INGREDIENT_CATEGORIES.items():
                cur.execute(
                    "update public.ingredients set category = %s where name = %s and source = 'usda'",
                    (category, name),
                )
                if cur.rowcount == 0:
                    missing.append(name)
                updated += cur.rowcount
            cur.execute("select name from public.ingredients where category is null order by name")
            uncategorized = [row[0] for row in cur.fetchall()]

    print(f"Updated {updated}/{len(INGREDIENT_CATEGORIES)} ingredients.")
    for name in missing:
        print(f"  not found: ingredient {name!r}")
    for name in uncategorized:
        print(f"  no category (shown under 'Otros'): {name!r}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
