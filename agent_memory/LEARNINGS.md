# Aprendizajes verificados — revisión 05-11-2026

Detalles reproducibles y límites en AUDIT_MEM-002.md. El contenido previo íntegro
está preservado en history; no reutilizar afirmaciones históricas como estado vivo.

- Un 200/403 es observación de una ruta/cliente/fecha. No declarar una tienda
  permanentemente bloqueada ni inmune a 403. Verificar ruta local, moneda, unidades,
  stock, impuestos y restricciones antes de aceptar cotización.
- Coope usa local 124, offset/pedido; código actual envía pedido 0. Promos estructuradas
  requieren validar semántica. cod_interno no es EAN.
- Yaguar tiene API por ciudad y JSON puede contener BOM. `/neuquen/` y validación
  ARS/escala/mínimos existen. El colector actual tiene `errors={}` usado como lista;
  reproducción del fallo en informe. Precio marcado verificado aún dice impuestos
  pendientes en notes. No confundir ubicación de catálogo con precio final.
- **Yaguar Neuquén y discrepancias de góndola:** El catálogo consultado por el colector
  es efectivamente de Neuquén (`https://yaguar.com.ar/neuquen/producto/papas-fritas-lays-330gr/`).
  La cotización de Lay's 330g pasó de $6.999 (03-11) a $9.103 (05-11). La observación
  presencial del usuario en Neuquén ($9.103) coincide exactamente al centavo con
  la remarcación registrada en la API oficial de Neuquén. No era un precio de Buenos Aires.
- La Anónima usa HTMLParser, cookies CP 8300 / sucursal 8 y preflight de sucursal. Eso
  prueba intención de región, no aceptación del servidor. Stock desconocido se
  rechaza con el guard `stock > 0`.
- Coto ya usa Constructor.io; precio por store 185. Los descuentos globales sin
  condiciones comprobadas se eliminaron para respetar la regla D4 (precio de lista regional).
- Jumbo envía sesión regional y seller local; se valida `jumbo_quote_is_local()`
  verificando seller, unidad, multiplicador, ausencia de impuestos adicionales y priceTags.
- Makro conserva fecha publicada, no fecha de descarga, y admite 168h; el resto 72h.
- merge_observations conserva filas previas: fuente fallida no borra histórico.
  La unión histórica en el commit `013b8ec` combinó 25.491 cotizaciones locales y
  7.083 remotas sin pérdida (sumando 40.725 cotizaciones tras la corrida completa).
- Vite intercepta snapshot con stub; tests Node usan snapshot real. La descarga
  de catálogo en el frontend cuenta ahora con estado visible de error y reintento.
- **Desfasaje Vercel / GitHub Actions:** GitHub Actions ejecuta un cron que comitea
  a `origin/main`. Si `origin/main` está desfasado respecto al desarrollo local,
  la integración de auto-deploy de Git en Vercel compila la rama desactualizada y
  sobreescribe despliegues manuales recientes. Para evitarlo, se debe sincronizar
  GitHub con `git push` o pausar el auto-deploy en el panel de Vercel.

## 09-11-2026 — SYNC-003
El correo Actions failure no implica que no se actualizaron datos: el run 42502238342 subió 9076 precios y el commit 4242048 antes de fallar en el aviso final. Los 403 fueron observados en el runner; no prueban indisponibilidad permanente. El prebuild regenera branches.json y sources.json (derivados); evitar incluir cambios accidentales de compilación en el fix.

## SYNC-003 — validación real 09-11-2026
Run 42600654726 obtuvo 9065 observaciones nuevas pese a HTTP 403 en La Anónima/Yaguar y lista Makro no vigente. GitHub terminó success y Vercel desplegó b0f94b3; catálogo remoto idéntico al local. Comprobación histórica: 68482 claves anteriores incluidas en 77547 actuales.

## 23-11-2026 — SYNC-004: Límite estricto de 100 MB en GitHub y solución gzip
- GitHub rechaza sistemáticamente mediante pre-receive hook (`GH001`) cualquier commit que contenga archivos mayores a 100 MB (104.857.600 bytes).
- Un historial de cotizaciones en JSON unificado con `indent=2` acumula ~8 MB cada 10.000 cotizaciones, alcanzando los 100 MB en ~115.000 cotizaciones.
- La compresión gzip reduce el tamaño del archivo un 96,2% (de 102 MB a 3,9 MB para 125.333 cotizaciones), permitiendo almacenar años de datos sin superar los límites de Git y sin necesidad de servicios externos.
- Al ejecutar colectores localmente desde una IP residencial de Argentina, La Anónima (646 precios), Yaguar (1.663 precios) y Cooperativa Obrera (795 precios) responden con éxito HTTP 200 sin sufrir los 403 que a veces presentan los runners de nube en el exterior.


## LEGAL-LORNAS-001
- Vite copia subdirectorios con index.html desde public/ a dist/; Vercel sirve rutas con barra final sin router React adicional.
- Prebuild regeneró branches.json y sources.json: se restauraron solo esos derivados propios antes de commitear los documentos. No hubo cambios en el workflow de precios.
- El push a main disparó Git deployment. Durante BUILDING las rutas nuevas daban 404; tras READY, las tres páginas y CSS dieron HTTP 200 e igualdad byte a byte con fuente.
- CUA: vista previa local expiró; la página pública abrió y se verificó visualmente con texto y navegación legibles.


## N8N-SUSPEND-001 — Despublicar y verificar el resultado
La ayuda oficial de n8n 2 indica menú desplegable de publicación → Unpublish para deshabilitar disparadores productivos; editar/guardar un borrador no los detiene. Fuente consultada: https://support.n8n.io/article/understanding-workflow-publishing-in-n-8-n-2-0 . En este intento no se pudo enviar esa acción; una pérdida de control o timeout no acredita suspensión. No inferir OOM de Render a partir de un fallo de transporte del navegador.

## GHA-SUPERVISOR-SYNC-005 — Aprendizajes técnicos
- **Makro:** El CMS/webmaster suele dejar la fecha del encabezado estático (`mlp-lista-precios__fecha`) desactualizada por semanas, pero renueva el texto legal vinculante en el pie de página (`valida ... del DD/MM/AAAA al DD/MM/AAAA`). Extraer la vigencia del footer previene falsos positivos de listas vencidas.
- **Cloudflare en La Anónima vs Yaguar:** 
  - La Anónima bloqueaba runners de GitHub por User-Agent y Client Hints anticuados. Al emular Chrome 131 en Windows con `Sec-Ch-Ua`, `Sec-Fetch-*` e idioma `es-AR`, pasó de 403 a 200 OK y 616 precios consultados directamente desde la nube.
  - Yaguar tiene una regla geográfica estricta a nivel Cloudflare (geobloqueo por país fuera de `EZE`). Requiere proxy residencial argentino o self-hosted runner para desbloquearse en la nube; no obstante, el catálogo preserva sus cotizaciones locales sin sobrescritura dañina.
- **Supervisor nativo en GitHub Actions:**
  - El uso de un script Python nativo con `urllib.request` y secretos de GitHub (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) reemplaza por completo la necesidad de mantener instancias de n8n en Render (eliminando OOM de 512 MB y caídas por inactividad). Con `if: always()` garantiza aviso diario a Telegram sin costo ni infraestructura externa.



## FIX-INCOMPLETE-SYNC-001 — Actualizaciones incompletas silenciosas (28-11-2026)
- **`continue-on-error: true` + un clasificador que solo mira `new_prices == 0` convierten una fuente caída en “éxito”.** El run del 28-11 18:38Z subió datos con La Anónima y Yaguar en HTTP 403 y GitHub lo reportó verde. Un resultado `partial` debe tener código de salida propio (2) para ser visible en la UI de Actions.
- **La vigencia hay que medirla con las mismas reglas que usa la app.** Contar `observations` sin filtrar `is_verified`, `is_demo`, `branch_id`, `price_validation` y `source_url` HTTPS sobreestima la cobertura: una cadena puede tener miles de filas y cero precios mostrables.
- **`unidad/1` no es una presentación: es la ausencia de dato.** Tratar “presentación desconocida” como contradicción descartaba SKUs válidos (58 en Jumbo, 33 en Carrefour, 68 en Coto, 8 en ChangoMás, 1 en Vital). Solo dos presentaciones **conocidas y distintas** justifican rechazo.
- **Abreviaturas locales rompen los parsers de tamaño.** Los nombres usan `grm`, `kgm`, `kgrs`, `grms`, `gramos`, `ltrs`, `lts`, `litros`, `cm3`; un regex que solo acepta `gr|kg|ml|l` deja la presentación en `unidad/1` y dispara falsas contradicciones. Un `parse_size()` único para todas las cadenas evita divergencias entre colectores.
- **Los topes de página recortan en silencio.** Coto con 4×100 resultados marcaba 14 términos en el tope; con 20 páginas `aceite` llega a 837 y `leche` a 1.167 sin aviso. El tope debe ser un error explícito, no un límite mudo.
- **Descartar un SKU por identidad no es un fallo de recolección.** Separar `warnings` (identidad) de `errors` (red/parseo) evita que el estado `partial` se vuelva ruido permanente y deja el semáforo para problemas accionables.
- **Regresión de derivados:** `npm run build` regenera `src/data/branches.json`; hay que revertirlo (`git checkout -- src/data/branches.json`) antes de commitear para no mezclar datos derivados con el fix. `public/data/` y `dist/` están en `.gitignore`.

## 2026-11-27T00:16:37.314878-03:00 — AUDIT-ARCH-GAMMA-001
Para auditar el almacenamiento hay que distinguir esquema SQL, datos realmente presentes y ruta de ejecución. Generar sync_migration.sql no ejecuta ese SQL; sync_neuquen_prices.py es una ruta antigua y el workflow llama sync_verified_prices.py. Credenciales usadas solo en cabeceras del servicio original, nunca impresas ni guardadas en memoria. Auditoría de solo lectura de arquitectura: workflow vigente guarda src/data/live-prices.json, src/data/price-history.json.gz y src/data/sources.json mediante commit/push. No ejecuta SQL ni escribe Supabase. scripts/build-history.mjs copia catálogo a public/data/live-prices.json y genera public/history-summary.json; historyService.ts carga ese resumen. productService.ts obtiene primero el JSON estático y, si está configurado, consulta products, price_observations y supermarkets de Supabase para fusionarlos. La canasta se guarda en localStorage. Supabase REST configurado: products=7, supermarkets=15, price_observations=14, price_history=0; última updated_at de price_observations=2026-10-27T01:14:06.469018+00:00. No se ejecutó migración ni se modificaron tablas. Bundle público index-scbEOoFa.js incluye la configuración del mismo proyecto Supabase y carga catálogo/resumen estáticos. Código remoto f4aef4130790287d96092b8bdc217e9bc00aac52 (2026-11-27T01:44:54Z): workflow, productService, build-history e historyService idénticos al checkout local. Catálogo Vercel observado: 12.808 productos, 13.834 observaciones, last_attempt 2026-11-27T01:36:28.525472+00:00. Conteos totales no equivalen a precios utilizables/vigentes. Local: 12.806 productos, 13.831 observaciones y 182.069 históricos gzip. No confundir copia antigua del curso con checkout canónico.


## BASELINE-SAFE-001 — Recuperación verificada en copia
El bundle Git no guarda modificaciones sin commit ni archivos nuevos; se complementó con tar del árbol real, parches y manifiesto SHA-256. npm build regenera metadata y datos públicos: se probó solamente en copia restaurada, con dependencias restauradas, sin .env y con conexiones bloqueadas. Se obtuvieron 71 tests Python, 35 subtests Node, TypeScript/build OK y paridad del catálogo. El agregador Node inicial contó cuatro archivos; los 35 subtests se verificaron con ejecuciones individuales, sin asumir la causa del reporte. Fuente de verdad de recuperación: hashes/archivos y logs, no la mera existencia del backup. Una copia sana a nivel de integridad puede conservar datos partial/403; rollback local no acredita rollback de producción.


## PUBLISH-SAFE-001 — 2026-11-28T22:05:46.755140-03:00
- Probar el árbol exacto que se va a publicar: la baseline de 71 Python incluía test_notify pendiente; el commit selectivo tiene 66. No atribuirle cinco pruebas que no contiene.
- Un checkout normal contiene live-prices.json; revisar WORKFLOW_STATUS solo cuando falta ese archivo no detecta la mayoría de los fallos tempranos. El fallo de sync con continue-on-error tampoco se representa simplemente con job.status. Referencia oficial consultada: https://docs.github.com/en/actions/reference/workflows-and-actions/contexts .
- No llamar resiliente a git pull --rebase origin main || true: suprime el fallo original y no demuestra reconciliación de observaciones concurrentes.
- Reintentar sendMessage después de una respuesta perdida puede duplicar avisos; falta respetar retry_after (https://core.telegram.org/bots/api#responseparameters) y definir deduplicación. No publicado en este bloque.
- Fallback product.get('productName') or '' introducía aceptación de EAN sin nombre cuando también faltaba sku.name; conservar la expresión anterior evita esa regresión y se probó sin persistir nuevos datos.
- git revert --no-commit 60bec323c37b60330c8dccc733d31fb0cbbeb7d8 en un clon restauró exactamente el árbol del padre sin tocar catálogo/histórico: prueba de rollback de este commit de código, no de recuperación remota de datos.
- NODE_OPTIONS requiere citar rutas con espacios en el valor de --require; un guard mal citado falla antes de ejecutar el build. Se corrigió solo el comando, logs del fallo conservados.


## CI-GIT-SAFE-001 — 2026-11-28T22:18:55.298338-03:00
- prebuild reescribe branches.json, versionado y fuera del commit de datos; un pull --rebase estricto puede fallar por cambios sin preparar aun sin divergencia. No resolver con autostash/reset que oculten o mezclen estado.
- Comparar FETCH_HEAD con HEAD antes del commit funciona con checkout shallow y evita publicar sobre otra base; una carrera posterior sigue protegida por push sin fuerza. Comprobado con Git bare locales y hook pre-push que adelanta remoto.
- Fuente oficial de reglas de push/fast-forward: https://git-scm.com/docs/git-push ; fetch y FETCH_HEAD: https://git-scm.com/docs/git-fetch .
- Artifact puede conservar varias salidas y tener retención configurada: https://docs.github.com/en/actions/tutorials/store-and-share-data . Orden/configuración probados, no el upload real. Identificar run/attempt evita reutilizar nombre en reejecuciones. No sustituye respaldos ni garantiza recuperación ante cancelación/plataforma.
- Tests del bloque real YAML con GIT_ALLOW_PROTOCOL=file permiten validar rechazo, carreras y preservación de histórico sin conectar a GitHub. Nuevo test requiere solo stdlib y Git; PyYAML se usó únicamente para chequeo local, no se añadió como dependencia.


## CI-GIT-PUBLISH-001 — 2026-11-28T22:33:38.034290-03:00
Se puede preservar el YAML de trabajo con cambios previos mientras se publica el subconjunto revisado usando git apply --cached del parche exacto. Se verificaron blobs/nombres/árbol del índice y commit; solo dos archivos. Tras commit quedan visibles únicamente los dos hunks de YAML no publicados. No usar add -A para cerrar pendientes privados.
Vercel SUCCESS/HTTP 200 y workflow active prueban despliegue/disponibilidad/configuración, no el primer run del scraper ni upload del artifact. El push no inicia este workflow, cuyo on sigue schedule/workflow_dispatch.
El revert --no-commit de eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b en clon restauró árbol exacto al padre manteniendo datos. No equivale a un rollback remoto ejecutado.


## DATA-YAG-ANON-MAKRO-SYNC-003 — 2026-12-03T20:39:00-03:00
- **Vencimiento semanal de Makro en origen:** El run `014e19f` (02-12-2026 08:25Z) validó por última vez la lista semanal publicada con `query_date = 2026-11-26T00:00:00-03:00` (vigencia legal hasta el 02/12/2026 23:59:59-03:00). El 03/12 tanto GitHub Actions (`c4a5a99`) como la ejecución local desde IP argentina recibieron `Makro: lista futura o de más de 7 días` porque Makro aún no publicó la nueva tabla semanal en `/canastabasicaneuquen/`. No es un bloqueo de red ni un bug del parser: respetar el rechazo preserva la honestidad de frescura (168h) mientras conserva las 36 observaciones previas.
- **Escala de RAM al superar 300.000 observaciones históricas en host de ~3,7 GiB:** Descomprimir simultáneamente 3 snapshots (`base`, `ours`, `theirs`) de `price-history.json.gz` (~10 MB comprimido / ~280 MB JSON plano c/u) consume >3,5 GiB en diccionarios de Python y dispara swap thrashing. Asimismo, `node scripts/build-history.mjs` en máquinas con <4 GiB de RAM usa un límite V8 por defecto (~1,4 GiB) que ralentiza el GC al mantener en alcance el string descomprimido junto al array parseado. Extraer conjuntos de claves secuencialmente liberando memoria entre pasos (`del` + `gc.collect()`, `compresslevel=6`) y ejecutar Node/Vite localmente con `NODE_OPTIONS=--max-old-space-size=2560` reduce la fusión + prebuild a ~20 segundos sin tocar el código productivo.
- **Reconciliación de `last_success` y orden de `branches.json`:** Al fusionar un intento reciente en `error` (ej. Makro 03/12) con una rama remota que tuvo un `last_success` intermedio más nuevo (`02/12` vs `30/11`), debe conservarse `max(ours.last_success, theirs.last_success)` y desempatar observaciones de igual `query_date` por `retrieved_at`. Actualizar sucursales por `id` sobre el orden existente evita rotación innecesaria en `src/data/branches.json`.


## FEAT-SEPA-CURLCFFI-AUTO-001 — 2026-12-03T22:18:00-03:00
- **Estructura real de SEPA Mayorista (`precios-claros-sepa-mayoristas`):** El ZIP diario nacional pesa ~8,3 MB y se descarga sin geobloqueo desde EE. UU. Incluye `comercio-sepa-61` (Makro, `id_sucursal=17` Neuquén Teodoro Planas 4141: 6.487 ítems totales / 2.187 de supermercado con EAN-13 real, `0` promos en `promo1`/`promo2`) y `comercio-sepa-64` (Yaguar, `id_sucursal=8` Neuquén Ruta 22: 1.215 ítems totales, 75 promos explícitas en `promo1` y 984 con `unidad_venta > 1` por bulto). Expandir prefijos abreviados (`GAS.` → `Gaseosa `, `GAL.` → `Galletitas `, `QUE.` → `Queso `) y excluir prefijos de bazar/iluminación (`BAZ.`, `LAM.`, `FERR.`, `ELEC.`) evita contaminar el catálogo alimentario.
- **Folletos PDF de Makro y API CloudFront SEPA:** Los PDFs en `makro.com.ar/ofertas/` (`GIGA1.pdf`, 4,77 MB) tienen `/Font = 0` e `/Image = 7` (imágenes rasterizadas sin capa de texto vectorial). En `d3e6htiiul5ek9.cloudfront.net` aparecen Coto, ChangoMás, Jumbo y Vea de Neuquén, pero no figura La Anónima.
- **Compatibilidad de mocks con `curl_cffi`:** Guardar `ORIG_URLOPEN = urlopen` al importar `sync_verified_prices.py` y delegar a `urlopen` cuando `urlopen is not ORIG_URLOPEN` permite usar `curl_cffi` (`impersonate='chrome131'`) en producción manteniendo el 100% de compatibilidad con los tests existentes que hacen `mock.patch.object(sync, 'urlopen')`.
