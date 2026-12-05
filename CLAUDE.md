# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

The full stack is live end-to-end: `backend/` (Pyomo optimization + a local-only FastAPI wrapper, not deployed anywhere), `supabase/` (cloud project `food-opt`, ref `fufzybvwbdgejnozrgoa`, schema + USDA snapshot + 23 sample recipes pushed to both local and cloud), and `frontend/` deployed to Vercel at **https://food-opt.vercel.app**. The full user flow — email/password login → save preference sliders → save nutrient targets → manage recipes → generate a meal plan (with shopping list) via the local backend API — has been verified by actually clicking through it in a real browser, both against production (the first three steps) and fully end-to-end against local (all five, since the plan-generation step needs the backend API running locally). See `especificaciones/03-tasks.md` for the bugs that surfaced doing that and how they were fixed. Bugs found this way get a GitHub issue and are closed via `Fixes #N` in the fixing commit — see [issue #1](https://github.com/leonidasf300/food_opt/issues/1) and [issue #2](https://github.com/leonidasf300/food_opt/issues/2).

Specs live under `especificaciones/` following the **SDD (Spec-Driven Development)** methodology — see [`especificaciones/README.md`](especificaciones/README.md) for the full phase breakdown and [`especificaciones/03-tasks.md`](especificaciones/03-tasks.md) for what's done vs. pending:
- `especificaciones/00-constitution.md` — Constitution: non-negotiable project principles and resolved technical decisions (backend stack, data source, process)
- `especificaciones/01-specify.md` — Specify: system overview and functional modules
- `especificaciones/02-plan.md` — Plan: optimization model technical design
- `especificaciones/03-tasks.md` — Tasks: task breakdown with progress checkboxes
- `especificaciones/04-validate.md` — Validate: verification/testing plan
- `especificaciones/05-correcciones-revision.md` — Validate: the five fixes from the 2026-11-16 full code review, with how each was verified (and what still needs a browser check)

When adding new specs or docs, place them in `especificaciones/` and note which SDD phase they belong to.

## Commands

### Backend (`backend/`)

```
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows; use .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

python -m pytest -q             # run all tests
python -m pytest -q tests/test_model.py::test_solve_satisfies_nutrient_bounds_each_day  # single test

uvicorn food_opt.api:app --reload --port 8000   # local API, see backend/README.md
```

### Data layer (`supabase/`)

Requires Docker Desktop running.

```
npx supabase start              # boot the local stack (Postgres + Auth + REST + Studio, etc.)
npx supabase stop
npx supabase status             # local URLs/keys once running
npx supabase migration new <name>
npx supabase db reset           # reapply all migrations + seed from scratch, local only
```

Local ports are shifted to 58320-58329 (not the CLI's 54320-54329 default) — Windows dynamically reserves 54318-54417 for Hyper-V/WSL, which breaks binding in that range with a permissions error, not a port-in-use error. See `supabase/README.md` if this needs revisiting on another machine.

**A left-uncommented `SUPABASE_DB_URL` in `supabase/scripts/.env` silently redirects every script run at cloud instead of local — including ones you're sure are hitting local.** All scripts here (`import_usda.py`, `import_recipes.py`, `set_prices_co.py`, ...) resolve their target with `load_dotenv()` + `os.environ.get("SUPABASE_DB_URL", DEFAULT_LOCAL_DB_URL)`, so whatever's in `.env` wins over the local default whenever it's set, with zero warning that you're not touching what you think you're touching. This bit us for real on 2026-09-23: `SUPABASE_DB_URL` had been left uncommented (pointed at cloud) since the DB-password-reset task the day before; `set_prices_co.py` kept printing "Updated 15/15" and the backend kept serving stale USD placeholder prices from local, which looked exactly like a supabase-stop/start data-loss bug (initially misdiagnosed as one here) but was actually every "local" run quietly landing on cloud the whole time. Convention going forward: keep that line commented out by default (local), uncomment it only for the one command that's intentionally targeting cloud, comment it back out immediately after -- don't leave it set as a standing default.

Cloud project is linked (`supabase/.temp/project-ref`). Commands that touch it need `SUPABASE_ACCESS_TOKEN` (personal token, not stored in the repo) and the DB password:

```
SUPABASE_ACCESS_TOKEN=... npx supabase db push --password '...'
SUPABASE_ACCESS_TOKEN=... npx supabase migration list --password '...'
```

Data import scripts (`supabase/scripts/`) are separate from migrations — they move rows, not schema — and have their own venv:

```
cd supabase/scripts
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt

USDA_API_KEY=... python import_usda.py   # needs a personal key: https://api.data.gov/signup/?key (DEMO_KEY's rate limit is unusably low)
python set_prices_co.py                  # run after import_usda.py -- needs the ingredient rows to already exist
python import_recipes.py                 # run after both of the above -- needs ingredients + prices
python set_translations.py               # fills ES/EN display names (ingredients.name_es, recipes.name_en)
python set_categories.py                 # after import_usda.py -- fills ingredients.category (seed_categories.py)
```

### Frontend (`frontend/`)

```
cd frontend
npm install
cp .env.local.example .env.local   # fill in NEXT_PUBLIC_SUPABASE_* from `npx supabase status` (repo root); NEXT_PUBLIC_BACKEND_API_URL defaults to http://localhost:8000; optional NEXT_PUBLIC_COP_PER_USD (default 4000)

npm run dev                        # http://localhost:3000
npm run build                      # typecheck + production build
npm run lint
npm run test                       # vitest
```

`frontend/` has its own `CLAUDE.md`/`AGENTS.md`, auto-generated by `next dev` (regenerated on every dev run — this is expected, not stray output). It points agents at `node_modules/next/dist/docs/` since this Next.js version may differ from training data; read it before assuming Next.js API knowledge is current.

**Deployed at https://food-opt.vercel.app** (Vercel project `food-opt`, root directory `frontend/`). When re-importing or reconfiguring this project in Vercel, watch out: Vercel's monorepo auto-detection ("Services" preset) will try to deploy `backend/` (Python) as a second service alongside `frontend/`, since it sees a `requirements.txt`. It isn't one — `backend/` is a standalone optimization library with no HTTP entrypoint. If the Framework Preset ever ends up as "Other" instead of "Next.js" (check Project Settings → Build and Deployment), every route 404s even though the build succeeds; fix by explicitly setting Framework Preset to Next.js and redeploying.

**Testing login locally: use `http://localhost:3000`, never `http://127.0.0.1:3000`.** Next.js 16 dev mode blocks cross-origin requests to its own dev resources (HMR websocket, dev font endpoint) from any origin other than the one `next dev` reports. If an auth redirect (password-reset email link) lands on `127.0.0.1`, client-side hydration silently breaks on that page — no console error, the page just never finishes its auth check and stays blank forever. `supabase/config.toml`'s local `site_url` is set to `localhost` for this reason; don't "fix" it back to `127.0.0.1` to match whatever URL a browser happens to show.

## Architecture

Planned as an AI-assisted nutrition and grocery management platform with three pieces (per `especificaciones/01-specify.md`):

- **Frontend** (`frontend/`, Next.js App Router + TypeScript + Tailwind, deployed to Vercel). Everything signed-in lives under `/dashboard` (see module 5 in `especificaciones/01-specify.md`):
  - `src/app/login/page.tsx` — email + password auth (`supabase.auth.signUp` / `signInWithPassword`); switched from the original magic-link flow because it's simpler for users. `enable_confirmations`/"Confirm email" is off on both local (`supabase/config.toml`) and cloud so signup logs the user in immediately. Password is stored by Supabase Auth itself (`auth.users`, hashed). `src/app/forgot-password/page.tsx` / `src/app/reset-password/page.tsx` handle the reset flow via `resetPasswordForEmail`/`updateUser`, reusing the Resend SMTP (see the local-login note above for why the redirect target page must itself import the Supabase client). The Supabase client lives in `src/lib/supabase/client.ts`.
  - `src/app/dashboard/layout.tsx` — single auth check for every dashboard page (no session → `/login`), shares the user via `UserContext.tsx` (`useDashboardUser()` — pages don't call `getUser()` themselves), and renders the sidebar grouped by phase (`sections.ts`): **Seguimiento** (Hoy, Lista de compras), **Planeación** (Perfil corporal → Objetivos → Preferencias → Generar plan), **Biblioteca** (Recetas, Ingredientes). `/dashboard/setup` is the only dashboard page without the sidebar, on purpose.
  - `src/app/dashboard/page.tsx` — post-login router: `/dashboard/setup?step=N` if setup is incomplete, else `/dashboard/today`. "Incomplete" is derived from saved data (`src/lib/setupStatus.ts`, pure + tested; DB query in `src/lib/fetchSetupStatus.ts`), not an onboarding flag.
  - `src/app/dashboard/_views/` — the planning screens as components (`BodyProfileView`, `TargetsView`, `PreferencesView`, `PlanView`) taking an optional `onSaved` callback, so the same code renders both as a dashboard tab (thin `page.tsx` wrappers) and inside the setup wizard (`dashboard/setup/page.tsx`, which auto-advances on save).
    - Preferences sliders: moving one redistributes the other two proportionally (`src/lib/preferences.ts::redistributeWeights`, unit-tested) so they always sum to exactly 100, matching the DB's `weights_sum_to_100` constraint by construction. Preferences are optional — plan generation falls back to `DEFAULT_WEIGHTS`.
    - Targets: daily min/max per nutrient, upserted into `user_nutrient_targets`, with an explicit **Automatic/Manual** mode. Automatic = fields locked, values recomputed from the latest body profile; Manual = editable, saved with `is_custom = true` so new measurements never overwrite them. Switching to Manual only unlocks the fields — it becomes manual in the DB on save.
    - Plan: reads saved targets/preferences, builds and validates the request (`src/lib/planRequest.ts`, tested — e.g. an empty "days" field is rejected client-side; backend error details always go through `backendErrorText()`), `POST`s to the backend API (`NEXT_PUBLIC_BACKEND_API_URL`, local-only) with the user's id, then persists the result via the `save_meal_plan` RPC (`src/lib/mealPlan.ts`) — archives the previous active plan atomically. Plans are no longer kept in `localStorage`.
  - `src/app/dashboard/today/page.tsx` — Seguimiento timeline over the active plan: step 0 = shopping, then one step per plan day (`src/lib/timeline.ts`, tested). Progress is by sequence, not calendar: "today" is the first step without `completed_at`; "Hecho" only on the current step, "Deshacer" only on the last completed one. Shopping shows "Total a pagar" (sum of whole purchase units), which is intentionally different from the plan's pro-rated `total_cost`.
  - `src/app/dashboard/recipes/page.tsx` — lists every recipe (seed/global ones, `created_by is null`, read-only) and lets a user create/edit/delete their own. Create/edit goes through the `save_recipe` RPC (migration `20261116220000_save_recipe_rpc.sql`): recipe row + full replacement of its `recipe_ingredients` in **one transaction** — don't go back to separate update/delete/insert Data API calls, a failed insert used to leave a recipe with no ingredients. The form also rejects the same ingredient listed twice. Recipes that use an ingredient the user turned off get a "not used in your plans" label.
  - `src/app/dashboard/ingredients/page.tsx` — **ingredient exclusions** (`especificaciones/06-exclusion-ingredientes.md`): ingredients grouped by `ingredients.category` (order in `CATEGORY_KEYS`; null → "Otros"; display names in `messages.ts`, not the DB), one `role="switch"` per ingredient plus one per category (on while any of its ingredients is on, off only when all are off — so turning off one ingredient never flips its category; pressing it when on turns the whole category off, when off turns all of it on; a partly-on category shows "N de M encendidos"). Click handlers read the latest exclusions from a ref, not render state, so two quick presses don't compute from stale state. Saved immediately as rows in `user_excluded_ingredients` (row = off, no row = on), reverted on failure. Counter "Recetas disponibles: X de Y" uses the backend's rule (sample + own recipes, one per name, own wins). Pure logic in `src/lib/ingredientExclusions.ts` (tested), queries in `src/lib/fetchExclusions.ts`. Exclusion is hard and the active plan is never changed on its own: `_views/ExcludedInPlanNotice.tsx` (one component, shown on Ingredientes, Generar plan and Hoy) warns when the active plan uses a turned-off ingredient. On a 422 from `POST /plans`, `PlanView` adds a hint with the number of turned-off ingredients and a link to this page.
  - Old standalone URLs (`/preferences`, `/plan`, `/targets`, ...) redirect to their `/dashboard/...` equivalents (`next.config.ts`).
  - **Language (ES/EN) and display currency (COP/USD)**: user-selectable (`src/components/SettingsSwitcher.tsx`, in the dashboard sidebar and auth screens), remembered per browser in `localStorage` via `src/lib/i18n/SettingsContext.tsx`; defaults are Spanish + COP. All UI strings live in `src/lib/i18n/messages.ts` — the English dictionary is typed against the Spanish one, so a missing key breaks the build; add every new string in both. Prices are stored in COP; USD is display-only at a fixed rate (`src/lib/money.ts`, `NEXT_PUBLIC_COP_PER_USD`, default 4000 — not a live feed). Catalog names come from `ingredients.name_es`, `ingredients.purchase_unit_label_en` and `recipes.name_en` (display-only; the canonical `name` must not change because saved plans store recipe names and scripts look ingredients up by name) via `src/lib/catalogNames.ts` + `src/lib/i18n/useCatalogNames.ts`. User-created recipes have no translation and show as typed.
- **Data layer** (`supabase/`, Postgres via Supabase): schema for profiles/preferences/nutrient targets/ingredients/recipes/meal plans, RLS enabled on every table (see `supabase/README.md` for the table-by-table breakdown and access rules). Cloud project `food-opt` (ref `fufzybvwbdgejnozrgoa`) exists. **Four migrations are applied locally only, not `db push`ed to cloud yet**: `20260926022705_create_meal_plans.sql` (deployed Seguimiento/plan saving won't work), `20261110230000_add_name_translations.sql` (plus `set_translations.py` still has to be run against cloud), `20261116220000_save_recipe_rpc.sql` (deployed recipe create/edit won't work) and `20261205162946_ingredient_categories_and_exclusions.sql` (`ingredients.category` + `user_excluded_ingredients`; plus `set_categories.py` against cloud). Don't merge `feat/ingredient-exclusions` to `main` before that migration exists in cloud: `main` deploys the frontend. Table access requires *both* RLS policies *and* the explicit `GRANT`s in `migrations/20260921161544_grant_table_privileges.sql` — RLS alone doesn't expose a table to the Data API. `migrations/20260921194319_create_profile_on_signup.sql` adds a trigger that creates a `profiles` row on every new `auth.users` signup (SECURITY DEFINER, since the new user has no session yet) — without it, any first-time save by a new user failed with a foreign key violation, since `preferences`/`user_nutrient_targets`/`recipes` all reference `profiles`. `migrations/20260921201908_create_recipe_totals_view.sql` adds a `recipe_totals` view (cost + nutrients per recipe, `security_invoker = true`) used by both the backend and the import scripts — its cost aggregation had a real fan-out bug (joining `ingredients` and `ingredient_nutrients` in one query multiplies the cost sum by however many nutrient rows exist per ingredient) that was only caught by diffing its output against an independently-computed script result. Auth email is sent via a custom SMTP (Resend) configured on the cloud project, because Supabase's built-in email service caps out at ~2-4/hour — nowhere near enough for real use; Resend's sender is still in test mode (`onboarding@resend.dev`, can only send to the Resend account's own verified email) until a custom domain gets verified — confirmed 2026-09-22 via the Resend dashboard (Domains: "No domains yet"; Billing: free plan, 3,000 transactional emails/mo, $0/mo, plenty of headroom once a domain is verified). This isn't a Resend-specific limitation — every transactional email provider (SendGrid, Postmark, SES, etc.) requires a verified sending domain before it'll deliver to arbitrary recipients, so switching providers wouldn't skip this step. Deliberately left unverified for now (no domain on hand yet) — real multi-user signup/reset email delivery stays blocked on this until one gets added and its DNS records set. Verified end-to-end through the real Data API on both local and cloud (not just as the Postgres superuser): `anon` gets 401, `authenticated` can read `ingredients` but not write it (403), and can read/write its own `profiles`/`preferences`. `ingredients.purchase_unit_label/size/price` are nullable by design and now filled with **real Colombian retail prices** (`supabase/scripts/set_prices_co.py`), hand-curated from exito.com on 2026-09-22 (source: `especificaciones/00-constitution.md`) — not a live feed, no refresh schedule yet, so this will drift stale over time. An automated pricing source is still open — DANE SIPSA and DANE IPC were both investigated and ruled out (SIPSA only prices wholesale fresh produce, zero overlap with these 15 ingredients; IPC only publishes index variation, not absolute prices). See `especificaciones/00-constitution.md` for both findings. Applied against **both local and cloud**. `supabase/scripts/import_usda.py` (15 ingredients) and `import_recipes.py` (expanded from 8 to **23 sample recipes**, `seed_recipes.py`, still all built from the same 15 USDA ingredients — enough variety for roughly 4 weeks of plans without too much repetition) have been run for real against **both local and cloud**. Cloud requires the connection pooler, not the direct `db.<ref>.supabase.co` host (IPv6-only, fails to resolve on networks without IPv6) — and `prepare_threshold=None` on every `psycopg.connect()` call, or repeated statements against the pooler's transaction mode eventually fail with `DuplicatePreparedStatement`.
- **Optimization backend** (`backend/`, Python + Pyomo + HiGHS): solves a weighted multi-objective model — minimize cost, minimize prep time, maximize recipe variety — subject to per-day nutrient constraints. `food_opt/model.py` and `food_opt/shopping_list.py` stay pure, DB-free libraries; `food_opt/data.py` is the only module doing DB I/O (recipes from the `recipe_totals` view, recipe→ingredient breakdown from `recipe_ingredients`); `food_opt/api.py` is a local-only FastAPI wrapper (`POST /plans`) the frontend's `/dashboard/plan` page calls.
  - `data.py` connects as the DB owner, so **RLS does not apply** — `fetch_recipes(user_id)` filters explicitly to seed recipes (`created_by is null`) plus the requesting user's own (seed recipes only when no `user_id`). Duplicate names are de-duplicated (the user's own wins) and ingredients are looked up by recipe id, never by name — name matching used to double-count the shopping list.
  - Ingredient exclusions: `RECIPES_QUERY` (named parameter `%(user_id)s`) also drops every recipe containing an ingredient in `user_excluded_ingredients` for that user — after the name de-duplication, like the unpriced filter, so a user recipe with a turned-off ingredient isn't silently swapped for the seed recipe of the same name. No `user_id` → no exclusions. If exclusions empty the catalog, `create_plan()` returns 422 with a text detail (checked via `count_excluded_ingredients()`); an empty catalog with no exclusions stays a 500.
  - Errors: `solve()` checks the termination condition before loading a solution and raises `InfeasiblePlanError` (subclass of `RuntimeError`) when there's none, including timeouts. `create_plan()` catches it around both `build_model()` (the payoff-table solves can be infeasible too) and `solve()` and returns 422. A target with `minimum > maximum` is rejected at request validation (422). A bare 500 here goes out without CORS headers and the browser reports it as "couldn't reach the backend", so keep user-caused failures as 4xx.
  - `Recipe`, `NutrientTarget`, `Weights` (validates weights sum to 1.0) dataclasses; `build_model()` constructs the Pyomo `ConcreteModel`; `solve()` runs it through the `appsi_highs` solver interface.
  - Recipe selection is modeled as `x[recipe, day]` (integer servings, bounded) plus a `y[recipe]` binary variety indicator, linked to actual usage via two constraints (`usage_upper_bound`, `usage_lower_bound`) rather than a naive count — this avoids the solver getting "free" variety credit for unused recipes.
  - Cost ($), prep time (minutes) and variety (recipe count) are on different scales, so `build_model()` normalizes them via a payoff table before weighting: it silently solves each objective alone first (`_payoff_table()`) to get each one's ideal/nadir bounds, exposed on the returned model as `model.objective_bounds`. This means every `build_model()` call does 4 solves total (3 for the payoff table + the real one) — fine for interactive use, worth knowing if it ever needs to run in a hot loop.
  - `_normalized()`'s `maximize=True` branch (used for variety) had its sign inverted for a while — see [issue #2](https://github.com/leonidasf300/food_opt/issues/2): the fix is `(bounds.ideal - expr) / (bounds.ideal - bounds.nadir)`, not a naive mirror of the minimize branch, because `nadir - ideal` is negative for a maximized objective and the minimize branch's `span` can't be reused as-is. Covered by `test_higher_variety_weight_uses_more_distinct_recipes` — if you touch this function, that test (not just the boundedness/consistency ones) is the one that actually catches a regression here.
  - `food_opt/shopping_list.py::build_shopping_list()` sums each ingredient's quantity needed across every recipe/day in the solved plan, then rounds up to whole commercial purchase units (`math.ceil(quantity_needed / purchase_unit_size)`) and multiplies by `purchase_unit_price`; ingredients with no `purchase_unit_size`/`price` on file (still true for most beyond the 15 USDA-imported ones — see the Data layer note on placeholder pricing) report the raw quantity with `units_to_buy`/`cost` as `null` rather than guessing. `api.py::create_plan()` wires this in after the day-by-day loop, using total servings per recipe across the whole horizon (not per-day), and returns it as `PlanResponse.shopping_list`.
