import { describe, expect, it } from "vitest";
import { buildCartLink, STORE_BASE_URL, type RetailerProduct } from "./cartLink";
import type { ShoppingListItem } from "./mealPlan";

const row = (ingredient_name: string, units_to_buy: number | null): ShoppingListItem => ({
  ingredient_name,
  quantity_needed: 100,
  purchase_unit_label: units_to_buy === null ? null : "1 kg",
  units_to_buy,
  cost: units_to_buy === null ? null : 1000 * units_to_buy,
});

const products: Record<string, RetailerProduct> = {
  Lentils: { skuId: "990477", sellerId: "1" },
  Chickpeas: { skuId: "2000054", sellerId: "1" },
  Tomato: { skuId: "3573", sellerId: "1" },
};

describe("buildCartLink", () => {
  it("adds one sku/qty/seller triple per row, in order, with units_to_buy as the quantity", () => {
    const { url, leftOut } = buildCartLink([row("Lentils", 2), row("Chickpeas", 1), row("Tomato", 1)], products);
    expect(url).toBe(
      `${STORE_BASE_URL}/checkout/cart/add?sc=1&sku=990477&qty=2&seller=1&sku=2000054&qty=1&seller=1&sku=3573&qty=1&seller=1`,
    );
    expect(leftOut).toEqual([]);
  });

  it("leaves out rows with no units_to_buy, zero units, or no pinned product", () => {
    const { url, leftOut } = buildCartLink(
      [row("Lentils", 2), row("Unpriced", null), row("Chickpeas", 0), row("Homemade", 3)],
      products,
    );
    expect(url).toBe(`${STORE_BASE_URL}/checkout/cart/add?sc=1&sku=990477&qty=2&seller=1`);
    expect(leftOut).toEqual(["Unpriced", "Chickpeas", "Homemade"]);
  });

  it("has no URL when nothing can go in the cart", () => {
    expect(buildCartLink([row("Homemade", 1)], products)).toEqual({ url: null, leftOut: ["Homemade"] });
    expect(buildCartLink([], products)).toEqual({ url: null, leftOut: [] });
  });

  it("uses each product's own seller", () => {
    const { url } = buildCartLink([row("Lentils", 1)], { Lentils: { skuId: "1", sellerId: "olimpicaswl053sfs" } });
    expect(url).toContain("seller=olimpicaswl053sfs");
  });
});
