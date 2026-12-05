"use client";

import { useEffect, useMemo, useState } from "react";
import type { ShoppingListItem } from "@/lib/mealPlan";
import { buildCartLink, type RetailerProduct } from "@/lib/cartLink";
import { fetchRetailerProducts } from "@/lib/fetchRetailerProducts";
import { useSettings } from "@/lib/i18n/SettingsContext";
import { useCatalogNames } from "@/lib/i18n/useCatalogNames";

/**
 * "Open cart in Olímpica": the shopping list as a pre-filled store cart, in a new tab.
 * Shown under the shopping list (Lista de compras and the shopping step of Hoy). Hidden
 * when no ingredient has a pinned store product.
 */
export function StoreCartLink({ items }: { items: ShoppingListItem[] }) {
  const { t } = useSettings();
  const names = useCatalogNames();
  const [products, setProducts] = useState<Record<string, RetailerProduct> | null>(null);

  const ingredientKey = items.map((item) => item.ingredient_name).join("\n");
  useEffect(() => {
    let cancelled = false;
    fetchRetailerProducts(ingredientKey ? ingredientKey.split("\n") : [])
      .then((found) => !cancelled && setProducts(found))
      // Without the SKUs there's no link to build: show nothing rather than an error.
      .catch(() => !cancelled && setProducts({}));
    return () => {
      cancelled = true;
    };
  }, [ingredientKey]);

  const link = useMemo(() => (products ? buildCartLink(items, products) : null), [items, products]);
  if (!link?.url) return null;

  const tc = t.shopping.cart;
  return (
    <div className="flex flex-col gap-2 rounded border p-3 text-sm">
      <a
        href={link.url}
        target="_blank"
        rel="noopener noreferrer"
        className="self-start rounded bg-black px-4 py-2 text-white dark:bg-white dark:text-black"
      >
        {tc.open}
      </a>
      {link.leftOut.length > 0 && (
        <p className="text-amber-700 dark:text-amber-400">
          {tc.leftOut(link.leftOut.map((name) => names.ingredient(name)).join("; "))}
        </p>
      )}
      <p className="text-gray-500">{tc.note}</p>
    </div>
  );
}
