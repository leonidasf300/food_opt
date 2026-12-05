-- The exact store product behind each ingredient's price (especificaciones/06-exclusion-ingredientes.md, Entrega 2).
--
-- purchase_unit_label/size/price keep their meaning and are still what the rest of the
-- system uses. These columns record which product they were read from, so prices can be
-- refreshed by script (supabase/scripts/set_prices_olimpica.py) and a cart link can be
-- built from the SKU (Entrega 3). All nullable: an ingredient created by hand has none.
--
-- Schema only; the values are filled by set_prices_olimpica.py. No new GRANTs: the
-- existing select grant on ingredients (20260921161544_grant_table_privileges.sql)
-- already covers new columns.

alter table public.ingredients
  add column retailer text
    constraint ingredients_retailer_valid check (retailer in ('olimpica')),
  add column retailer_sku_id text,
  add column retailer_seller_id text,
  add column retailer_product_name text,
  add column price_updated_at timestamptz;
