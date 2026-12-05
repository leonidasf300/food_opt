# Import scripts

## `import_usda.py`

Importa el snapshot inicial de ingredientes desde USDA FoodData Central (ver [`especificaciones/00-constitution.md`](../../especificaciones/00-constitution.md)). Llena `ingredients` + `ingredient_nutrients`; **no** llena precio/unidad de compra — eso viene después vía API comercial o curación manual, por eso esas columnas son nullable.

### Setup

```
cd supabase/scripts
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -r requirements.txt
```

### Requisitos

- Una API key personal de USDA FDC (gratis, alta instantánea en https://api.data.gov/signup/?key). El `DEMO_KEY` compartido tiene un rate limit muy bajo y no sirve para un import real — lo comprobamos en la práctica.
- El stack local de Supabase corriendo (`npx supabase start` desde la raíz del repo), o una `SUPABASE_DB_URL` apuntando a donde corresponda.

### Correr

Poné `USDA_API_KEY=...` en `supabase/scripts/.env` (copiá `.env.example`), o exportala en el shell:

```
USDA_API_KEY=tu_key python import_usda.py
```

Por default escribe contra Postgres local (`postgresql://postgres:postgres@127.0.0.1:58322/postgres`, el puerto shifteado — ver `supabase/README.md`). Para apuntar a otro destino: `SUPABASE_DB_URL=postgresql://... USDA_API_KEY=... python import_usda.py`.

**Para apuntar al proyecto cloud, usar el connection pooler, no el host directo:** `db.<ref>.supabase.co` solo resuelve a IPv6 en proyectos nuevos — si tu red no tiene salida IPv6 (común), la conexión falla con "failed to resolve host". El pooler sí resuelve a IPv4:

```
SUPABASE_DB_URL="postgresql://postgres.<ref>:<db-password>@aws-0-<region>.pooler.supabase.com:6543/postgres" USDA_API_KEY=... python import_usda.py
```

(`<region>` es la de tu proyecto, ej. `us-east-1`; se ve en Project Settings → Database → Connection string, opción "Transaction pooler").

Es **idempotente**: correrlo de nuevo actualiza los ingredientes existentes (matcheados por `source='usda'` + `external_id`=fdcId) en vez de duplicarlos.

### Qué importa

La lista está en [`seed_ingredients.py`](seed_ingredients.py) — 40 ingredientes comunes (15 originales + 25 de la Entrega 2, estos importados con `import_usda_csv.py`) (proteínas, granos, vegetales, grasas), cada uno con su `fdcId` de USDA **pinneado explícitamente**, no resuelto por búsqueda de texto en tiempo de import. Motivo: la búsqueda por relevancia de FDC no es confiable para esto — en la primera corrida, "sweet potato, raw" matcheó primero con "Sweet Potato puffs, frozen" y "oats" con "Oil, oat". Para agregar un ingrediente nuevo: buscarlo en https://fdc.nal.usda.gov/food-search, verificar a mano que la descripción es la correcta, y pinnear ese `fdcId`.

No es un catálogo curado, es un punto de partida: extender la lista según haga falta.

### Estado

**Corrido contra local y contra el proyecto cloud real (`food-opt`): 15/15 ingredientes en ambos, verificado vía la API REST autenticada en los dos casos.**

**Nota sobre el pooler:** todos los scripts acá conectan con `prepare_threshold=None`. Sin eso, correr un script con suficientes ejecuciones repetidas del mismo `INSERT`/`UPDATE` contra el connection pooler de Supabase (modo transacción) revienta con `DuplicatePreparedStatement` — el pooler puede mandar cada query a un backend distinto, y las prepared statements de psycopg no sobreviven eso. Lo encontramos corriendo `import_recipes.py` contra cloud.

## `import_usda_csv.py`

Mismo resultado que `import_usda.py` (filas `ingredients` con `source = 'usda'` y `external_id = fdcId`, más los cuatro nutrientes por 100 g; reusa sus funciones de upsert), pero leyendo la **descarga pública sin clave** del dataset *SR Legacy* en vez de la API, que exige clave y el 2026-12-05 no respondía desde esta red:

```
# bajar y descomprimir fuera del repo (no se versiona):
# https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip
python import_usda_csv.py ruta/a/FoodData_Central_sr_legacy_food_csv_2018-04
```

Solo importa los `fdcId` de `seed_ingredients.py` que están en SR Legacy. Cinco de los 15 originales son del dataset *Foundation* y no están: los reporta y no los toca. Los otros diez se reescriben con el mismo nombre y los mismos valores (es la misma fuente). Corrido en local el 2026-12-05: los 25 ingredientes de la Entrega 2 (40 en total).

## `set_prices_olimpica.py`

Reemplaza a `set_prices_co.py` (precios leídos a mano de exito.com el 2026-09-22). Lee el precio **actual** de cada producto fijado en [`seed_products_olimpica.py`](seed_products_olimpica.py) desde la API pública de catálogo de Olímpica (`/api/catalog_system/pub/products/search?fq=skuId:<itemId>`) y actualiza `purchase_unit_label/size/price`, `retailer`, `retailer_sku_id`, `retailer_seller_id`, `retailer_product_name` y `price_updated_at`. Refrescar precios = volver a correrlo.

- **Qué producto** es decisión manual, fijada en `seed_products_olimpica.py` (SKU, vendedor, gramos por unidad de compra, etiqueta ES/EN). Ahí están documentadas las estimaciones (huevo 50 g/unidad, atún ~112 g escurrido por lata de 160 g, lomo de cerdo vendido por kg).
- **Qué precio:** el regular del vendedor "1" (Olímpica) según la simulación de checkout sin código postal ni sesión (`listPrice` cuando hay promoción), que es la ubicación por defecto de la tienda, **Barranquilla**, no Medellín: la ciudad solo se elige en la sesión de la tienda. Una sesión de navegador además recibe la campaña `promociones-costa`, que baja o sube algunos productos por peso; no se guarda (ver el docstring y [`00-constitution.md`](../../especificaciones/00-constitution.md)).
- Dos peticiones por ingrediente (catálogo + simulación), con pausa de 1,5 s entre ingredientes, y un `User-Agent` que identifica al script; si la tienda responde algo que no es JSON de catálogo, para y lo reporta.
- `purchase_unit_size` en gramos, líquidos incluidos (mL ≈ g; USDA reporta leche y aceite por masa).

```
python set_prices_olimpica.py
```

Corrido en local el 2026-12-05: 40/40 ingredientes.

## `import_recipes.py`

Importa las recetas base de [`seed_recipes.py`](seed_recipes.py) (48 recetas: las 23 originales con los 15 primeros ingredientes y 25 agregadas en la Entrega 2 con los 25 nuevos, cada uno en al menos dos) y después imprime el costo/nutrientes agregados de cada una para poder verificarlos a mano contra la vista `recipe_totals`. Correr después de importar los ingredientes y de `set_prices_olimpica.py`. Idempotente (upsert por nombre entre recetas globales), así que correrlo de nuevo tras agregar recetas a `seed_recipes.py` es seguro.

```
python import_recipes.py
```

Idempotente: re-correrlo borra y vuelve a crear las recetas que matchean por nombre (entre las recetas globales, `created_by is null`), no las duplica.

## `set_categories.py`

Llena `ingredients.category` (proteínas animales, lácteos, etc.) a partir del mapa de [`seed_categories.py`](seed_categories.py), que usa como clave el nombre canónico en inglés de USDA. Como `set_translations.py`, es un script y no una migración: las filas de ingredientes existen recién después de `import_usda.py`. Idempotente (`UPDATE` por nombre, solo ingredientes de USDA). Reporta los nombres que no encuentra y los ingredientes que quedan sin categoría (se muestran en el grupo "Otros" de `/dashboard/ingredients`).

```
python set_categories.py
```

Aplicado en local el 2026-12-05: 40/40 ingredientes.

## Orden de ejecución

1. `import_usda.py` (API, necesita clave) y/o `import_usda_csv.py` (CSV de SR Legacy) — ingredientes + nutrientes
2. `set_prices_olimpica.py` — precios y producto de Olímpica (necesita los ingredientes)
3. `import_recipes.py` — recetas (necesita ingredientes + precios)
4. `set_translations.py` — nombres ES/EN de ingredientes y recetas
5. `set_categories.py` — categoría de cada ingrediente (solo necesita el paso 1)
