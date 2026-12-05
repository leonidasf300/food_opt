"""Tests for data.py's recipe query against the real local Supabase database.

Skipped when the local stack isn't running. Always targets the local default URL, never
SUPABASE_DB_URL: these tests modify rows (inside a transaction that is rolled back), and
that env var may be pointing at cloud.
"""

import psycopg
import pytest

import uuid

from food_opt.data import DEFAULT_LOCAL_DB_URL, EXCLUDED_COUNT_QUERY, RECIPES_QUERY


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
    cur.execute(RECIPES_QUERY, {"user_id": user_id})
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
    cur.execute(RECIPES_QUERY, {"user_id": None})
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


# --- Ingredient exclusions (especificaciones/06-exclusion-ingredientes.md) ---


def _new_user(cur) -> str:
    """A throwaway auth user; the signup trigger creates its profiles row. Rolled back
    with the rest of the test's transaction."""
    user_id = str(uuid.uuid4())
    cur.execute("insert into auth.users (id) values (%s)", (user_id,))
    return user_id


def _exclude(cur, user_id: str, ingredient_id) -> None:
    cur.execute(
        "insert into public.user_excluded_ingredients (user_id, ingredient_id) values (%s, %s)",
        (user_id, ingredient_id),
    )


def _seed_recipes_without(cur, ingredient_id) -> set[str]:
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
    return {row[0] for row in cur.fetchall()}


def _seed_recipes_with(cur, ingredient_id) -> set[str]:
    cur.execute(
        """
        select r.name from public.recipes r
        join public.recipe_ingredients ri on ri.recipe_id = r.id
        where r.created_by is null and ri.ingredient_id = %s
        """,
        (ingredient_id,),
    )
    return {row[0] for row in cur.fetchall()}


def test_excluded_ingredient_removes_its_recipes_and_only_those(cur):
    _, ingredient_id = _seed_recipe_with_ingredient(cur)
    user = _new_user(cur)
    before = _recipe_names(cur, user)
    using_it = _seed_recipes_with(cur, ingredient_id)
    assert using_it and using_it <= before

    _exclude(cur, user, ingredient_id)

    after = _recipe_names(cur, user)
    assert not (after & using_it)
    assert after == before - using_it
    assert _seed_recipes_without(cur, ingredient_id) & before <= after


def test_another_users_exclusions_do_not_apply(cur):
    _, ingredient_id = _seed_recipe_with_ingredient(cur)
    user, other = _new_user(cur), _new_user(cur)
    before = _recipe_names(cur, user)

    _exclude(cur, other, ingredient_id)

    assert _recipe_names(cur, user) == before
    assert _recipe_names(cur, other) != before


def test_without_a_user_id_nothing_is_excluded(cur):
    _, ingredient_id = _seed_recipe_with_ingredient(cur)
    before = _recipe_names(cur)
    _exclude(cur, _new_user(cur), ingredient_id)

    assert _recipe_names(cur) == before


def test_own_recipe_with_an_excluded_ingredient_does_not_fall_back_to_the_seed_recipe(cur):
    # The user owns a recipe named like a seed one, using an ingredient the seed recipe
    # doesn't. Excluding that ingredient must drop the name entirely, not swap in the
    # seed recipe (the tracking page would show the user's recipe's ingredients).
    seed_name, _ = _seed_recipe_with_ingredient(cur)
    cur.execute(
        """
        select i.id from public.ingredients i
        where i.purchase_unit_price is not null and i.purchase_unit_size is not null
          and i.id not in (
            select ri.ingredient_id from public.recipe_ingredients ri
            join public.recipes r on r.id = ri.recipe_id
            where r.name = %s and r.created_by is null
          )
        limit 1
        """,
        (seed_name,),
    )
    other_ingredient = cur.fetchone()[0]
    user = _new_user(cur)
    cur.execute(
        "insert into public.recipes (name, prep_time_minutes, created_by) values (%s, 10, %s) returning id",
        (seed_name, user),
    )
    own_recipe = cur.fetchone()[0]
    cur.execute(
        "insert into public.recipe_ingredients (recipe_id, ingredient_id, quantity, unit) values (%s, %s, 100, 'g')",
        (own_recipe, other_ingredient),
    )
    assert seed_name in _recipe_names(cur, user)

    _exclude(cur, user, other_ingredient)

    assert seed_name not in _recipe_names(cur, user)
    assert seed_name in _recipe_names(cur)  # the seed recipe itself is still fine


def test_excluded_count_is_per_user(cur):
    _, ingredient_id = _seed_recipe_with_ingredient(cur)
    user, other = _new_user(cur), _new_user(cur)
    _exclude(cur, user, ingredient_id)

    cur.execute(EXCLUDED_COUNT_QUERY, {"user_id": user})
    assert cur.fetchone()[0] == 1
    cur.execute(EXCLUDED_COUNT_QUERY, {"user_id": other})
    assert cur.fetchone()[0] == 0
