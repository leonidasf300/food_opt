"""Import seed ingredients from USDA FoodData Central's public SR Legacy CSV download.

Same rows as import_usda.py (the API path): an `ingredients` row with source = 'usda'
and external_id = fdcId, plus the four nutrients (calories, protein_g, fat_g, carbs_g)
per 100 g in `ingredient_nutrients`. It reuses that script's upsert functions, so both
paths write identically and stay idempotent (matched by source + external_id).

Why a second path: the FDC API needs a key and wasn't reachable from this network on
2026-12-05; the SR Legacy CSV is a public download with no key:
    https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip
Download and unzip it somewhere outside the repo (it isn't versioned), then point this
script at the folder that holds food.csv / food_nutrient.csv:
    python import_usda_csv.py path/to/FoodData_Central_sr_legacy_food_csv_2018-04

Only SEED_INGREDIENTS entries whose fdcId is in that dataset are imported. Several of
the original 15 are Foundation foods (not in SR Legacy); they are reported and left as
they are, never touched.

Usage: same env as the other scripts (.env with SUPABASE_DB_URL, or the local default --
see the CLAUDE.md warning about leaving SUPABASE_DB_URL uncommented).
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from import_usda import DEFAULT_LOCAL_DB_URL, NUTRIENT_MAP, upsert_ingredient, upsert_nutrients
from seed_ingredients import SEED_INGREDIENTS

load_dotenv()


def read_foods(root: Path, fdc_ids: set[str]) -> dict[str, str]:
    """fdc_id -> USDA description, for the wanted ids only."""
    with open(root / "food.csv", encoding="utf-8", newline="") as f:
        return {row["fdc_id"]: row["description"] for row in csv.DictReader(f) if row["fdc_id"] in fdc_ids}


def read_nutrients(root: Path, fdc_ids: set[str]) -> dict[str, dict[str, float]]:
    """fdc_id -> {nutrient_key: amount per 100 g}, picking NUTRIENT_MAP's ids in priority order."""
    wanted = {nid for ids in NUTRIENT_MAP.values() for nid in ids}
    raw: dict[str, dict[int, float]] = {}
    with open(root / "food_nutrient.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["fdc_id"] in fdc_ids and int(row["nutrient_id"]) in wanted and row["amount"] != "":
                raw.setdefault(row["fdc_id"], {})[int(row["nutrient_id"])] = float(row["amount"])
    result: dict[str, dict[str, float]] = {}
    for fdc_id, by_id in raw.items():
        result[fdc_id] = {}
        for key, candidate_ids in NUTRIENT_MAP.items():
            for nutrient_id in candidate_ids:
                if nutrient_id in by_id:
                    result[fdc_id][key] = by_id[nutrient_id]
                    break
    return result


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1])
    if not (root / "food.csv").exists():
        print(f"No food.csv in {root}")
        return 2

    wanted = {str(fdc_id) for _, fdc_id in SEED_INGREDIENTS}
    foods = read_foods(root, wanted)
    nutrients = read_nutrients(root, wanted)

    db_url = os.environ.get("SUPABASE_DB_URL", DEFAULT_LOCAL_DB_URL)
    print(f"Target: {'LOCAL' if db_url == DEFAULT_LOCAL_DB_URL else 'SUPABASE_DB_URL from env (NOT local)'}")
    imported, not_in_dataset, skipped = [], [], []
    # prepare_threshold=None: required against Supabase's transaction-mode pooler.
    with psycopg.connect(db_url, autocommit=True, prepare_threshold=None) as conn:
        for name, fdc_id in SEED_INGREDIENTS:
            key = str(fdc_id)
            if key not in foods:
                not_in_dataset.append(name)
                continue
            found = nutrients.get(key, {})
            missing = set(NUTRIENT_MAP) - set(found)
            if missing:
                skipped.append((name, f"missing nutrients {sorted(missing)} on fdcId={fdc_id}"))
                continue
            ingredient_id = upsert_ingredient(conn, name, fdc_id)
            upsert_nutrients(conn, ingredient_id, found)
            imported.append(name)
            print(f"  {name!r} <- fdcId={fdc_id} ({foods[key]!r}): {found}")

    print(f"Imported {len(imported)}; not in this dataset (left as they are): {len(not_in_dataset)}.")
    for name in not_in_dataset:
        print(f"  not in SR Legacy: {name!r}")
    for name, reason in skipped:
        print(f"  SKIPPED {name!r}: {reason}")
    return 1 if skipped else 0


if __name__ == "__main__":
    raise SystemExit(main())
