// Ingredient exclusions (especificaciones/06-exclusion-ingredientes.md): pure logic, no
// Supabase calls -- those live in fetchExclusions.ts. Exclusion is hard: a recipe that
// contains any turned-off ingredient never enters a plan (backend/food_opt/data.py).

/** Category keys, in display order. Must match the ingredients_category_valid check. */
export const CATEGORY_KEYS = [
  "animal_protein",
  "plant_protein",
  "dairy",
  "grains",
  "vegetables",
  "tubers",
  "fruits",
  "fats",
] as const;

export type CategoryKey = (typeof CATEGORY_KEYS)[number];
/** "other" groups ingredients with no category (null in the DB). */
export type CategoryGroupKey = CategoryKey | "other";

export type CatalogIngredient = { id: string; name: string; category: string | null };

export type CatalogRecipe = {
  id: string;
  name: string;
  created_by: string | null;
  ingredientIds: string[];
};

export type IngredientGroup<T extends CatalogIngredient> = { key: CategoryGroupKey; ingredients: T[] };

function isCategoryKey(value: string | null): value is CategoryKey {
  return value !== null && (CATEGORY_KEYS as readonly string[]).includes(value);
}

/**
 * Ingredients grouped by category, groups in CATEGORY_KEYS order with "other" last.
 * Empty groups are left out. Ingredient order within a group is kept as given, so the
 * caller decides it (e.g. by display name in the current language).
 */
export function groupByCategory<T extends CatalogIngredient>(ingredients: T[]): IngredientGroup<T>[] {
  const order: CategoryGroupKey[] = [...CATEGORY_KEYS, "other"];
  const byKey = new Map<CategoryGroupKey, T[]>(order.map((key) => [key, []]));
  for (const ingredient of ingredients) {
    byKey.get(isCategoryKey(ingredient.category) ? ingredient.category : "other")!.push(ingredient);
  }
  return order.filter((key) => byKey.get(key)!.length > 0).map((key) => ({ key, ingredients: byKey.get(key)! }));
}

/** A category's switch is on only when every ingredient in it is on. */
export function isCategoryOn(ingredientIds: string[], excluded: ReadonlySet<string>): boolean {
  return ingredientIds.every((id) => !excluded.has(id));
}

/**
 * What pressing a category switch does: turns the whole category off when it's on,
 * otherwise turns all of it on. Returns only the ids whose state actually changes.
 */
export function categoryToggle(
  ingredientIds: string[],
  excluded: ReadonlySet<string>,
): { turnOff: string[]; turnOn: string[] } {
  if (isCategoryOn(ingredientIds, excluded)) return { turnOff: [...ingredientIds], turnOn: [] };
  return { turnOff: [], turnOn: ingredientIds.filter((id) => excluded.has(id)) };
}

export function withToggled(excluded: ReadonlySet<string>, turnOff: string[], turnOn: string[]): Set<string> {
  const next = new Set(excluded);
  for (const id of turnOff) next.add(id);
  for (const id of turnOn) next.delete(id);
  return next;
}

export function usesExcludedIngredient(recipe: Pick<CatalogRecipe, "ingredientIds">, excluded: ReadonlySet<string>) {
  return recipe.ingredientIds.some((id) => excluded.has(id));
}

/**
 * The recipes the optimizer may draw from for `userId`, before exclusions: the sample
 * recipes (no owner) plus the user's own, one per name -- the user's own wins, and among
 * several of the user's own with one name, the lowest id (the backend's
 * `distinct on (name) ... order by name, (created_by is null), recipe_id`).
 */
export function candidateRecipes<T extends CatalogRecipe>(recipes: T[], userId: string): T[] {
  const byName = new Map<string, T>();
  for (const recipe of recipes) {
    if (recipe.created_by !== null && recipe.created_by !== userId) continue;
    const current = byName.get(recipe.name);
    if (!current || wins(recipe, current, userId)) byName.set(recipe.name, recipe);
  }
  return [...byName.values()];
}

/** Whether `a` beats `b` for the same name: own over sample, then the lower id. */
function wins(a: CatalogRecipe, b: CatalogRecipe, userId: string): boolean {
  const aOwn = a.created_by === userId;
  const bOwn = b.created_by === userId;
  if (aOwn !== bOwn) return aOwn;
  return a.id < b.id;
}

/** "Recetas disponibles para tus planes: available de total". */
export function availableRecipeCount(
  recipes: CatalogRecipe[],
  userId: string,
  excluded: ReadonlySet<string>,
): { available: number; total: number } {
  const candidates = candidateRecipes(recipes, userId);
  return {
    available: candidates.filter((recipe) => !usesExcludedIngredient(recipe, excluded)).length,
    total: candidates.length,
  };
}

/**
 * Turned-off ingredient ids used by a plan's recipes. A plan stores recipe names, so each
 * name resolves the same way the backend chose it (user's own first, see candidateRecipes).
 * Names that no longer resolve (recipe deleted since) are skipped.
 */
export function excludedIngredientsInPlan(
  planRecipeNames: Iterable<string>,
  recipes: CatalogRecipe[],
  userId: string,
  excluded: ReadonlySet<string>,
): string[] {
  if (excluded.size === 0) return [];
  const byName = new Map(candidateRecipes(recipes, userId).map((recipe) => [recipe.name, recipe]));
  const found = new Set<string>();
  for (const name of planRecipeNames) {
    for (const id of byName.get(name)?.ingredientIds ?? []) {
      if (excluded.has(id)) found.add(id);
    }
  }
  return [...found];
}
