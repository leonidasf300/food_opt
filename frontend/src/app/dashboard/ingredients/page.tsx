"use client";

import { useEffect, useRef, useState } from "react";
import { Switch } from "@/components/Switch";
import {
  fetchCatalogIngredients,
  fetchCatalogRecipes,
  fetchExcludedIngredientIds,
  saveExclusions,
} from "@/lib/fetchExclusions";
import {
  availableRecipeCount,
  categoryToggle,
  countOn,
  groupByCategory,
  isCategoryOn,
  withToggled,
  type CatalogIngredient,
  type CatalogRecipe,
} from "@/lib/ingredientExclusions";
import { fetchActivePlan, type MealPlan } from "@/lib/mealPlan";
import { useSettings } from "@/lib/i18n/SettingsContext";
import { useCatalogNames } from "@/lib/i18n/useCatalogNames";
import { useDashboardUser } from "../UserContext";
import { ExcludedInPlanNotice } from "../_views/ExcludedInPlanNotice";

export default function IngredientsPage() {
  const { id: userId } = useDashboardUser();
  const { t } = useSettings();
  const ti = t.ingredients;
  const names = useCatalogNames();
  const [ingredients, setIngredients] = useState<CatalogIngredient[]>([]);
  const [recipes, setRecipes] = useState<CatalogRecipe[]>([]);
  const [excluded, setExcluded] = useState<Set<string>>(new Set());
  // Latest exclusions, updated synchronously on every change. Click handlers read this
  // instead of the render-time `excluded`, which is stale when two switches are pressed
  // before React re-renders (a category toggle would be computed from the old state).
  const excludedRef = useRef<Set<string>>(new Set());
  const [plan, setPlan] = useState<MealPlan | null>(null);
  const [saving, setSaving] = useState<ReadonlySet<string>>(new Set());
  const [loaded, setLoaded] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchCatalogIngredients(), fetchCatalogRecipes(), fetchExcludedIngredientIds(userId), fetchActivePlan(userId)])
      .then(([catalogIngredients, catalogRecipes, excludedIds, activePlan]) => {
        setIngredients(catalogIngredients);
        setRecipes(catalogRecipes);
        excludedRef.current = excludedIds;
        setExcluded(excludedIds);
        setPlan(activePlan);
      })
      .catch((error: Error) => setErrorMessage(error.message))
      .finally(() => setLoaded(true));
  }, [userId]);

  /** Applies the change on screen at once, saves it, and undoes just that change if saving fails. */
  async function apply(turnOff: string[], turnOn: string[]) {
    const ids = [...turnOff, ...turnOn];
    if (ids.length === 0) return;
    setErrorMessage(null);
    excludedRef.current = withToggled(excludedRef.current, turnOff, turnOn);
    setExcluded(excludedRef.current);
    setSaving((current) => new Set([...current, ...ids]));
    try {
      await saveExclusions(userId, turnOff, turnOn);
    } catch (error) {
      excludedRef.current = withToggled(excludedRef.current, turnOn, turnOff);
      setExcluded(excludedRef.current);
      setErrorMessage(`${ti.saveFailed} ${(error as Error).message}`);
    } finally {
      setSaving((current) => new Set([...current].filter((id) => !ids.includes(id))));
    }
  }

  if (!loaded) return <p className="mx-auto max-w-2xl">{t.common.loading}</p>;

  const sorted = [...ingredients].sort((a, b) => names.ingredient(a.name).localeCompare(names.ingredient(b.name)));
  const groups = groupByCategory(sorted);
  const { available, total } = availableRecipeCount(recipes, userId, excluded);

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-6">
      <div className="flex flex-col gap-2">
        <h1 className="text-xl font-semibold">{ti.title}</h1>
        <p className="text-sm text-gray-500">{ti.intro}</p>
        <p className="font-medium" aria-live="polite">
          {ti.available(available, total)}
        </p>
      </div>

      <ExcludedInPlanNotice plan={plan} excluded={excluded} />

      {errorMessage && (
        <p role="alert" className="text-red-600">
          {errorMessage}
        </p>
      )}

      {groups.map((group) => {
        const ids = group.ingredients.map((i) => i.id);
        const categoryName = ti.categories[group.key];
        const categoryOn = isCategoryOn(ids, excluded);
        const on = countOn(ids, excluded);
        return (
          <section key={group.key} className="rounded border">
            <div className="flex items-center justify-between gap-3 border-b px-4 py-3">
              <div className="flex items-baseline gap-2">
                <h2 className="font-semibold">{categoryName}</h2>
                {on > 0 && on < ids.length && <span className="text-sm text-gray-500">{ti.partlyOn(on, ids.length)}</span>}
              </div>
              <Switch
                checked={categoryOn}
                label={ti.wholeCategory(categoryName)}
                disabled={ids.some((id) => saving.has(id))}
                onChange={() => {
                  const { turnOff, turnOn } = categoryToggle(ids, excludedRef.current);
                  apply(turnOff, turnOn);
                }}
              />
            </div>
            <ul className="divide-y">
              {group.ingredients.map((ingredient) => {
                const on = !excluded.has(ingredient.id);
                const label = names.ingredient(ingredient.name);
                return (
                  <li key={ingredient.id} className="flex items-center justify-between gap-3 px-4 py-2">
                    <span className={on ? "" : "text-gray-400 line-through"}>{label}</span>
                    <Switch
                      checked={on}
                      label={label}
                      disabled={saving.has(ingredient.id)}
                      onChange={() =>
                        excludedRef.current.has(ingredient.id) ? apply([], [ingredient.id]) : apply([ingredient.id], [])
                      }
                    />
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
