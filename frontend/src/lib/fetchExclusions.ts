import { supabase } from "@/lib/supabase/client";
import type { CatalogIngredient, CatalogRecipe } from "./ingredientExclusions";

// Supabase side of ingredient exclusions; the rules themselves are in ingredientExclusions.ts.
// RLS limits user_excluded_ingredients to the signed-in user's own rows.

export async function fetchExcludedIngredientIds(userId: string): Promise<Set<string>> {
  const { data, error } = await supabase.from("user_excluded_ingredients").select("ingredient_id").eq("user_id", userId);
  if (error) throw new Error(error.message);
  return new Set((data ?? []).map((row) => row.ingredient_id as string));
}

/** Turns ingredients off (inserts rows) and on (deletes rows). Throws on the first failure. */
export async function saveExclusions(userId: string, turnOff: string[], turnOn: string[]): Promise<void> {
  if (turnOff.length > 0) {
    const { error } = await supabase
      .from("user_excluded_ingredients")
      // Already-off ingredients are left alone instead of failing on the primary key.
      .upsert(
        turnOff.map((ingredient_id) => ({ user_id: userId, ingredient_id })),
        { onConflict: "user_id,ingredient_id", ignoreDuplicates: true },
      );
    if (error) throw new Error(error.message);
  }
  if (turnOn.length > 0) {
    const { error } = await supabase
      .from("user_excluded_ingredients")
      .delete()
      .eq("user_id", userId)
      .in("ingredient_id", turnOn);
    if (error) throw new Error(error.message);
  }
}

export async function fetchCatalogIngredients(): Promise<CatalogIngredient[]> {
  const { data, error } = await supabase.from("ingredients").select("id, name, category");
  if (error) throw new Error(error.message);
  return (data ?? []) as CatalogIngredient[];
}

/** Every recipe the user can read (RLS), with its ingredient ids. */
export async function fetchCatalogRecipes(): Promise<CatalogRecipe[]> {
  const { data, error } = await supabase.from("recipes").select("id, name, created_by, recipe_ingredients (ingredient_id)");
  if (error) throw new Error(error.message);
  type Row = { id: string; name: string; created_by: string | null; recipe_ingredients: { ingredient_id: string }[] };
  return ((data ?? []) as unknown as Row[]).map((row) => ({
    id: row.id,
    name: row.name,
    created_by: row.created_by,
    ingredientIds: row.recipe_ingredients.map((ri) => ri.ingredient_id),
  }));
}
