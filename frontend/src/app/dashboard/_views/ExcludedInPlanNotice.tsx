"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { fetchCatalogIngredients, fetchCatalogRecipes, fetchExcludedIngredientIds } from "@/lib/fetchExclusions";
import { excludedIngredientsInPlan, type CatalogIngredient, type CatalogRecipe } from "@/lib/ingredientExclusions";
import type { MealPlan } from "@/lib/mealPlan";
import { useSettings } from "@/lib/i18n/SettingsContext";
import { useCatalogNames } from "@/lib/i18n/useCatalogNames";
import { useDashboardUser } from "../UserContext";

/**
 * Warns when the active plan uses an ingredient the user has turned off. The plan is never
 * changed on its own (especificaciones/06-exclusion-ingredientes.md), so this only points
 * at "Generar plan". Shared by the ingredients page, PlanView and Hoy.
 *
 * `excluded`: pass the live set where the user is toggling ingredients (the ingredients
 * page); otherwise the saved exclusions are loaded once. `showLink`: off on the plan page
 * itself, where the generate button is right there.
 */
export function ExcludedInPlanNotice({
  plan,
  excluded,
  showLink = true,
}: {
  plan: MealPlan | null;
  excluded?: ReadonlySet<string>;
  showLink?: boolean;
}) {
  const { id: userId } = useDashboardUser();
  const { t } = useSettings();
  const names = useCatalogNames();
  const [catalog, setCatalog] = useState<{ ingredients: CatalogIngredient[]; recipes: CatalogRecipe[] } | null>(null);
  const [savedExcluded, setSavedExcluded] = useState<Set<string> | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchCatalogIngredients(), fetchCatalogRecipes()])
      .then(([ingredients, recipes]) => !cancelled && setCatalog({ ingredients, recipes }))
      .catch(() => {
        // The notice is advisory: if it can't load, the page still works without it.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (excluded) return;
    let cancelled = false;
    fetchExcludedIngredientIds(userId)
      .then((ids) => !cancelled && setSavedExcluded(ids))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [excluded, userId]);

  const active = excluded ?? savedExcluded;
  if (!plan || !catalog || !active) return null;

  const planRecipes = new Set(plan.meal_plan_days.flatMap((day) => Object.keys(day.servings)));
  const usedIds = excludedIngredientsInPlan(planRecipes, catalog.recipes, userId, active);
  if (usedIds.length === 0) return null;

  const nameById = new Map(catalog.ingredients.map((i) => [i.id, i.name]));
  const usedNames = usedIds
    .map((id) => names.ingredient(nameById.get(id) ?? id))
    .sort((a, b) => a.localeCompare(b));
  // Semicolons, not a natural-language list: ingredient names carry their own commas
  // ("Huevo entero, crudo"), which made "a, b, c y d" ambiguous.
  const list = usedNames.join("; ");

  return (
    <div role="status" className="rounded border border-amber-500 bg-amber-50 p-3 text-sm dark:bg-amber-950/30">
      {t.exclusionNotice.text(list)}{" "}
      {showLink && (
        <Link href="/dashboard/plan" className="font-medium underline">
          {t.exclusionNotice.generate}
        </Link>
      )}
    </div>
  );
}
