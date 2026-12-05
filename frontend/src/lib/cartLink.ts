import type { ShoppingListItem } from "./mealPlan";

// A link that opens the shopping list as a pre-filled cart in the store (Entrega 3,
// especificaciones/06-exclusion-ingredientes.md). The app only builds a URL: it makes no
// request to the store, handles no payment and signs in to nothing.
//
// VTEX's cart-add URL, checked by hand on olimpica.com on 2026-12-05 (no sign-in): it adds
// each sku/qty/seller triple to the visitor's cart. The city isn't part of the link: the
// store uses its own default location (Barranquilla) until the user picks one there.

export const STORE_BASE_URL = "https://www.olimpica.com";
/** Sales channel: the store's default. Same value supabase/scripts/set_prices_olimpica.py reads prices from. */
export const STORE_SALES_CHANNEL = "1";

/** The pinned store product of an ingredient (ingredients.retailer_sku_id / retailer_seller_id). */
export type RetailerProduct = { skuId: string; sellerId: string };

export type CartLink = {
  /** null when no row could go in the cart. */
  url: string | null;
  /** Canonical names of the ingredients left out, to be added by hand. */
  leftOut: string[];
};

/**
 * Quantity of each product = `units_to_buy`. Left out: rows without `units_to_buy`, with 0,
 * or whose ingredient has no pinned product.
 */
export function buildCartLink(
  items: readonly ShoppingListItem[],
  products: Readonly<Record<string, RetailerProduct | undefined>>,
): CartLink {
  const params = new URLSearchParams({ sc: STORE_SALES_CHANNEL });
  const leftOut: string[] = [];
  let added = 0;
  for (const item of items) {
    const product = products[item.ingredient_name];
    const quantity = item.units_to_buy;
    if (!product || quantity === null || !Number.isInteger(quantity) || quantity <= 0) {
      leftOut.push(item.ingredient_name);
      continue;
    }
    params.append("sku", product.skuId);
    params.append("qty", String(quantity));
    params.append("seller", product.sellerId);
    added += 1;
  }
  return { url: added > 0 ? `${STORE_BASE_URL}/checkout/cart/add?${params}` : null, leftOut };
}
