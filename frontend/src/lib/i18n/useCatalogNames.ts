"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase/client";
import {
  EMPTY_TRANSLATIONS,
  ingredientName,
  planRecipeName,
  purchaseLabel,
  recipeName,
  type CatalogTranslations,
} from "@/lib/catalogNames";
import { useSettings } from "./SettingsContext";

// Both catalog tables are tiny (tens of rows), so load every translation once per page
// load and share it across components.
let cached: Promise<CatalogTranslations> | null = null;

async function loadTranslations(): Promise<CatalogTranslations> {
  const [recipes, ingredients] = await Promise.all([
    // Only seed recipes carry translations; user recipes show whatever name they typed.
    supabase.from("recipes").select("name, name_en").is("created_by", null),
    supabase.from("ingredients").select("name, name_es, purchase_unit_label_en"),
  ]);
  if (recipes.error) throw new Error(recipes.error.message);
  if (ingredients.error) throw new Error(ingredients.error.message);
  return {
    recipeNameEn: Object.fromEntries((recipes.data ?? []).map((r) => [r.name, r.name_en])),
    ingredientNameEs: Object.fromEntries((ingredients.data ?? []).map((i) => [i.name, i.name_es])),
    purchaseLabelEn: Object.fromEntries((ingredients.data ?? []).map((i) => [i.name, i.purchase_unit_label_en])),
  };
}

const NO_NAMES: ReadonlySet<string> = new Set();

/**
 * Translators for recipe/ingredient names coming from the DB, following the chosen language.
 *
 * Pass `ownRecipesOf` (the signed-in user's id) on screens that show recipe names read
 * from a plan, and render those with `planRecipe`. The user's own recipe names are
 * fetched on every mount rather than cached with the translations, because the user can
 * add or rename a recipe at any time.
 */
export function useCatalogNames(ownRecipesOf?: string) {
  const { locale } = useSettings();
  const [translations, setTranslations] = useState<CatalogTranslations>(EMPTY_TRANSLATIONS);

  useEffect(() => {
    cached ??= loadTranslations().catch((error) => {
      cached = null; // retry on the next mount instead of caching the failure
      throw error;
    });
    cached.then(setTranslations).catch(() => {
      // Untranslated canonical names are an acceptable fallback; nothing else breaks.
    });
  }, []);

  const [ownRecipeNames, setOwnRecipeNames] = useState<ReadonlySet<string>>(NO_NAMES);

  useEffect(() => {
    if (!ownRecipesOf) return;
    let cancelled = false;
    supabase
      .from("recipes")
      .select("name")
      .eq("created_by", ownRecipesOf)
      .then(({ data }) => {
        // On error, fall back to plain translation -- same as before this lookup existed.
        if (!cancelled && data) setOwnRecipeNames(new Set(data.map((r) => r.name)));
      });
    return () => {
      cancelled = true;
    };
  }, [ownRecipesOf]);

  return {
    recipe: (name: string) => recipeName(translations, locale, name),
    planRecipe: (name: string) => planRecipeName(translations, locale, name, ownRecipeNames),
    ingredient: (name: string) => ingredientName(translations, locale, name),
    purchaseLabel: (ingredient: string, label: string) => purchaseLabel(translations, locale, ingredient, label),
  };
}
