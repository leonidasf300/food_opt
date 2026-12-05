# Ingredientes por usuario: categorías, exclusiones y catálogo ampliado

**Fase SDD:** Specify + Plan. Escrito el 2026-12-05.
**Alcance:** solo local. Nada de esto se sube a la nube en esta ronda (ver "Fuera de alcance").

## Qué se quiere

Un usuario puede no querer ciertos ingredientes, por gusto o por alergia. Debe poder apagarlos, la elección queda guardada en su cuenta, y los planes de comida que genere no los usan. Para que eso sea usable, los ingredientes se muestran agrupados por categoría (proteínas, lácteos, etc.) y el catálogo crece, porque con 15 ingredientes apagar dos o tres deja al optimizador sin opciones.

Son tres entregas, en este orden:

1. **Entrega 1:** categorías, exclusiones y la pantalla nueva, con los 15 ingredientes actuales.
2. **Entrega 2:** ampliar el catálogo a unos 40 ingredientes y unas 48 recetas, con precios de Olímpica y el producto exacto de cada ingrediente guardado.
3. **Entrega 3:** un enlace que abre la lista de compras como carrito prellenado en la tienda.

## Decisiones ya tomadas

| Tema | Decisión |
|---|---|
| Tipo de preferencia | Solo encendido/apagado. "Ingredientes preferidos" (criterio suave) queda para una versión posterior. |
| Significado de "apagado" | Exclusión dura: ninguna receta que contenga el ingrediente entra al plan. |
| Alergia vs. gusto | No se distinguen. Para el optimizador es lo mismo. |
| Dónde vive la pantalla | Página propia, en el grupo **Biblioteca** de la barra lateral, junto a Recetas. No entra al asistente de primera visita. |
| Plan activo | No se modifica solo. Si usa un ingrediente apagado, se muestra un aviso que sugiere generar uno nuevo. |
| Huevo | Va en proteínas animales. |
| Valor por defecto | Todo encendido. Un usuario sin filas guardadas no excluye nada. |

## Decisiones de la Entrega 2 (tomadas el 2026-12-05)

| Tema | Decisión |
|---|---|
| Tienda | **Olímpica**, para los 40 ingredientes, incluidos los 15 que hoy tienen precio de exito.com. Todos los productos deben ser de la misma tienda porque la meta siguiente es armar un carrito. |
| Por qué no Éxito | Su sitio y su API de catálogo responden con un reto anti-bots de Cloudflare a las lecturas automáticas (comprobado el 2026-12-05). No se debe saltar. |
| Ciudad | **Medellín.** Los precios varían por ciudad. |
| Varias tiendas | No por ahora: una sola tienda, con columnas simples en `ingredients`. |
| Carrito | Tercera entrega. La segunda solo deja los datos listos. |
| Alcance del carrito | Solo el enlace al carrito prellenado. Sin validación previa de precios o existencias dentro de la app. |
| Dónde va el botón | En "Lista de compras" y en el paso de compras de "Hoy". |
| Ciudad del carrito | Medellín fija, igual que los precios. No hay ubicación por usuario. |
| Lista de ingredientes | Aprobados los 25 nuevos de la tabla de abajo. |

---

## Entrega 1: categorías, exclusiones y pantalla

### Base de datos

Una migración nueva (`npx supabase migration new ingredient_categories_and_exclusions`), aplicada con `npx supabase migration up`.

> **No usar `npx supabase db reset`.** Borra los usuarios y datos locales existentes.

- **Columna `ingredients.category`** (`text`, nullable, con `check` sobre la lista de claves). Null significa "sin categoría" y se muestra en un grupo "Otros". Claves:

  | Clave | Nombre ES | Nombre EN |
  |---|---|---|
  | `animal_protein` | Proteínas animales | Animal protein |
  | `plant_protein` | Proteínas vegetales | Plant protein |
  | `dairy` | Lácteos | Dairy |
  | `grains` | Cereales y granos | Grains and cereals |
  | `vegetables` | Verduras | Vegetables |
  | `tubers` | Tubérculos | Tubers |
  | `fruits` | Frutas | Fruits |
  | `fats` | Grasas, aceites y frutos secos | Fats, oils and nuts |

  Los nombres visibles viven en `frontend/src/lib/i18n/messages.ts`, no en la base.

- **Tabla `user_excluded_ingredients`**: `user_id` (→ `profiles`, `on delete cascade`), `ingredient_id` (→ `ingredients`, `on delete cascade`), `created_at`; clave primaria `(user_id, ingredient_id)`. Solo hay fila para lo apagado.
  - RLS activado, con políticas de `select`, `insert` y `delete` sobre las filas propias (`auth.uid() = user_id`).
  - `GRANT select, insert, delete` a `authenticated`. RLS sola no expone la tabla (ver `20260921161544_grant_table_privileges.sql`).

- **Datos de categoría:** como las traducciones, se cargan por script y no por migración, porque las filas existen solo después de importar. Agregar el mapa nombre → categoría (en `supabase/scripts/`, siguiendo el patrón de `seed_translations.py` + `set_translations.py`) y documentar el orden de ejecución en `supabase/scripts/README.md`.

  Asignación de los 15 actuales:
  - `animal_protein`: Chicken breast, Salmon, Egg, Ground beef
  - `plant_protein`: Lentils, Black beans, Tofu
  - `dairy`: Whole milk, Greek yogurt
  - `grains`: White rice, Rolled oats
  - `vegetables`: Broccoli, Spinach
  - `tubers`: Sweet potato
  - `fats`: Olive oil

### Backend (`backend/`)

- `food_opt/data.py`, `RECIPES_QUERY`: excluir toda receta que tenga algún ingrediente apagado por el usuario que pide el plan. El filtro va **después** de la de-duplicación por nombre, igual que el de ingredientes sin precio: si la receta propia del usuario contiene un ingrediente apagado, no debe ser reemplazada en silencio por la receta de muestra del mismo nombre (la pantalla de seguimiento mostraría los ingredientes de la del usuario).
- Sin `user_id` no hay exclusiones.
- `model.py` y `shopping_list.py` no cambian.
- `food_opt/api.py`: hoy un catálogo vacío responde 500 ("No recipes available"). Si queda vacío por las exclusiones es un error causado por el usuario y debe ser **422** con un mensaje claro. Un 500 sale sin cabeceras CORS y el navegador lo muestra como "no se pudo conectar".
- El backend se conecta como dueño de la base, así que RLS no aplica: el filtro por `user_id` en la consulta es lo único que separa a un usuario de otro.

Tests:
- `tests/test_data.py` (contra la base local, en transacción revertida, siempre contra `DEFAULT_LOCAL_DB_URL`): apagar un ingrediente saca sus recetas y no las demás; las exclusiones de otro usuario no afectan; sin `user_id` no se excluye nada.
- `tests/test_http.py` o `test_api.py`: catálogo vacío → 422 con detalle de texto y cabecera CORS.

### Frontend (`frontend/`)

Leer `frontend/AGENTS.md` antes de asumir APIs de Next.js.

- **Página nueva `/dashboard/ingredients`**, registrada en `src/app/dashboard/sections.ts` dentro del grupo `library`, con su clave en `nav`.
- **Contenido:**
  - Ingredientes agrupados por categoría, en el orden de la tabla de arriba, cada uno con un interruptor (`role="switch"`, usable con teclado).
  - Cada categoría tiene un interruptor propio: está encendido mientras al menos uno de sus ingredientes lo esté, y apagado solo cuando están todos apagados. Al pulsarlo encendido apaga la categoría completa; apagado, la enciende completa. Si la categoría está a medias se muestra "N de M encendidos" junto al nombre.
    - *Cambiado el 2026-12-05 tras probarlo:* la regla original ("encendido solo si todos lo están") hacía que apagar un solo ingrediente pusiera en apagado el interruptor de toda su categoría, y se leía como si la categoría se hubiera apagado.
  - Los cambios se guardan al momento (insertar o borrar la fila), sin botón "Guardar". Si el guardado falla, el interruptor vuelve a su estado y se muestra el error.
  - Contador "Recetas disponibles para tus planes: X de Y", que se actualiza al cambiar un interruptor. Usa la misma regla que el backend: recetas de muestra más las propias, sin duplicar por nombre (gana la propia).
  - Texto corto que explique qué hace apagar un ingrediente.
- **Aviso de plan activo:** si el plan activo usa alguna receta con un ingrediente apagado, mostrar un aviso con los ingredientes afectados y un enlace a "Generar plan". Va en la página de ingredientes, en "Generar plan" (`PlanView`) y en "Hoy". Un solo componente compartido.
- **Página de Recetas:** marcar con una etiqueta las recetas que no se usan en los planes del usuario por contener un ingrediente apagado.
- **Error al generar plan:** si el backend responde 422 y el usuario tiene ingredientes apagados, agregar al mensaje una pista localizada ("tienes N ingredientes apagados; puede ser la causa"), con enlace a la página.
- **Lógica pura y testeada** (vitest) en `src/lib/`, separada de las consultas a Supabase, como `setupStatus.ts`: recetas disponibles dado un conjunto de exclusiones, estado del interruptor de categoría, e ingredientes apagados que usa un plan.
- **Idiomas:** todo texto nuevo va en los dos diccionarios de `messages.ts` (el inglés está tipado contra el español; una clave faltante rompe el build). Los nombres de ingredientes salen de `useCatalogNames().ingredient`.
- Usar `useDashboardUser()` para el usuario; las páginas no llaman a `getUser()`.

### Criterios de aceptación

1. Un usuario apaga un ingrediente, recarga la página y sigue apagado. Otro usuario no ve ese cambio.
2. Un plan generado después no contiene ninguna receta con ese ingrediente, y la lista de compras tampoco lo trae.
3. Apagar una categoría completa apaga todos sus ingredientes; volver a encenderla los enciende.
4. Con tantos ingredientes apagados que no hay plan posible, el usuario ve un mensaje que lo explica, no "no se pudo conectar".
5. Con un plan activo que usa un ingrediente recién apagado, aparece el aviso en las tres pantallas, y desaparece al generar un plan nuevo.
6. Todo funciona en español e inglés.
7. `python -m pytest -q` en `backend/`, y `npm run test`, `npm run lint` y `npm run build` en `frontend/`, pasan.
8. Probado en el navegador en `http://localhost:3000` (nunca `127.0.0.1`). Para iniciar sesión, registrar un usuario nuevo en local: la confirmación de correo está desactivada. Decir explícitamente qué se probó en navegador y qué no.

---

## Entrega 2: catálogo ampliado

### Datos nutricionales (USDA)

- La API de USDA (`api.nal.usda.gov`) exige clave y el 2026-12-05 no respondía desde esta red. No depender de ella.
- Usar la **descarga pública sin clave** de FoodData Central, dataset *SR Legacy* en CSV: `https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip` (6 MB, comprobado que descarga). Trae `food.csv`, `food_nutrient.csv` y `nutrient.csv`.
- Agregar un camino de importación desde ese CSV (script nuevo o modo de `import_usda.py`) que produzca exactamente las mismas filas que el camino por API: `ingredients` con `source = 'usda'` y `external_id = fdcId`, y los cuatro nutrientes (`calories`, `protein_g`, `fat_g`, `carbs_g`) por 100 g.
- Cada ingrediente nuevo se fija por `fdcId`, verificando que la descripción sea la del alimento **crudo o seco** que se quiere. La búsqueda por texto ya dio coincidencias equivocadas antes (ver `seed_ingredients.py`).
- No tocar los `fdcId` de los 15 existentes. Varios son del dataset *Foundation* y no están en SR Legacy.
- El zip descargado no se versiona.

### Precios y producto fijado (Olímpica, Medellín)

**Esquema.** Una migración nueva agrega a `ingredients` los datos del producto elegido, todos nullable (un ingrediente creado a mano no los tiene):

| Columna | Contenido |
|---|---|
| `retailer` | Tienda; hoy solo `'olimpica'` |
| `retailer_sku_id` | `itemId` del producto en la tienda |
| `retailer_seller_id` | Vendedor (`sellerId`) de la oferta usada |
| `retailer_product_name` | Nombre del producto tal como lo publica la tienda |
| `price_updated_at` | Cuándo se leyó el precio por última vez |

`purchase_unit_label`, `purchase_unit_size` y `purchase_unit_price` siguen siendo lo que usa el resto del sistema; no cambian de significado.

**Fuente.** `https://www.olimpica.com/api/catalog_system/pub/products/search?ft=<texto>`: API pública de catálogo, responde JSON sin clave (comprobado el 2026-12-05). De cada resultado interesan `items[].itemId`, `items[].sellers[].sellerId` y `commertialOffer.Price` / `ListPrice`.

**Precio para Medellín.** El precio de la búsqueda corresponde al canal de venta por defecto, que puede no ser el de Medellín. Intentar validarlo con la simulación de VTEX (`POST https://www.olimpica.com/api/checkout/pub/orderForms/simulation`, con `items[{id, quantity, seller}]`, `country: "COL"` y un código postal de Medellín, por ejemplo `050001`). Este endpoint **no se ha probado** contra Olímpica. Si funciona, guardar ese precio; si no, guardar el de catálogo. En ambos casos, reportar cuál se usó y dejarlo escrito en el script y en la constitución.

**Elección del producto.** Se hace una vez por ingrediente, a mano, y queda fijada en un archivo de datos (ingrediente → `itemId`, vendedor, gramos del empaque, etiqueta en español e inglés):
- El genérico o la marca propia de tamaño familiar cuando exista.
- Precio regular, no de promoción (`ListPrice` cuando difiera de `Price`).
- Nunca "el primer resultado": la búsqueda devuelve combos y productos no relacionados.
- Que el producto esté disponible.
- Para los 15 ingredientes actuales, buscar el equivalente más cercano al producto de exito.com que tienen hoy.

**Script.** Reemplazar o reescribir `set_prices_co.py` para que lea el precio actual de cada producto fijado y actualice las columnas. Refrescar precios es volver a correrlo. Una petición por ingrediente, con pausa entre peticiones, sin falsear cabeceras ni saltar ninguna protección; si la tienda empieza a bloquear, parar y reportar.

**Reglas de datos.**
- `purchase_unit_size` siempre en gramos (los líquidos también, ver la nota en `set_prices_co.py`).
- Productos vendidos por unidad (frutas, verduras sueltas): convertir a gramos con un peso estimado por unidad, y dejar la estimación documentada, como ya se hace con huevo y batata.
- Si un ingrediente no tiene producto razonable en Olímpica, no inventar el precio: dejarlo fuera del catálogo y reportarlo.
- Los planes ya guardados conservan su lista de compras con los precios viejos. No se recalculan.

Actualizar `especificaciones/00-constitution.md`: fuente nueva, ciudad, fecha, y que la lectura es por script pero la elección del producto sigue siendo manual.

### Ingredientes (25 nuevos, 40 en total)

Lista aprobada. El nombre canónico de cada uno es la descripción que se fije de USDA.

| Categoría | Ya existen | Nuevos |
|---|---|---|
| Proteínas animales | Pechuga de pollo, salmón, huevo, carne molida | Lomo de cerdo, atún en agua (lata), muslo de pollo, tilapia |
| Proteínas vegetales | Lentejas, frijoles negros, tofu | Garbanzos, fríjol rojo |
| Lácteos | Leche entera, yogur griego | Queso fresco (campesino), queso mozzarella |
| Cereales y granos | Arroz blanco, avena | Pasta (espagueti), pan tajado integral, harina de maíz (arepa), quinua |
| Verduras | Brócoli, espinaca | Tomate, cebolla, zanahoria, pimentón |
| Tubérculos | Batata | Papa, plátano, yuca |
| Frutas | — | Banano, mango, naranja, aguacate |
| Grasas, aceites y frutos secos | Aceite de oliva | Aceite vegetal, maní |

### Recetas

- Pasar de 23 a unas 48 recetas de muestra en `seed_recipes.py`, cargadas con `import_recipes.py`.
- Cada ingrediente nuevo aparece en al menos dos recetas.
- Repartidas entre desayuno, almuerzo y cena, con platos reconocibles en Colombia donde salga natural.
- Cantidades en gramos de ingrediente crudo, como las actuales.
- Variedad pensada para las exclusiones: debe haber recetas suficientes sin proteína animal, sin lácteos y sin cereales.

### Traducciones y categorías

Cada ingrediente nuevo necesita `name_es`, `purchase_unit_label_en` y `category`; cada receta nueva, `name_en`. `set_translations.py` avisa de los nombres que no encuentra; debe terminar sin avisos.

### Criterios de aceptación

1. Unos 40 ingredientes, todos con nutrientes, precio, categoría y nombre en español. Los que no se pudieron completar quedan reportados, no a medias.
2. Unas 48 recetas de muestra, todas con costo no nulo en `recipe_totals` (una receta con un ingrediente sin precio queda fuera de los planes).
3. Los 40 ingredientes tienen `retailer`, `retailer_sku_id`, `retailer_seller_id` y `price_updated_at`, y su precio y etiqueta de compra coinciden con lo que devuelve Olímpica para ese producto. Queda dicho si el precio es el de la simulación para Medellín o el de catálogo.
4. **Tiempo de generación:** medir cuánto tarda `POST /plans` (3 y 7 días, objetivos típicos) con el catálogo nuevo y reportarlo. Con 23 recetas el solver llegó a colgarse antes de fijar `mip_gap` y `time_limit`; cada petición hace 4 resoluciones de hasta 15 s. Si pasa de unos 10 s, reportarlo antes de cambiar parámetros del solver.
5. **Exclusiones:** para cada categoría, apagarla completa y generar un plan de 3 días con objetivos típicos. Reportar cuáles dan plan y cuáles no. Que alguna no lo dé no bloquea la entrega, pero debe quedar dicho.
6. Los tests de backend y frontend siguen pasando.

---

## Entrega 3: enlace al carrito en la tienda

### Qué hace

En la lista de compras, un botón "Abrir carrito en Olímpica" abre en una pestaña nueva el carrito de olimpica.com con los productos y cantidades de la lista. El usuario revisa y paga allá. La app no maneja pagos, no inicia sesión en la tienda y no hace ninguna petición a Olímpica: solo construye una URL.

### Comprobación previa (antes de construir nada)

Que el enlace de carrito de VTEX funcione en Olímpica **no se ha probado**. Antes de escribir código:

1. Con dos o tres de los productos fijados en la Entrega 2, armar a mano `https://www.olimpica.com/checkout/cart/add?sc=<canal>&sku=<itemId>&qty=<n>&seller=<sellerId>&sku=...` y abrirlo en un navegador.
2. Confirmar que el carrito aparece con esos productos y cantidades, y averiguar qué canal de venta (`sc`) corresponde a Medellín (o si la tienda lo resuelve sola al elegir ciudad).
3. Sin iniciar sesión en la tienda ni completar ninguna compra.

Si el enlace no funciona o la tienda exige algo que la app no puede dar, **parar y reportar** en lugar de buscar otro camino.

### Diseño

- **Lógica pura y testeada** en `frontend/src/lib/` (por ejemplo `cartLink.ts`): recibe las filas de la lista de compras y, por ingrediente, su `retailer_sku_id` y `retailer_seller_id`; devuelve la URL y la lista de ingredientes que quedaron fuera.
  - La cantidad de cada producto es `units_to_buy`.
  - Quedan fuera las filas sin `units_to_buy`, con cantidad 0, o cuyo ingrediente no tiene SKU.
  - La dirección base de la tienda y el canal de venta son constantes en un solo sitio.
- **De dónde sale el SKU:** se consulta en `ingredients` por nombre de ingrediente al mostrar la lista, no se guarda dentro del plan. Así los planes ya existentes también sirven. Consecuencia aceptada: si el producto fijado de un ingrediente cambia después de generado el plan, las cantidades de ese plan pueden no corresponder al empaque nuevo.
- **Dónde aparece:** en "Lista de compras" y en el paso de compras de "Hoy". Un solo componente compartido.
- **Lo que ve el usuario:**
  - El botón, que abre pestaña nueva (`target="_blank"` con `rel="noopener noreferrer"`).
  - Si algún ingrediente quedó fuera, cuáles son, para que los agregue a mano.
  - Un texto corto: los precios y la disponibilidad finales son los de la tienda y pueden diferir del total que muestra la app; los precios son los de Medellín.
  - Si ningún ingrediente tiene SKU, no se muestra el botón.
- **Productos vendidos por peso:** la cantidad del enlace son unidades del SKU. La Entrega 2 debe haber fijado productos donde una unidad del SKU equivale a `purchase_unit_size` gramos. Si algún producto no cumple eso, corregir el producto fijado, no compensar en el enlace.
- Sin cambios en el backend ni en la base de datos. Las columnas nuevas de `ingredients` ya son legibles para usuarios autenticados.
- Textos en los dos diccionarios de `messages.ts`.

### Criterios de aceptación

1. Los tests de la construcción del enlace cubren: varias filas, fila sin SKU, fila sin `units_to_buy`, lista vacía y caracteres que haya que escapar.
2. En el navegador: generar un plan, pulsar el botón en las dos pantallas y comprobar que el carrito de Olímpica trae los mismos productos y cantidades que la lista. Reportar cualquier diferencia, producto agotado o producto que la tienda rechace.
3. Un plan generado antes de esta entrega también muestra el botón.
4. Funciona en español e inglés.
5. `npm run test`, `npm run lint` y `npm run build` pasan.

### Límites conocidos

Usar el enlace público de la tienda sin un acuerdo con ella sirve para un MVP local. Un lanzamiento comercial necesita un programa de afiliados o una alianza, y la tienda puede cambiar el formato del enlace sin aviso.

---

## Reglas de trabajo

- **Migraciones:** aplicarlas con `npx supabase migration up`, nunca con `db reset`.
- **Solo local.** `supabase/scripts/.env` debe tener `SUPABASE_DB_URL` comentado; si está activo, los scripts escriben en la nube sin avisar.
- **Ramas:** la Entrega 1 va en `feat/ingredient-exclusions`, creada desde `main`. La Entrega 2 va en `feat/catalog-expansion`, creada desde donde esté la Entrega 1 (necesita la columna `category`). La Entrega 3 va en `feat/cart-link`, creada desde donde esté la Entrega 2 (necesita los SKU). Sin merge a `main` ni push hasta que se pida: `main` despliega el frontend a producción, y allá las migraciones no existen.
- **Documentación al terminar cada entrega:** `especificaciones/03-tasks.md` (tareas y bugs encontrados), `especificaciones/01-specify.md` (módulo nuevo), `CLAUDE.md` y `supabase/README.md` (tabla nueva, y que esta migración se suma a las que solo están en local).

## Fuera de alcance

- Validar precios o existencias contra la tienda desde la app, ubicación por usuario, y cualquier soporte para más de una tienda.
- Subir migraciones o datos a la nube. El proyecto cloud no resuelve por DNS desde el 2026-12-05 (posiblemente pausado) y se atiende aparte.
- Ingredientes "preferidos" o cualquier cambio a la función objetivo.
- Distinguir alergias de gustos, o avisos médicos.
- Avisar al usuario de las recetas que quedan fuera por tener ingredientes sin precio.
- Impedir dos recetas propias con el mismo nombre.
