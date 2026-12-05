import { supabase } from "@/lib/supabase/client";
import type { RetailerProduct } from "./cartLink";

/**
 * The pinned store product of each of these ingredients, by canonical name. Read from
 * `ingredients` when the list is shown, not stored in the plan, so plans saved before the
 * products were pinned also get a cart link. If an ingredient's product changes after a
 * plan was generated, that plan's quantities may not match the new package (accepted).
 */
export async function fetchRetailerProducts(ingredientNames: string[]): Promise<Record<string, RetailerProduct>> {
  if (ingredientNames.length === 0) return {};
  const { data, error } = await supabase
    .from("ingredients")
    .select("name, retailer_sku_id, retailer_seller_id")
    .in("name", ingredientNames)
    .not("retailer_sku_id", "is", null)
    .not("retailer_seller_id", "is", null);
  if (error) throw new Error(error.message);
  const products: Record<string, RetailerProduct> = {};
  for (const row of data ?? []) {
    products[row.name as string] = { skuId: row.retailer_sku_id as string, sellerId: row.retailer_seller_id as string };
  }
  return products;
}
