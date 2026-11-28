# HANDOFF — relevo entre agentes (auditoría integral)

> ⚠️ **Regla de cierre vigente** (`agent_memory/REGLAS_TRABAJO.md`): antes de cerrar la app o entregar el control, verificar que este HANDOFF refleje el estado real y aplique el checklist de 8 puntos. El HANDOFF previo fue archivado en `agent_memory/history/2026-11-28_1932_Antigravity_OpenCode.md`.

## Datos del relevo

- **Agente/herramienta:** Antigravity (OpenCode harness)
- **Modelo realmente utilizado:** nemotron-3.5-super-vl-free (OpenCode)
- **Fecha y hora:** 2026-11-28T19:32:38-03:00 (ART) / 2026-11-28T22:32:38Z
- **Objetivo recibido:** Auditoría integral del Radar de Precios conforme al PROMPT MAESTRO (777 líneas). Solo lectura y diagnóstico. No modificar código, datos, workflows, n8n, Supabase ni producción. Única escritura autorizada: documentación de auditoría (`docs/`) y archivos de memoria (`agent_memory/`). No commits ni push sin autorización.
- **Repositorio y rama auditados:** `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios`, rama `main`
- **Commit analizado (HEAD local):** `39e7a25 feat(scrapers): simular Chrome 131 con client hints en Yaguar y La Anónima`
- **origin/main (remoto):** `f4aef4130790287d96092b8bdc217e9bc00aac52` (DESFASADO respecto al local)

## Trabajo realizado en esta sesión

1. **Lectura del estado previo:** HANDOFF, CURRENT_STATE, TASKS, DECISIONS, LEARNINGS, REGLAS_TRABAJO, AUDIT_MEM-002 y 5 históricos en `agent_memory/history/`.
2. **Inventario del proyecto:** árbol de carpetas completo (450+ archivos excluido `.git`/`node_modules`); lectura de `.github/workflows/sync-prices.yml`, `scripts/scrapers/sync_verified_prices.py` (orquestador completo, 9 colectores), `src/services/productService.ts`, `src/services/historyService.ts`, `src/lib/supabase.ts`, `src/types/index.ts`, `src/data/supermarkets.ts`, `src/data/database.ts`, `src/data/branches.json`, `src/data/sources.json`, `src/utils/dataQuality.ts`, `scripts/build-history.mjs`, `scripts/history-summary.mjs`, `scripts/notify_telegram.py`, `scripts/supabase/schema.sql`, `package.json`, `vite.config.ts`, tests y scrapers individuales legacy.
3. **Inspección de datos reales:** `src/data/live-prices.json` (12.806 productos / 13.831 observaciones, last_attempt 2026-11-27T00:13Z), `src/data/sources.json` (estados de fuentes), `public/history-summary.json`.
4. **Ejecución de pruebas de solo lectura:** `python3 -m unittest discover -s tests -p 'test_*.py'` → 54 OK; `node --test tests/*.test.cjs` → 35 pass, 0 fail.
5. **Documentación de auditoría creada en `docs/`:**
   - `AUDIT_REPORT.md` (informe completo: resumen ejecutivo, arquitectura, inventario, causa raíz, registro de hallazgos H1–H10, estado por supermercado, Data Science, arquitectura modular, tecnologías, hoja de ruta)
   - `PROJECT_STRUCTURE.md` (árbol real de carpetas y archivos)
   - `ARCHITECTURE.md` (diagrama de componentes y conexiones)
   - `DATA_PIPELINE.md` (recolección, limpieza, transformación, validación, carga, clasificación de resultados)
   - `DATA_DICTIONARY.md` (modelo y significado de productos, observaciones, fuentes, sucursales, reglas de integridad)
   - `TECH_STACK.md` (inventario tecnológico con mantener/actualizar/sustituir)
   - `ROADMAP.md` (14 etapas, la 1 completada; etapas 2-14 pendientes de autorización)
6. **Actualización de la memoria de agente:** HANDOFF.md (este archivo), CURRENT_STATE.md y TASKS.md reescritos con el estado verificado el 28-11.

## Causa raíz identificada (problema prioritario del usuario)

GitHub Actions puede reportar `success` aunque existan precios incompletos o vencidos, por cuatro causas confirmadas:
1. `continue-on-error: true` en el paso `sync` del workflow (`.github/workflows/sync-prices.yml:32`): el paso nunca falla el workflow aunque todas las fuentes fallen.
2. `report_sync_outcome()` (`sync_verified_prices.py:1166-1189`) solo devuelve error si `new_prices == 0`; si al menos una cadena entrega precios, el estado es `ok`/`partial` y se notifica como éxito.
3. El paso de aviso (`exit 1`, línea 56-59) solo se dispara si `steps.sync.outcome == 'failure'`, condición que `continue-on-error` impide.
4. Ventana de frescura 72 h (`src/utils/dataQuality.ts:16-29`): los precios de una fuente fallida vencen y desaparecen de la vista sin que el workflow lo señale.
Factor adicional: inconsistencia Coto (descuentos guardados pero rechazados por `priceIsUsable` línea 19).

## Estado actual del proyecto (verificado el 28-11)

- **Catálogo:** 12.806 productos / 13.831 observaciones (last_attempt 2026-11-27T00:13Z).
- **Histórico:** `src/data/price-history.json.gz` (comprimido, sin pérdidas).
- **Producción (Vercel):** https://radar-precios-neuquen.vercel.app — desplegado con el estado anterior a esta auditoría (no se replegó con los datos del 27-11 porque no hay push autorizado).
- **Supabase:** complementario, estancado (7 productos, 14 observaciones, historial vacío, último updated_at 2026-10-27). GHA no escribe a Supabase.

## Estado de cada supermercado (sync 27-11, fuentes sources.json)

| Supermercado | Estado | Precios sync 27-11 | Último éxito | Problema |
|---|---|---|---|---|
| Cooperativa Obrera | ok | 800 | 27-11 00:13Z | — |
| Coto | partial | 7.203 | 27-11 00:13Z | 83 recortes de página (14 términos al tope 100×4) |
| ChangoMás | partial | 190 | 27-11 00:13Z | 10 errores de identidad (EAN compartido) |
| Makro | ok | 36 | 27-11 00:13Z | Lista puede quedar desactualizada en encabezado (vigencia legal en pie de página) |
| Vital | partial | 93 | 27-11 00:13Z | 1 error de identidad |
| Jumbo | partial | 350 | 27-11 00:13Z | 56 errores de identidad |
| Carrefour | partial | 475 | 27-11 00:13Z | 33 errores de identidad |
| La Anónima | error (403) | 0 | 26-11 23:07Z | Cloudflare 403 en runners de nube |
| Yaguar | error (403) | 0 | 26-11 23:07Z | Geobloqueo Cloudflare fuera de EZE |
| Vea | pending (excluido) | — | — | Excluido por decisión de producto (D3) |
| Diarco | pending (excluido) | — | — | Excluido por decisión de producto (D3) |

## Archivos revisados (lista completa en docs/PROJECT_STRUCTURE.md)

Workflow, orquestador y colectores, servicios frontend, utilidades de calidad, datos estáticos, esquema SQL, configuración Vite/package, tests, scrapers individuales legacy, `public/` y `agent_memory/`.

## Pruebas ejecutadas y resultados

- `python3 -m unittest discover -s tests -p 'test_*.py'` → **54 OK** (incluye `test_sync_outcome.py`, `test_verified_import.py`, `test_carrefour_collector.py`, `test_yaguar_probe.py`)
- `node --test tests/*.test.cjs` → **35 pass, 0 fail**
- No se ejecutó `npm run build` (prebuild escribe `public/data/`, `src/data/branches.json`, `src/data/sources.json`; escritura limitada a documentación y memoria en esta sesión)
- No se ejecutó sync real, deploy, push, ni escritura a Supabase.

## Documentación creada o actualizada

- `docs/AUDIT_REPORT.md` (informe completo, secciones A–J)
- `docs/PROJECT_STRUCTURE.md` (estructura real)
- `docs/ARCHITECTURE.md` (arquitectura y conexiones)
- `docs/DATA_PIPELINE.md` (funcionamiento del pipeline)
- `docs/DATA_DICTIONARY.md` (modelo de datos)
- `docs/TECH_STACK.md` (inventario tecnológico)
- `docs/ROADMAP.md` (hoja de ruta, etapa 1 completada)
- `agent_memory/history/2026-11-28_1932_Antigravity_OpenCode.md` (HANDOFF previo archivado)

## Tareas pendientes (del roadmap y TASKS)

1. **Etapa 2:** corregir causas de actualizaciones incompletas (semántica de éxito en GHA, `report_sync_outcome`, banner de caducidad por fuente). **Requiere autorización del usuario para modificar código/CI.**
2. **Etapa 3:** recuperar La Anónima y Yaguar (proxy residencial/runner self-hosted para Yaguar; User-Agent Chrome 131 para La Anónima); revisar guard de identidad EAN; reducir recortes de Coto.
3. **Etapa 4:** decidir Supabase (reactivar escritura o retirar código residual) — decisión del usuario (D20).
4. **Etapa 5:** reintentos controlados por fuente en GHA; clasificación de resultados; notificaciones Telegram.
5. **Etapa 6:** despublicar n8n `NDmaVtAgEiHTECG6` o confirmar estado (suspensión solicitada 26-11, no confirmada).
6. **Etapa 7:** auditoría de seguridad y respaldos (secrets, RLS, rotación de tokens).
7. **Etapa 8:** pruebas de extremo a extremo (recorrido precio → usuario).
8. **Etapa 9:** arquitectura modular progresiva.
9. **Etapa 10:** histórico fuera del bundle / fetch lazy (bundle 12,5 MB, live-prices 13,6 MB).
10. Sincronizar origin/main con el local (desfasaje `39e7a25` vs `f4aef41`) — requiere push autorizado.

## Riesgos

- **H1 (crítica):** GHA reporta `success` con fuentes fallidas; los precios vencen sin alerta clara.
- **H2 (alta):** Coto con descuentos se guarda pero `priceIsUsable` los rechaza (inconsistencia guardar-vs-mostrar).
- **H3 (alta):** La Anónima y Yaguar al 403 en runners de nube; cobertura perdida tras 72 h.
- **H4 (media):** 33-83 errores de identidad/recortes por cadena (productos válidos descartados).
- **H5 (media):** sin banner de caducidad por fuente en la UI.
- **H6 (media):** Supabase estancado y sin rol definido (fuente de verdad confusa).
- **H7 (media):** desfasaje local vs remoto; auto-deploy de Vercel compila rama de GitHub desactualizada.
- **H9 (media):** suspensión de n8n no confirmada; posible supervisor fantasma y gasto en Render.

## Próximo paso exacto (para el siguiente agente)

**No realizar reparaciones sin autorización explícita del usuario.** Entregar este diagnóstico y esperar autorización para comenzar la etapa 2 (corregir causas de actualizaciones incompletas). Una vez autorizado, el siguiente agente debe:
1. Leer `docs/AUDIT_REPORT.md`, `docs/ROADMAP.md`, `agent_memory/CURRENT_STATE.md`, `agent_memory/TASKS.md`, `agent_memory/DECISIONS.md`.
2. Modificar `.github/workflows/sync-prices.yml` y `scripts/scrapers/sync_verified_prices.py` para que un fallo parcial de cadena activa marque fallo del workflow (o al menos se notifique como tal), separando `partial` de `ok`.
3. Añadir banner de caducidad por fuente en `CoveragePanel` cuando una fuente supere 72 h / 168 h.
4. Ejecutar pruebas y verificar antes de considerar completado.

## Restricciones que debe respetar el siguiente agente (PROMPT MAESTRO §27-48)

- No modificar el código existente sin autorización.
- No eliminar ni mover archivos o carpetas.
- No reconstruir ni refactorizar el proyecto.
- No modificar GitHub Actions ni workflows de n8n sin autorización.
- No modificar datos en Supabase.
- No eliminar productos, fotografías, precios ni históricos.
- No alterar artificialmente las fechas de actualización.
- No instalar nuevas dependencias sin autorización.
- No ejecutar recuperaciones reales.
- No realizar despliegues en producción sin autorización.
- No realizar commits ni push sin autorización.
- No exponer tokens, contraseñas ni claves privadas.
- Solo lectura permitida; escritura autorizada únicamente en documentación de auditoría y archivos de memoria.

## Confirmación

✅ **No se modificó código, datos, workflows, Supabase ni producción en esta sesión.** Toda la escritura se limitó a documentación de auditoría en `docs/` y archivos de memoria en `agent_memory/` (sin commit ni push, pendientes de autorización).
