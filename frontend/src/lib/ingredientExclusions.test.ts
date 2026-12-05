import { describe, expect, it } from "vitest";
import {
  availableRecipeCount,
  candidateRecipes,
  categoryToggle,
  countOn,
  excludedIngredientsInPlan,
  groupByCategory,
  isCategoryOn,
  withToggled,
  type CatalogRecipe,
} from "./ingredientExclusions";

const ME = "user-me";
const OTHER = "user-other";

const recipe = (id: string, name: string, ingredientIds: string[], created_by: string | null = null): CatalogRecipe => ({
  id,
  name,
  created_by,
  ingredientIds,
});

describe("groupByCategory", () => {
  it("orders groups like the category table, puts uncategorized last, and skips empty groups", () => {
    const groups = groupByCategory([
      { id: "oil", name: "Olive oil", category: "fats" },
      { id: "x", name: "Mystery", category: null },
      { id: "egg", name: "Egg", category: "animal_protein" },
      { id: "milk", name: "Milk", category: "dairy" },
      { id: "chicken", name: "Chicken", category: "animal_protein" },
    ]);
    expect(groups.map((g) => g.key)).toEqual(["animal_protein", "dairy", "fats", "other"]);
    expect(groups[0].ingredients.map((i) => i.id)).toEqual(["egg", "chicken"]);
  });

  it("treats an unknown category key as uncategorized", () => {
    expect(groupByCategory([{ id: "a", name: "A", category: "snacks" }]).map((g) => g.key)).toEqual(["other"]);
  });
});

describe("category switch", () => {
  const ids = ["a", "b", "c"];

  it("stays on while any ingredient is on, and is off only when all are off", () => {
    expect(isCategoryOn(ids, new Set())).toBe(true);
    expect(isCategoryOn(ids, new Set(["x"]))).toBe(true);
    // Regression: turning off one ingredient used to flip the whole category's switch off.
    expect(isCategoryOn(ids, new Set(["b"]))).toBe(true);
    expect(isCategoryOn(ids, new Set(["a", "b"]))).toBe(true);
    expect(isCategoryOn(ids, new Set(ids))).toBe(false);
  });

  it("counts how many ingredients are on", () => {
    expect(countOn(ids, new Set(["b", "x"]))).toBe(2);
  });

  it("turns the whole category off when it's on, touching only what changes", () => {
    expect(categoryToggle(ids, new Set(["x"]))).toEqual({ turnOff: ["a", "b", "c"], turnOn: [] });
    // Partly on is still on: pressing it turns the rest off, not everything on.
    expect(categoryToggle(ids, new Set(["b"]))).toEqual({ turnOff: ["a", "c"], turnOn: [] });
  });

  it("turns everything back on when it's fully off", () => {
    expect(categoryToggle(ids, new Set(ids))).toEqual({ turnOff: [], turnOn: ["a", "b", "c"] });
  });

  it("one ingredient on/off never changes the category switch except at the edges", () => {
    // Starting all on, turning ingredients off one by one keeps the switch on until the last.
    let excluded = new Set<string>();
    for (const [i, id] of ids.entries()) {
      excluded = withToggled(excluded, [id], []);
      expect(isCategoryOn(ids, excluded)).toBe(i < ids.length - 1);
    }
    // And turning one back on is enough to turn it on again.
    expect(isCategoryOn(ids, withToggled(excluded, [], ["c"]))).toBe(true);
  });

  it("applies a toggle without mutating the input", () => {
    const excluded = new Set(["a"]);
    expect([...withToggled(excluded, ["b"], ["a"])]).toEqual(["b"]);
    expect([...excluded]).toEqual(["a"]);
  });
});

describe("candidateRecipes / availableRecipeCount", () => {
  const recipes = [
    recipe("1", "Arroz con pollo", ["rice", "chicken"]),
    recipe("2", "Lentejas", ["lentils"]),
    recipe("3", "Avena", ["oats", "milk"]),
    recipe("4", "Lentejas", ["lentils", "egg"], ME), // my own, shadows the sample one
    recipe("5", "Ensalada", ["spinach"], OTHER), // someone else's: never counted
  ];

  it("uses sample recipes plus my own, one per name, my own winning", () => {
    const chosen = candidateRecipes(recipes, ME);
    expect(chosen.map((r) => r.id).sort()).toEqual(["1", "3", "4"]);
  });

  it("among several of my own with one name, keeps the lowest id like the backend", () => {
    const dupes = [recipe("b", "Sopa", ["x"], ME), recipe("a", "Sopa", ["y"], ME), recipe("c", "Sopa", ["z"])];
    expect(candidateRecipes(dupes, ME).map((r) => r.id)).toEqual(["a"]);
  });

  it("counts everything when nothing is excluded", () => {
    expect(availableRecipeCount(recipes, ME, new Set())).toEqual({ available: 3, total: 3 });
  });

  it("drops every recipe that uses an excluded ingredient", () => {
    expect(availableRecipeCount(recipes, ME, new Set(["chicken"]))).toEqual({ available: 2, total: 3 });
    expect(availableRecipeCount(recipes, ME, new Set(["chicken", "milk"]))).toEqual({ available: 1, total: 3 });
  });

  it("judges a name by my own recipe, not the sample one it shadows", () => {
    // Excluding egg removes my "Lentejas"; the sample "Lentejas" must not stand in for it.
    expect(availableRecipeCount(recipes, ME, new Set(["egg"]))).toEqual({ available: 2, total: 3 });
  });
});

describe("excludedIngredientsInPlan", () => {
  const recipes = [
    recipe("1", "Arroz con pollo", ["rice", "chicken"]),
    recipe("2", "Lentejas", ["lentils"]),
    recipe("4", "Lentejas", ["lentils", "egg"], ME),
  ];

  it("is empty when nothing is excluded", () => {
    expect(excludedIngredientsInPlan(["Arroz con pollo"], recipes, ME, new Set())).toEqual([]);
  });

  it("lists each excluded ingredient the plan uses, once", () => {
    const used = excludedIngredientsInPlan(["Arroz con pollo", "Arroz con pollo"], recipes, ME, new Set(["chicken", "oats"]));
    expect(used).toEqual(["chicken"]);
  });

  it("resolves a plan's recipe name to my own recipe first", () => {
    expect(excludedIngredientsInPlan(["Lentejas"], recipes, ME, new Set(["egg"]))).toEqual(["egg"]);
    expect(excludedIngredientsInPlan(["Lentejas"], recipes, OTHER, new Set(["egg"]))).toEqual([]);
  });

  it("skips names that no longer match any recipe", () => {
    expect(excludedIngredientsInPlan(["Borrada"], recipes, ME, new Set(["chicken"]))).toEqual([]);
  });
});
