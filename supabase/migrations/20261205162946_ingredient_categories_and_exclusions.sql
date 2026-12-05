-- Ingredient categories + per-user ingredient exclusions (especificaciones/06-exclusion-ingredientes.md, Entrega 1).
--
-- ingredients.category groups the catalog on the /dashboard/ingredients screen. Null means
-- "no category" (shown under "Otros"). Display names live in the frontend's messages.ts,
-- not here. Schema only: the values are filled by supabase/scripts/set_categories.py,
-- because the ingredient rows only exist after the import scripts have run.
--
-- user_excluded_ingredients holds one row per ingredient a user has turned off. No row =
-- the ingredient is on, so a user with no rows excludes nothing. Exclusion is hard: the
-- backend (food_opt/data.py) leaves out every recipe that contains an excluded ingredient.
-- The backend connects as the DB owner, so RLS doesn't apply there -- its user_id filter
-- is what separates users. RLS here protects the Data API path the frontend uses.

alter table public.ingredients
  add column category text
    constraint ingredients_category_valid check (
      category in (
        'animal_protein',
        'plant_protein',
        'dairy',
        'grains',
        'vegetables',
        'tubers',
        'fruits',
        'fats'
      )
    );

create table public.user_excluded_ingredients (
  user_id uuid not null references public.profiles (id) on delete cascade,
  ingredient_id uuid not null references public.ingredients (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (user_id, ingredient_id)
);

-- The primary key covers lookups by user; this one covers the ingredient-side FK
-- (cascading deletes from ingredients) and the backend's join on ingredient_id.
create index user_excluded_ingredients_ingredient_id_idx
  on public.user_excluded_ingredients (ingredient_id);

alter table public.user_excluded_ingredients enable row level security;

create policy "user_excluded_ingredients_select_own" on public.user_excluded_ingredients
  for select using (auth.uid() = user_id);
create policy "user_excluded_ingredients_insert_own" on public.user_excluded_ingredients
  for insert with check (auth.uid() = user_id);
create policy "user_excluded_ingredients_delete_own" on public.user_excluded_ingredients
  for delete using (auth.uid() = user_id);

-- RLS alone doesn't expose a table to the Data API (see 20260921161544_grant_table_privileges.sql).
-- No update: a row is either there (off) or not (on).
grant select, insert, delete on public.user_excluded_ingredients to authenticated;
