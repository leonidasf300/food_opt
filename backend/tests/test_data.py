"""Tests for data.py's recipe query against the real local Supabase database.

Skipped when the local stack isn't running. Always targets the local default URL, never
SUPABASE_DB_URL: these tests modify rows (inside a transaction that is rolled back), and
that env var may be pointing at cloud.
"""

import psycopg
import pytest

from food_opt.data import DEFAULT_LOCAL_DB_URL, RECIPES_QUERY


@pytest.fixture
def cur():
    try:
        conn = psycopg.connect(DEFAULT_LOCAL_DB_URL, connect_timeout=2, prepare_threshold=None)
    except psycopg.OperationalError:
        pytest.skip("local Supabase database is not running")
    try:
        with conn.cursor() as cursor:
            yield cursor
    finally:
        conn.rollback()
        conn.close()


def _recipe_names(cur, user_id=None) -> set[str]:
    cur.execute(RECIPES_QUERY, (user_id,))
    return {row[1] for row in cur.fetchall()}


def _seed_recipe_with_ingredient(cur) -> tuple[str, str]:
    cur.execute(
        """
        select r.name, ri.ingredient_id
        from public.recipes r
        join public.recipe_ingredients ri on ri.recipe_id = r.id
        where r.created_by is null
        order by r.name, ri.ingredient_id
        limit 1
        """
    )
    row = cur.fetchone()
    if row is None:
        pytest.skip("local database has no seed recipes")
    return row[0], row[1]


def test_every_returned_recipe_has_a_cost(cur):
    cur.execute(RECIPES_QUERY, (None,))
    rows = cur.fetchall()
    assert rows
    assert all(row[2] is not None for row in rows)


@pytest.mark.parametrize("column", ["purchase_unit_price", "purchase_unit_size"])
def test_recipe_with_an_unpriced_ingredient_is_left_out(cur, column):
    recipe_name, ingredient_id = _seed_recipe_with_ingredient(cur)
    assert recipe_name in _recipe_names(cur)

    cur.execute(f"update public.ingredients set {column} = null where id = %s", (ingredient_id,))

    remaining = _recipe_names(cur)
    assert recipe_name not in remaining
    # Recipes that don't use that ingredient are unaffected.
    cur.execute(
        """
        select r.name from public.recipes r
        where r.created_by is null
          and not exists (
            select 1 from public.recipe_ingredients ri
            where ri.recipe_id = r.id and ri.ingredient_id = %s
          )
        """,
        (ingredient_id,),
    )
    assert {row[0] for row in cur.fetchall()} <= remaining
