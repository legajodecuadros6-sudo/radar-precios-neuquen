# HANDOFF — FIX-INCOMPLETE-SYNC-001

> Regla de cierre vigente (`agent_memory/REGLAS_TRABAJO.md`). HANDOFF previo (auditoría integral) archivado en `agent_memory/history/2026-11-28_1954_Antigravity_OpenCode_AUDITORIA.md`.

## Datos del relevo

- **Agente/herramienta:** Antigravity (OpenCode)
- **Modelo realmente utilizado:** DeepSeek V4.1 Flash Free (proveedor `opencode`)
- **Fecha y hora:** 2026-11-28T19:54:13-03:00 (ART) / 2026-11-28T22:54:13Z
- **ID:** FIX-INCOMPLETE-SYNC-001 · **Estado:** COMPLETADO — correcciones verificadas, **commiteadas** (`37f6489`), **pusheadas** a `origin/main` y **desplegadas** en producción con autorización explícita del usuario (2026-11-28).
- **Objetivo recibido:** “Corrección de errores: Solucionar las actualizaciones incompletas.”
- **Repositorio/rama:** `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios`, `main`
- **HEAD local:** `94878f0 chore(prices): actualizar consultas verificadas e historial` (fast-forward a `origin/main`; antes `39e7a25`)

## Diagnóstico confirmado (antes de corregir)

El sync real del 28-11 (18:38Z) terminó con **La Anónima y Yaguar en HTTP 403** y aun así el workflow figuraba exitoso. Causas:

1. `continue-on-error: true` + `report_sync_outcome()` que solo fallaba con `new_prices == 0` ⇒ los errores de fuente quedaban como advertencia.
2. “Presentación contradictoria” descartaba SKUs válidos: 58 en Jumbo, 33 en Carrefour, 68 en Coto, 8 en ChangoMás, 1 en Vital. Causa: abreviaturas (`grm`, `kgm`, `gr`) no parseadas y `unidad/1` tratado como contradicción.
3. Coto llegaba al tope de páginas (4 × 100) en 14 términos ⇒ cobertura recortada.
4. Telegram contaba `partial` como cadena sana y anunciaba “Sincronización Exitosa”.
5. La UI no distinguía por cadena entre vencida, caída o incompleta.

## Correcciones aplicadas (commit `37f6489`, ya en remoto y producción)

### 1. Semántica de resultado del sync — `scripts/scrapers/sync_verified_prices.py`
- `report_sync_outcome()` ahora evalúa lo que la app puede mostrar:
  - **exit 1 (error):** sin precios nuevos, alguna fuente en `error` o alguna cadena intentada **sin precios vigentes** (72 h; Makro 168 h) según `observation_is_usable()` (mismas condiciones mínimas que `priceIsUsable`).
  - **exit 2 (parcial):** se recolectaron precios pero alguna fuente reportó fallos de recolección.
  - **exit 0:** todas las fuentes intentadas completas y con precios vigentes.
- El resumen de GitHub (`$GITHUB_STEP_SUMMARY`) y el JSON de salida incluyen `sync_status`, `degraded_sources`, `stale_sources` y `fresh_prices`.
- `main()` devuelve el código real (`SystemExit(code)`), no siempre 1.

### 2. Reconciliación de identidad y presentación
- Nueva `parse_size()` única para Coto/Jumbo/Carrefour: reconoce `kgm`, `kgrs`, `grm`, `grms`, `gramos`, `lts`, `ltrs`, `litros`, `cc`, `cm3`, etc.
- Nueva `reconcile_products()`: si una de las dos presentaciones es desconocida (`unidad/1`), se conserva la conocida y **se acepta el precio**; solo se rechaza cuando ambas son conocidas y distintas (p. ej. EAN `7790272000831` declarado 120 cc y 126 cc: se rechaza, no se inventa).
- Los descartes por identidad se guardan en `sources[chain].warnings` y **ya no** convierten la fuente en `partial`.
- `price_per_unit` y `unit_label` se recalculan con la presentación finalmente adoptada.

### 3. Cobertura Coto
- `collect_coto(..., pages=20)` (antes 4). Sonda real: `aceite` 837 resultados y `leche` 1.167 sin tope; antes ambos quedaban recortados a 400.

### 4. Workflow — `.github/workflows/sync-prices.yml`
- Paso final: `if: steps.sync.outcome != 'success'` (antes `== 'failure'`), con mensaje que distingue fuentes caídas, incompletas o sin precios vigentes. Se mantiene `continue-on-error: true` para **no perder** el commit de datos ni la notificación.

### 5. Telegram — `scripts/notify_telegram.py`
- Calcula precios vigentes reales por cadena (mismas reglas de usabilidad).
- Encabezado honesto: “Atención: N con error o sin precios vigentes · M con avisos” / “Sincronización incompleta” / “Sincronización completa”.
- Marca `⛔ sin precios vigentes` y muestra avisos de identidad.

### 6. UI — `src/components/CoveragePanel.tsx`
- Por cadena: tono ámbar si está vencida o con error, “Sin precios vigentes · N cotizaciones vencidas”, último éxito de la fuente, detalle del error y avisos de identidad.

### 7. Pruebas — `tests/test_sync_outcome.py`
- Nuevos casos: fuente caída con precios nuevos ⇒ error; cadena sin precios vigentes ⇒ error; `partial` ⇒ código 2; abreviaturas locales; presentación desconocida no descarta; contradicción real se rechaza; avisos de identidad no marcan `partial`.

## Verificación ejecutada

- `python3 -m unittest discover -s tests -p 'test_*.py'` → **60 OK**.
- `node --test tests/*.test.cjs` → **35 pass, 0 fail**.
- `npx tsc --noEmit` → **OK**.
- `npm run build` → **OK** (bundle `dist/assets/index-*.js` 1,52 MB; el catálogo va por `public/data/`, no en el bundle).
- Sondas reales de solo lectura:
  - Carrefour (`arroz`, `postre`, `condimento`, `cereal`, `aceite`): rechazos por identidad **8 → 1**.
  - Coto (`aceite`): rechazos **37 → 4**; sin topes de página con 20 páginas.
  - Clasificación sobre el catálogo actual: `sync_status=error` por La Anónima/Yaguar 403 (correcto; antes era silencioso).
- `python3 scripts/notify_telegram.py` (sin secretos) → encabezado “2 con error · 5 con avisos”.

## Estado del proyecto tras la sesión

- Catálogo local = `origin/main`: **12.872 productos / 13.912 observaciones**, `last_attempt 2026-11-28T18:38:34Z`.
- Fuentes: Coope ok (797) · Makro ok (36) · Coto partial (7.211; 82 avisos, se corrigen con este cambio) · ChangoMás partial (189) · Vital partial (92) · Jumbo partial (338) · Carrefour partial (465) · **La Anónima error 403** (último éxito 27-11) · **Yaguar error 403** (último éxito 26-11).
- Commit local y remoto: `37f6489 fix(sync): no informar éxito con fuentes caídas o sin precios vigentes`. `git ls-remote origin refs/heads/main` confirma el mismo SHA.
- Deploy manual a Vercel: `dpl_4ENumVGHWNn3HawwAKHmQwL7NLCU`, estado **READY**, URL producción `https://radar-precios-neuquen.vercel.app`.
- Verificación pública (HTTP 200): `/data/live-prices.json` con 12.872 productos / 13.912 observaciones y `last_attempt 2026-11-28T18:38:34Z`; bundle `/assets/index-CWBzncdk.js` contiene los textos nuevos (“Sin precios vigentes”, “Último éxito de la fuente”, avisos).
- Último run de Actions consultado: `46176938141` (18:38Z, **success**, ejecutado con el código anterior). El workflow solo dispara por cron (`0 11 * * *`) o `workflow_dispatch`, por lo que el push **no** generó run nuevo.

## Pendiente / bloqueado

1. **Primera ejecución con el fix**: cron del 29-11 a las 11:00 UTC (08:00 ART) o `workflow_dispatch` manual. Debe quedar **rojo** con error por La Anónima/Yaguar 403 y el resumen debe mostrar `sync_status=error`. No se disparó automáticamente con el push.
2. **La Anónima / Yaguar 403**: no se resuelve con código; requiere proxy residencial argentino o runner self-hosted (H3). Hasta entonces el workflow fallará con razón y Telegram lo informará.
3. H2 (Coto con descuentos legacy ocultos por `priceIsUsable`): 64 observaciones históricas; el colector actual ya no emite descuentos. Sin acción.
4. Supabase estancado (D20/D24 pendiente), n8n sin despublicar, bundle histórico.

## Credenciales (presencia, sin exponer valores)

- `git remote`: `https://github.com/legajodecuadros6-sudo/radar-precios-neuquen.git`
- `gh` no instalado en `PATH`, pero existe un binario local en `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /.tools/gh` configurado como helper de credenciales de Git en `~/.gitconfig`. Permitió push y consulta de runs sin exponer el token.
- `GITHUB_TOKEN` / `VERCEL_TOKEN` ausentes como variables. Vercel CLI 65.12.0 autenticada desde `/home/rodrigo/.local/share/com.vercel.cli/auth.json` (usuario `legajodecuadros6-sudo`). No se imprimieron valores.

## Próximo paso exacto

Verificar el primer run con el código corregido (cron 29-11 11:00 UTC o `workflow_dispatch`): el resumen debe mostrar `sync_status=error` por La Anónima/Yaguar, el workflow debe fallar y Telegram debe anunciar “Atención: 2 cadena(s) con error”. Después, abordar la etapa 3 (proxy residencial/runner self-hosted) para recuperar esas dos fuentes.

## Restricciones respetadas

- No se modificaron precios, EAN, fechas ni históricos.
- No se borraron productos ni sucursales.
- No se tocó Supabase, n8n ni Render. Vercel solo se tocó para el deploy autorizado.
- No se ejecutó el sync real ni se alteró el catálogo.
- Commit, push y deploy ejecutados **solo tras autorización explícita**.
