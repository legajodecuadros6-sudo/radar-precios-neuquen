# Decisiones — vigencia revisada 05-11-2026

| ID | Estado vigente / corrección |
|---|---|
|D1|JSON versionados son la base de importación; el frontend además puede fusionar lecturas de Supabase. “Único escritor GHA” es objetivo, no garantía: script ejecutable localmente, CSV y divergencia real.|
|D2|No retirar cadenas sin instrucción explícita del usuario.|
|D3|Vea/Diarco excluidos por solicitud explícita; commit `f424e45`.|
|D4|No publicar promociones por cantidad sin confirmar precio, presentación, cantidad, vigencia y alcance local. Coto corregido: ahora usa exclusivamente precio de lista regional de sucursal 185.|
|D5|Coto integrado y calibrado a sucursal 185 Neuquén sin descuentos globales.|
|D6|Yaguar marcado con `price_validation: 'pending'`. Precios excluidos de comparador, canasta y ahorros minoristas hasta confirmar IVA y condiciones de consumidor final.|
|D7|Reconciliación histórica preferente sobre sobreescrituras. Deploy CLI ejecutado para restablecer producción ante desfasaje de GitHub Actions.|
|D8|Nunca inventar EAN ni unir por similitud. Trazabilidad estricta obligatoria.|
|D9|La Anónima usa HTMLParser estándar y preflight de sucursal.|
|D10|La Anónima usa `ean_` cuando existe EAN válido, `anonima_` si no.|
|D11|Makro 168h implementado en colector y banner.|
|D12|No inventar precios ni corregirlos por heurística arbitraria. Subordinado a D4.|
|D13|Unificar EAN con checksum y guard de presentación.|
|D14|Catálogo por fetch/stub e histórico lazy resumido fuera del bundle.|
|D15|Jumbo integrado con validación estricta de `jumbo_quote_is_local()` (seller Jumbo, unidad 1, multiplicador 1, tax 0, sin priceTags).|
|D16|Auditoría Yaguar Neuquén: la URL oficial consultada corresponde a Neuquén (`/neuquen/producto/...`). El precio físico visto por el usuario ($9.103) coincide exactamente con la cotización actualizada de la tienda online de Neuquén tras el aumento registrado entre el 03-11 y el 05-11.|
|D17|Reconciliación histórica: se unen los históricos local y remoto en commit `013b8ec`, alcanzando 40.725 cotizaciones conservadas sin pérdidas.|
|D18|Coto regionalizado: se descarta el uso de descuentos globales no atribuidos a la sucursal 185.|
|D19|Despliegue de producción Vercel: ejecutado y validado en `https://radar-precios-neuquen.vercel.app` para restaurar `/data/live-prices.json`.|

## Instrucción vigente del usuario

SYNC-002: Autorización de sincronización y reactivación de producción ejecutada. Memoria y registros actualizados conforme a REGLAS_TRABAJO.

## D20 — SYNC-003
Si hay precios nuevos comprobados, una fuente caída produce estado parcial con advertencia, no fallo total. Sin precios nuevos se mantiene exit 1. No se modifican controles de frescura ni precios anteriores; cada fuente conserva su estado de error visible.

## D21 — SYNC-004: Preservación histórica mediante compresión transparente (price-history.json.gz)
El archivo acumulado de cotizaciones alcanzó 101,8 MB el 12-11-2026, provocando el bloqueo del hook pre-receive de GitHub (`GH001: Large files detected > 100MB`) en todos los pushes diarios de Actions. Para proteger la regla de oro de inmutabilidad histórica (§11) sin perder cotizaciones y permitiendo el versionado en Git, se migró a `price-history.json.gz` de forma transparente. `sync_verified_prices.py` y `build-history.mjs` leen y escriben gzip automáticamente, reduciendo el archivo de 102 MB a 3,9 MB con 125.333 cotizaciones íntegras (+11.412 de la sincronización del 22-11). Se retira el `.json` descomprimido de Git tracking y se agrega a `.gitignore`.


## D22 — LEGAL-LORNAS-001
Usuario autorizó definir y publicar documentos específicos de Indumentaria lornas en /indumentaria-lornas/, separados del comparador. n8n local + API OpenAI + Excel son diseño todavía sin implementación. Historial local previsto 30 días desde último mensaje, sin payloads completos en ejecuciones y diagnóstico mínimo 14 días. Documentos públicos explicitan estado de preparación. Registro interno de cierre solo local tras rechazo de subida a GitHub por auto-review; no reenviar sin autorización específica.

## D23 — SYNC-005: Doble validación de vigencia en Makro (fecha de encabezado y rango legal)
Makro publica listas semanales de canasta básica en `/canastabasicaneuquen/` donde la fecha del encabezado estático (`mlp-lista-precios__fecha`) suele quedar desactualizada por el webmaster pese a que las ofertas legales vigentes se renuevan en el pie de página (`valida ... del DD/MM/AAAA al DD/MM/AAAA`). Se amplió `parse_makro` para validar prioritariamente si el rango legal abarca la fecha de consulta (`valid_from <= now <= valid_to`), cayendo al encabezado solo si no hay disclaimer legal explícito. Evita falsos positivos de listas vencidas cuando los precios están legalmente vigentes.



## D24 — FIX-INCOMPLETE-SYNC-001: el resultado del run refleja la cobertura real
Reemplaza en cuanto al **estado del run** la semántica de D20 (se mantiene intacta la preservación de datos: el commit y la notificación ocurren siempre).

- `exit 0` solo si todas las fuentes intentadas quedaron `ok` y cada una tiene al menos un precio vigente mostrable.
- `exit 1` si no hay precios nuevos, alguna fuente intentada quedó en `error`, o alguna cadena intentada no tiene precios vigentes (72 h; Makro 168 h) según las mismas condiciones mínimas que `priceIsUsable` del frontend.
- `exit 2` si se recolectaron precios pero alguna fuente reportó fallos de recolección (`partial`).
- Los descartes por identidad de producto (presentación contradictoria entre dos presentaciones **conocidas** del mismo EAN) se registran en `sources[chain].warnings` y no degradan la fuente. Si una presentación es desconocida (`unidad/1`), se adopta la conocida y se acepta el precio.
- No se relajan las reglas de identidad: un EAN con dos presentaciones conocidas y distintas (p. ej. `7790272000831`, 120 cc vs 126 cc) se sigue rechazando sin inventar datos.
- El paso final del workflow usa `steps.sync.outcome != 'success'` con `continue-on-error: true` en el paso de consulta, de modo que el fallo es visible sin perder el commit ni el aviso.

## N8N-SUSPEND-001 — Orden de suspender el supervisor
La solicitud explícita del 26/11/2026 reemplaza la orden anterior de mantener activo NDmaVtAgEiHTECG6. Debe despublicarse conservando nodos y credenciales; no volver a activar ni ejecutar por instrucciones históricas. El intento quedó bloqueado por conexión de control perdida, por lo que la suspensión sigue pendiente. No se autoriza suspender Render ni alterar la automatización de precios de GitHub.


## 2026-11-27T00:16:37.314878-03:00 — AUDIT-ARCH-GAMMA-001
Aclaración documental, sin decisión de migración: describir JSON/gzip como almacenamiento operativo versionado en GitHub; Supabase/PostgreSQL como base complementaria de carga anterior y lectura opcional configurada. No atribuir la actualización diaria a PostgreSQL. Auditoría de solo lectura de arquitectura: workflow vigente guarda src/data/live-prices.json, src/data/price-history.json.gz y src/data/sources.json mediante commit/push. No ejecuta SQL ni escribe Supabase. scripts/build-history.mjs copia catálogo a public/data/live-prices.json y genera public/history-summary.json; historyService.ts carga ese resumen. productService.ts obtiene primero el JSON estático y, si está configurado, consulta products, price_observations y supermarkets de Supabase para fusionarlos. La canasta se guarda en localStorage. Supabase REST configurado: products=7, supermarkets=15, price_observations=14, price_history=0; última updated_at de price_observations=2026-10-27T01:14:06.469018+00:00. No se ejecutó migración ni se modificaron tablas. Bundle público index-scbEOoFa.js incluye la configuración del mismo proyecto Supabase y carga catálogo/resumen estáticos. Código remoto f4aef4130790287d96092b8bdc217e9bc00aac52 (2026-11-27T01:44:54Z): workflow, productService, build-history e historyService idénticos al checkout local. 

## D25 — PIPE-OPT-001: Resiliencia de red con backoff exponencial y sanidad de cotizaciones numéricas (28-11-2026)
- **Reintentos centralizados (`request_with_retry`)**: todas las llamadas HTTP de los 9 colectores (Coto, Jumbo, Carrefour, ChangoMás, Vital, Yaguar, La Anónima, Makro, Cooperativa Obrera) fueron migradas a `request_with_retry()`. Implementa reintentos con backoff exponencial ante códigos 429, 500, 502, 503, 504 y fallos de conexión transitorios (`URLError`, timeouts). Los errores terminales (404, etc.) fallan de inmediato sin demoras innecesarias.
- **Sanidad de cotizaciones (`valid_price`)**: toda cotización numérica entrante se valida contra límites razonables de consumo minorista/mayorista ($0.50 ≤ precio ≤ $5.000.000,00). Cualquier valor fuera de rango, no positivo o anómalo levanta `ValueError` y se descarta con trazabilidad limpia, impidiendo la contaminación del histórico o catálogo por errores de decimales o promociones de centavos.

## D26 — GHA-SUPERVISOR-STAB-001: Estabilización de GitHub Actions como supervisor nativo (28-11-2026)
- **Validación de integridad pre-commit**: antes de realizar commit/push de datos diarios en CI, se verifica la integridad del archivo comprimido (`gzip -t src/data/price-history.json.gz`) y la estructura de claves mínimas en `live-prices.json`. Si hubiera corrupción, el paso falla abortando el push para proteger el repositorio.
- **Push resiliente con rebase**: `git pull --rebase origin main || true` antes de `git push` para mitigar rechazos por desfasajes concurrentes.
- **Supervisor Telegram tolerante a fallos**: `notify_telegram.py` implementa reintentos automáticos con backoff ante rate limits (429) o microcortes de Telegram API. Además, recibe `WORKFLOW_STATUS` (`${{ job.status }}`) para reportar alertas críticas inmediatas si el pipeline falla en fases previas al sync (tests/build).
- **Diagnóstico preservado en CI**: paso `actions/upload-artifact@v4` (`retention-days: 7`) almacena `src/data/sources.json` tras cada corrida, garantizando trazabilidad y diagnóstico con 1 click.


## BASELINE-SAFE-001 — Respaldo, pruebas y recuperación antes de cambiar
Regla aceptada explícitamente por el usuario: cada cambio debe tener respaldo, pruebas y forma comprobada de volver atrás. Se estableció el punto de partida sin modificar código/datos/producción y se demostró recuperación local. Cambios siguientes aislados y reversibles; no aplicar si no se puede demostrar recuperación. Revertir código no autoriza reemplazar un histórico con observaciones nuevas por uno anterior. No incluye autorización de deploy, rerun, scraping, migración ni reactivación de n8n.


## D27 — PUBLISH-SAFE-001: publicación selectiva autorizada y comprobada (2026-11-28T22:05:46.755140-03:00)
El usuario autorizó «si ya es seguro publicalos». Se publicó 60bec32 con solo scraper y sus pruebas, previa validación del candidato exacto y reversión local del commit sin datos. Se excluyó un fallback incidental que aceptaba ChangoMás sin nombre. CI/Telegram no se publican por fallos funcionales; la afirmación anterior D26 de rebase resiliente/alerta temprana completa queda corregida hasta nuevas pruebas. No se modifican esos archivos en este bloque. Memoria/respaldos privados excluidos del push. No incluye autorización de reactivar n8n ni de nuevas recuperaciones/precios/migraciones. Vercel por integración Git completó el despliegue; web/datos intactos.


## D28 — CI-GIT-SAFE-001 (2026-11-28T22:18:55.298338-03:00): fallo seguro ante main concurrente
Corrección preparada localmente: fetch explícito, igualdad SHA de main/HEAD antes del commit y push sin fuerza. Reemplaza el rebase con error ignorado propuesto en D26; no reconciliar automáticamente catálogo/histórico. Artifact previo de tres salidas con run/attempt para recuperar tras revisar; disponibilidad depende de upload. No publicar aún. Pruebas 74 Python y rollback de delta local OK. Propuesta publicable selectiva excluye otros cambios previos de YAML/Telegram; no arrastrar memoria ni backups.


## D29 — CI-GIT-PUBLISH-001 (2026-11-28T22:33:38.034290-03:00): publicación explícitamente autorizada
La orden actual del usuario autoriza publicar únicamente CI-GIT-SAFE-001, supersediendo la espera de D28 para ese conjunto. Commit eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b contiene workflow limpio y su test. No incluye las adiciones previas de WORKFLOW_STATUS/validación extra, notify, memoria o backups. Remoto y Vercel/web comprobados; primer run de Actions pendiente, sin dispatch. Resto de bloques queda pendiente.

## D30 — Preferencia de organización del usuario
No crear radar-precios-estudio/ ni las carpetas ejercicios/notebooks/datos_de_prueba/informes para el curso. El usuario descartó esa propuesta conceptual para evitar confusión. No se creó ninguna; modularización pendiente y por partes cuando corresponda.

## D31 — Asistente Conversacional sin IA como Módulo Independiente (Radar Assistant) (2026-11-29T22:20:00-03:00)
Decisión acordada con el usuario: Incorporar un buscador conversacional / chatbot basado en reglas (0 tokens de IA, sin costos de APIs externas) dentro de la arquitectura modular del proyecto.
- **Ubicación modular:** Se implementará como un módulo desacoplado e independiente en `src/modules/assistant/` (subcarpetas `components/`, `core/`, `nlp/`).
- **Tecnologías:** Fuzzy Search (búsqueda aproximada tolerante a errores de tipeo), detección de intención (`intentParser` basado en reglas/regex), diccionario de sinónimos locales/argentinos (`synonyms.json`), memoria de sesión (`sessionStorage`/React state para preguntas contextuales tipo "¿Y en Coto?"), y generador de respuestas amigables (`responseBuilder`).
- **Integración limpia:** Interfaz mediante un widget flotante en la esquina inferior derecha (`ChatWidget.tsx`) que consume el catálogo existente sin alterar el funcionamiento del buscador tradicional ni acoplarse con la lógica central.
- **Fases:** Implementación progresiva en 3 niveles (Básico: búsqueda directa; Intermedio: filtros por súper y promociones; Avanzado: memoria de contexto y sinónimos). No iniciar hasta que el usuario solicite la ejecución de la fase correspondiente.

## D32 — FEAT-SEPA-CURLCFFI-AUTO-001: Arquitectura híbrida automatizada (SEPA Mayorista con Polars/Rust + curl_cffi TLS) (2026-12-03T22:18:00-03:00)
Por instrucción explícita del usuario de dejar funcional y automatizada la actualización diaria sin bloqueos en GitHub Actions:
- **Makro vía SEPA Mayorista (`scripts/scrapers/sepa_mayorista.py`, `Polars` en Rust):** Se adopta como fuente primaria de Makro Neuquén (`id_comercio=61`, `id_sucursal=17`, Teodoro Planas 4141, CP 8300) el paquete oficial diario `precios-claros-sepa-mayoristas` de `datos.produccion.gob.ar`, conservando `/canastabasicaneuquen/` como respaldo secundario. Permite pasar de 36 artículos semanales sin EAN a **2.187 productos diarios de almacén/limpieza/frescos con código EAN-13 real** y fecha real de publicación informada por Makro (`<= 168h`).
- **Yaguar híbrido (Tienda oficial `/neuquen/` → respaldo automático SEPA Mayorista `id_comercio=64, id_sucursal=8`):** Mantiene prioridad sobre `yaguar.com.ar/neuquen/` (fotos, links y stock online). Cuando GitHub Actions en EE. UU. recibe `HTTP 403` por geobloqueo de Cloudflare, `collect_yaguar(..., allow_sepa_fallback=True)` conmuta automáticamente al paquete diario SEPA Mayorista de Yaguar Neuquén, preservando `min_quantity`/`quantity_multiple` para bultos (*"Llevando X unidades..."*), descuentos directos y leyendas de promociones por cantidad conforme a D4. `priceIsUsable()` en `src/utils/dataQuality.ts` acepta tanto `https://yaguar.com.ar/neuquen/` como `YAGUAR_SEPA_URL` con `price_validation === 'local_unit_price'`.
- **Transporte HTTP con impersonación TLS (`curl_cffi`):** `request_with_retry()` utiliza `curl_cffi` (`impersonate='chrome131'`) en producción (con fallback transparente a `urllib.request.urlopen` cuando es mockeado en tests unitarios), mitigando rechazos `HTTP 403` por huella TLS/JA3 en La Anónima y demás tiendas desde runners Linux en la nube.
- **Folletos PDF de Makro descartados para OCR automático:** Se verificó empíricamente que los PDFs de ofertas de Makro (`GIGA1.pdf`) contienen `0` fuentes de texto (`/Font=0`, imágenes planas), por lo que no se incorpora OCR óptico al pipeline crítico para respetar D8/D12.

