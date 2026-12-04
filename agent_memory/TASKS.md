# TAREAS — Radar de Precios Neuquén

**Convención:** `[ ]` pendiente · `[~]` en progreso · `[x]` completada y verificada (con evidencia).
**Regla:** no marcar `[x]` sin verificación real (código corrido, test verde, o comprobación directa).
**Última actualización:** 2026-12-03T21:58:00-03:00 · **Responsable:** Antigravity (Gemini)

---

## Ejecuciones registradas (histórico)

- **MEM-001** · COMPLETADO · ChatGPTWork / Codex · 2026-11-05 — Protocolo, reglas e historial unificados.
- **MEM-002** · COMPLETADO · Codex / GPT-6 · 2026-11-05 — Auditoría integral de los 5 documentos contra código/tests/Git/HTTP.
- **SYNC-002** · COMPLETADO · Antigravity / Gemini · 2026-11-05 — Reconciliación histórica (40.725 cotizaciones), calibración regional, despliegue en Vercel.
- **GIT-SYNC-001** · COMPLETADO · Antigravity / Gemini · 2026-11-05 — `git push origin main` (commit `3dfd86c`). GitHub y Vercel en paridad en ese momento.
- **DATA-YAGUAR-NEUQUEN** · COMPLETADO · Antigravity / Gemini · 2026-11-05 — 1.777 cotizaciones Yaguar Neuquén.
- **FEAT-CARREFOUR-NEUQUEN** · COMPLETADO · Antigravity / Gemini · 2026-11-05 — Carrefour como 9ª cadena, 499 precios, 2 sucursales en mapa.
- **SYNC-003** · COMPLETADO · Codex / GPT-6 · 2026-11-09 — Publicación autorizada, run 42600654726 SUCCESS, datos b0f94b3 desplegados.
- **SYNC-004** · COMPLETADO · Antigravity / Gemini · 2026-11-23 — Migración a price-history.json.gz (102 MB → 3,9 MB), 11.412 precios frescos, 125.333 históricos.
- **LEGAL-LORNAS-001** · COMPLETADO · Codex / GPT-6 · 2026-11-23 — Documentos Indumentaria Lornas (separados de Radar de Precios).
- **N8N-HANDOFF-001** · COMPLETADO · Codex / GPT-6 · 2026-11-26 — Relevo n8n/Render consolidado.
- **SYNC-005** · COMPLETADO · Antigravity / Gemini · 2026-11-26 — Makro recuperada (vigencia legal 7 días); 9 cadenas activas, 11.443 cotizaciones frescas, 145.882 históricos.
- **N8N-SUSPEND-001** · BLOQUEADO · Codex / GPT-6 · 2026-11-26 — Suspensión de n8n `NDmaVtAgEiHTECG6` solicitada, NO confirmada (timeout de navegador). Pendiente.
- **GHA-SUPERVISOR-SYNC-005** · COMPLETADO · Antigravity / Gemini · 2026-11-26 — Supervisor nativo GHA + Telegram, La Anónima desbloqueada en nube, runs #31/#32 SUCCESS, despliegue validado.
- **AUDIT-ARCH-GAMMA-001** · COMPLETADO · Codex / GPT-6 · 2026-11-27 — Auditoría Supabase/JSON, corrección de diapositivas Gamma.
- **AUDITORÍA INTEGRAL** · COMPLETADA · Antigravity / OpenCode · 2026-11-28 — Auditoría conforme al PROMPT MAESTRO; documentación en `docs/`; solo lectura.
- **FIX-INCOMPLETE-SYNC-001** · COMPLETADO · Antigravity / DeepSeek V4.1 Flash Free · 2026-11-28 — Corrección de actualizaciones incompletas: semántica de resultado del sync, parser de presentaciones, reconciliación EAN, Coto sin topes, Telegram y UI por cadena. Python 60/60, Node 35/35, build OK. Commit `37f6489`, push a `origin/main` y deploy Vercel `dpl_4ENumVGHWNn3HawwAKHmQwL7NLCU` (READY).
- **PIPE-OPT-001** · COMPLETADO · Antigravity / Gemini · 2026-11-28 — Optimización del Data Pipeline: reintentos con backoff exponencial (`request_with_retry`) en todos los colectores, saneamiento y validación numérica de cotizaciones (`valid_price`), suite de tests ampliada (Python 66/66 OK, Node 35/35 pass, tsc OK, build Vite OK).
- **DATA-COTO-SYNC-001** · COMPLETADO · Antigravity / Gemini · 2026-11-29 — Actualización en vivo de cotizaciones de Coto: recolección de 13.976 precios verificados de sucursal 185 Neuquén sin topes de página, estado `ok`, 0 errores, remoción de leyenda 'incompleto' en UI y en Telegram. Catálogo vivo ampliado a 18.697 productos / 19.854 cotizaciones; histórico acumulado a 233.050 cotizaciones gzip. Python 79/79 OK, Node 35/35 pass, tsc OK, build Vite OK.
- **DATA-JUMBO-ANONIMA-YAGUAR-SYNC-001** · COMPLETADO · Antigravity / Gemini · 2026-11-29 — Actualización secuencial autorizada de Jumbo (380 precios), La Anónima (656 precios) y Yaguar (1.682 precios). Todas con código 0 y estado `ok`. Catálogo activo ampliado a 18.732 productos / 19.928 observaciones; histórico a 235.768 cotizaciones gzip. Python 79/79 OK, Node 35/35 pass, tsc OK, build Vite OK.
- **DATA-CARREFOUR-CHANGOMAS-VITAL-001** · COMPLETADO · Antigravity / Gemini · 2026-11-29 — Actualización secuencial autorizada de Carrefour (499 precios), ChangoMás (193 precios) y Vital (94 precios). Todas con código 0 y estado `ok`. Consolidación de 9 cadenas operativas en `ok` (0 errores). Catálogo final ampliado a 18.734 productos / 19.982 cotizaciones; histórico a 236.554 cotizaciones gzip. Python 79/79 OK, Node 35/35 pass, tsc OK, build Vite OK.
- **DATA-ANONIMA-YAGUAR-SYNC-002** · COMPLETADO · Antigravity / Claude Opus 5.5 · 2026-12-01 — Sincronización autorizada de La Anónima (638 precios, `ok`) y Yaguar (1.682 precios, `ok`), reconciliada sin pérdidas con GHA `1e904d4` en `8e36309` (270.754 históricos).
- **DATA-YAG-ANON-MAKRO-SYNC-003** · COMPLETADO · Antigravity / Gemini (familia Gemini 4 Carbon) · 2026-12-03 — Sincronización secuencial autorizada de Yaguar (1.682 precios, `ok`), La Anónima (636 precios, `ok`) y verificación de Makro (`error`: lista semanal 26/11–02/12 vencida en web oficial, 36 observaciones preservadas). Reconciliación sin pérdidas con GHA `014e19f` y `c4a5a99`: 18.834 productos, 20.145 observaciones y 304.896 históricos gzip. Python 79/79 OK, Node 35/35 pass, tsc OK, build Vite OK (`d7bd812`).
- **FEAT-SEPA-CURLCFFI-AUTO-001** · COMPLETADO · Antigravity / Gemini (familia Gemini 4 Carbon) · 2026-12-03 — Automatización híbrida en GitHub Actions: colector `sepa_mayorista.py` con `Polars` (Rust) para Makro Neuquén (2.187 precios con EAN, estado `ok`) y respaldo automático de Yaguar Neuquén ante `HTTP 403` en nube + cliente TLS `curl_cffi` Chrome 131. Catálogo a 20.358 productos (16.070 con EAN) / 22.332 observaciones; histórico a 307.083. Python 84/84 OK, Node 35/35 pass, tsc OK, build Vite OK (`370c37d`).

---

## Pendientes (orden del roadmap)

- [~] **Etapa 2 — Corregir causas de actualizaciones incompletas** (código commiteado, pusheado y desplegado; falta verificar el primer run con el fix).
  - [x] `report_sync_outcome()` ya no oculta fuentes caídas ni cadenas sin precios vigentes (exit 1) y distingue `partial` (exit 2).
  - [x] Paso final del workflow con `steps.sync.outcome != 'success'`; se conserva el commit de datos.
  - [x] Telegram distingue completa / incompleta / con error o sin precios vigentes.
  - [x] `CoveragePanel` muestra estado por cadena (vencida, caída, incompleta, avisos).
  - [x] Recuperación de SKUs descartados: `parse_size` + `reconcile_products` + `warnings`.
  - [x] Coto: `pages=20`, sin recortes en `aceite`/`leche`.
  - [x] Commit + push autorizados (`37f6489`) y deploy a producción autorizado y verificado.
  - [ ] Verificación del primer run real en GHA con el código corregido (cron 29-11 11:00 UTC o `workflow_dispatch`).
- [ ] **Etapa 3 — Recuperar La Anónima y Yaguar** (proxy residencial/runner self-hosted; 403 en nube).
- [ ] **Etapa 4 — Decisión Supabase** (reactivar escritura o retirar código residual). Usuario (D20 pendiente).
- [ ] **Etapa 5 — Completar supervisor interno**: scraper/reintentos/validación publicados en 60bec32; CI/Telegram local NO publicado por fallos de rebase/alerta/deduplicación. Ver PUBLISH-SAFE-001. Corrección de la marca anterior de completado.
- [ ] **Etapa 6 — Despublicar n8n `NDmaVtAgEiHTECG6` o confirmar estado** (suspensión solicitada 26-11, no confirmada).
- [ ] **Etapa 7 — Auditoría de seguridad y respaldos** (secrets, RLS, rotación de tokens).
- [ ] **Etapa 8 — Pruebas de extremo a extremo** (recorrido precio → usuario).
- [ ] **Etapa 9 — Arquitectura modular progresiva**.
  - [ ] **FEAT-RADAR-ASSISTANT-001**: Módulo independiente de Asistente Conversacional sin IA (`src/modules/assistant/` con `ChatWidget`, `intentParser`, `synonyms.json`, `sessionMemory`, 0 tokens). Ver Decisión D31.
- [ ] **Etapa 10 — Histórico fuera del bundle / fetch lazy** (bundle 12,5 MB, live-prices 13,6 MB).
- [ ] **Etapas 11-14 — Data Science, ML y plataforma de inteligencia** (solo cuando esté justificado).
- [x] **Sincronizar origin/main con el local** — fast-forward `39e7a25..94878f0` (28-11).
- [x] **Commit + push** de FIX-INCOMPLETE-SYNC-001 (`37f6489`) y **deploy** en Vercel (ambos autorizados).
- [ ] **Verificación del primer run real en GHA** con el código corregido.

## PIPE-OPT-001 · COMPLETADO
- Responsable: Antigravity / Gemini · 2026-11-28T20:41:00-03:00
- Descripción: Optimización del Data Pipeline: reintentos con backoff exponencial centralizados (`request_with_retry`) en los 9 colectores ante 429/500/502/503/504 y timeouts; validación de sanidad de cotizaciones numéricas (`valid_price` entre $0.50 y $5.000.000).
- Verificación: Python 66/66 OK (incluye tests unitarios de reintentos y validación de sanidad), Node 35/35 pass, tsc OK, npm build OK.
- Archivos afectados: `scripts/scrapers/sync_verified_prices.py`, `tests/test_sync_outcome.py`, `agent_memory/*`.

---


## Completadas y verificadas (sesiones 28-11)

- [x] **Auditoría integral** (PROMPT MAESTRO, 20 secciones): arquitectura, inventario, causa raíz, hallazgos H1–H10, estado por supermercado, Data Science, arquitectura modular, tecnologías, hoja de ruta.
- [x] **Documentación de auditoría en `docs/`:** AUDIT_REPORT.md, PROJECT_STRUCTURE.md, ARCHITECTURE.md, DATA_PIPELINE.md, DATA_DICTIONARY.md, TECH_STACK.md, ROADMAP.md.
- [x] **Correcciones de actualizaciones incompletas** (commit `37f6489`, en remoto y producción): semántica de resultado, parser de presentaciones, reconciliación EAN, Coto `pages=20`, Telegram y UI por cadena.
- [x] **Pruebas:** Python 60/60 OK; Node 35/35 pass; `tsc --noEmit` OK; `npm run build` OK.
- [x] **Sondas reales:** Carrefour 8→1 rechazos; Coto `aceite` 37→4; sin topes de página en `aceite`/`leche`.
- [x] **Memoria actualizada:** HANDOFF, CURRENT_STATE, TASKS, DECISIONS, LEARNINGS; HANDOFF previo archivado en `agent_memory/history/2026-11-28_1954_Antigravity_OpenCode_AUDITORIA.md`.

---

## Próximo paso recomendado (para el siguiente agente)

1. Leer `agent_memory/HANDOFF.md`, `CURRENT_STATE.md`, `TASKS.md`, `DECISIONS.md` (D24) y `docs/AUDIT_REPORT.md`.
2. Verificar el primer run del workflow con el código corregido (cron 29-11 11:00 UTC o `workflow_dispatch`): debe fallar mientras La Anónima/Yaguar sigan en 403, y el resumen/Telegram deben mostrar `error` y las cadenas sin precios vigentes.
3. Abordar la etapa 3 (proxy residencial/runner self-hosted) para recuperar esas dos fuentes.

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
- La sesión FIX-INCOMPLETE-SYNC-001 tuvo autorización explícita para modificar código/CI y para commit, push y deploy; las restricciones anteriores de solo lectura quedan superadas solo para esa tarea.

## Confirmación

✅ FIX-INCOMPLETE-SYNC-001: se modificaron código, tests y workflow con autorización explícita; commit `37f6489` pusheado a `origin/main` y deploy Vercel verificado. No se modificaron precios, EAN, fechas, históricos, Supabase, n8n ni Render.


## BASELINE-SAFE-001 · COMPLETADO
- Responsable: Codex / GPT-6 (familia indicada en sesión) · 2026-11-28T21:40:17.933538-03:00.
- Objetivo autorizado: establecer punto de partida, respaldar código/datos/cambios locales y comprobar restauración y pruebas en copia aislada antes de cualquier mejora.
- Reservados: esta entrada de TASKS, memoria de cierre HANDOFF/CURRENT_STATE/DECISIONS/LEARNINGS y snapshots nuevos de history; evidencias privadas fuera del repositorio en /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001.
- Alcance: sin modificar código, precios o infraestructura de producción; sin ejecutar scrapers, notificaciones, dispatch, deploy, commit o push. Revisión pública paralela y revisión de seguridad solo lectura delegadas; agentes sin permiso de escribir en repositorio.
- Base Git: main en b0dc2219b1cd5c3665e94728e13ce7d222546c40; un worktree; índice vacío y cambios locales preexistentes preservados. No hay otra tarea EN_PROGRESO vigente en el registro observado.
- Cierre 2026-11-28T21:51:04.122926-03:00: respaldo privado en /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001; recuperación de 155 archivos y rollback local de código/histórico comprobados; restaurador portable y rechazo de sobrescritura probados.
- Evidencia: 71 tests Python, 35 subtests Node 22, TypeScript/build OK, red bloqueada y sin secretos; hashes de código/datos originales intactos. Catálogo publicado coincide con local, último run anterior al fix. No se hizo commit/push/deploy/rerun ni se corrigieron aún partial/403.


## PUBLISH-SAFE-001 · COMPLETADO
- Responsable: Codex / GPT-6 (familia indicada en sesión) · 2026-11-28T21:57:48.052946-03:00.
- Orden del usuario: «si ya es seguro publicalos». Publicación condicional tras revisión, respaldo, pruebas y vuelta atrás comprobada.
- Reservados: staging/commit selectivo de scripts/scrapers/sync_verified_prices.py y tests/test_sync_outcome.py si superan revisión; memoria HANDOFF/CURRENT_STATE/TASKS/DECISIONS/LEARNINGS y snapshots nuevos. Los demás cambios previos se conservan sin publicar.
- Revisión previa detecta problemas en cambios pendientes del supervisor (rebase que oculta error y aviso que ignora fallos con catálogo presente); YAML/notify/test_notify quedan fuera de esta publicación. No se reescriben.
- Respaldo privado previo: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_215748_PUBLISH-SAFE-001; baseline íntegra: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001.
- Base main b0dc2219b1cd5c3665e94728e13ce7d222546c40; índice vacío, único worktree, tareas previas completadas, remoto coincidente y últimos tres runs terminados. Agentes de revisión delegados solo lectura.
- No autoriza n8n/Render, migraciones, scraping ni dispatch manual; no se subirán datos nuevos, credenciales, memoria interna o respaldos.

- Cierre 2026-11-28T22:05:46.755140-03:00: commit `60bec323c37b60330c8dccc733d31fb0cbbeb7d8` publicado y verificado en origin/main; solo scraper y test_sync_outcome. Vercel SUCCESS; web/assets/catálogo HTTP 200, catálogo sin cambios.
- Pruebas de candidato exacto: Python 66/66, Node 35/35, tsc/build/gzip OK; regresión de producto sin nombre rechazada sin persistencia; revert --no-commit probado en clon y árbol igual al padre, datos intactos.
- Excluido del parche publicado el fallback incidental de nombre vacío de ChangoMás; comportamiento previo conservado. YAML/notify/test_notify permanecen byte a byte intactos respecto al inicio.
- Pendiente separado GHA-SUPERVISOR-STAB-001: error de rebase ignorado, WORKFLOW_STATUS no funciona con catálogo presente, Retry-After y deduplicación de Telegram. No corregidos ni publicados.
- No hubo dispatch, scraping, avisos, migración, cambios en n8n/Render ni publicación de memoria/respaldos. Primer run actualizado y 403 siguen pendientes. Evidencia: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_215748_PUBLISH-SAFE-001.


## CI-GIT-SAFE-001 · COMPLETADO
- Responsable: Codex desktop / GPT-6 (familia indicada en sesión) · 2026-11-28T22:11:37.889529-03:00.
- Orden del usuario: empezar por el primer pendiente, dejar de ignorar fallos de Git al guardar los datos de Actions. Preparación local, sin publicar ni ejecutar sincronización real.
- Reservados: .github/workflows/sync-prices.yml, nuevo tests/test_sync_git_workflow.py, HANDOFF/CURRENT_STATE/TASKS/DECISIONS/LEARNINGS y snapshot nuevo de history. Se conservan otros cambios previos del YAML; notify/test_notify permanecen intactos y pendientes.
- Base main 60bec323c37b60330c8dccc733d31fb0cbbeb7d8; índice vacío, un worktree, sin tarea concurrente vigente. Revisión paralela delegada solo lectura.
- Respaldo de YAML, datos, memoria y notificador: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_221137_CI-GIT-SAFE-001; bundle Git verificado.
- Diseño a probar: sin rebase/autostash/reset/force, cotejo remoto antes del commit, push explícito a main sin fuerza y rechazo visible ante concurrencia o fallos. Ampliar artifact existente a catálogo/histórico/fuentes y conservarlo antes de intentar push, con nombre por run/attempt.
- Pruebas con remotos bare locales y protocolos Git restringidos a file. Sin scraping, APIs, Telegram, n8n, Render, Supabase, cambios de precios ni deploy.

- Cierre 2026-11-28T22:18:55.298338-03:00: criterio local cumplido. YAML corregido y nuevo test aplicados tras respaldo, pruebas y reversión en copia. No publicado, índice vacío y HEAD intacto.
- Pruebas: 8 casos de integración Git local + 74 Python sin red, YAML/Bash sintaxis y diff-check OK. Propuesta limpia para publicación también 8/8 OK.
- Restauración de 12 archivos exacta, inverso de parche restaura YAML previo y retira solo test nuevo; reaplicación exacta. Datos y notify/test_notify intactos.
- Publicación y validación del artifact remoto pendientes de autorización; Telegram y 403 pertenecen a bloques posteriores. Evidencia: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_221137_CI-GIT-SAFE-001.


## CI-GIT-PUBLISH-001 · COMPLETADO
- Responsable: Codex desktop / GPT-6 (familia indicada en sesión) · 2026-11-28T22:28:42.772683-03:00.
- Autorización explícita: «Publicar la corrección de Git que quedó preparada, publica esto y despues continuamos». Solo publicación de CI-GIT-SAFE-001; sin ampliar a Telegram, 403, n8n, modularización o curso.
- Reservados: índice/commit selectivo de .github/workflows/sync-prices.yml y tests/test_sync_git_workflow.py; memoria HANDOFF/CURRENT_STATE/TASKS/DECISIONS/LEARNINGS y snapshot nuevo. Otros cambios locales se conservan sin publicar.
- Base main 60bec323c37b60330c8dccc733d31fb0cbbeb7d8 verificada con ls-remote; índice vacío, único worktree, tareas previas completadas. Propuesta y manifiesto previo íntegros, código probado coincide por SHA.
- Respaldo antes del commit: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_222842_CI-GIT-PUBLISH-001; respaldo/bundle/restauración previos: /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_221137_CI-GIT-SAFE-001.
- Alcance: usar propuesta publicable limpia del bloque Git y artifact necesario + test; excluir WORKFLOW_STATUS, validación extra previa, notify, docs, memoria y credenciales. Sin dispatch ni scraping; verificar GitHub/Vercel y datos públicos tras push.

- Cierre 2026-11-28T22:33:38.034290-03:00: commit `eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b` publicado y confirmado en origin/main; exactamente workflow/test autorizados. YAML de trabajo conserva adiciones previas de validación/WORKFLOW_STATUS sin publicar.
- Vercel SUCCESS; web/JS/CSS/catálogo HTTP 200 y datos idénticos. Workflow GitHub active. Sin dispatch ni scraping; primer run real con corrección pendiente.
- Hashes del preparado y manifiesto verificados; árbol del commit idéntico al índice previsto. Revert --no-commit en clon devuelve árbol exacto al padre sin afectar datos. Se conserva evidencia previa 74 Python y 8 casos de propuesta limpia; no se repitieron suites sin cambios.
- Datos, notify/test_notify y otros archivos de trabajo intactos; índice vacío. Sin cambios externos adicionales ni subida de memoria/respaldos. Evidencia /home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_222842_CI-GIT-PUBLISH-001.
- Próximo bloque pendiente: Telegram cuando el usuario continúe. Preferencia del usuario: no agregar carpeta radar-precios-estudio ni subcarpetas del curso; no creadas.


## DATA-YAG-ANON-MAKRO-SYNC-003 · COMPLETADO
- Responsable: Antigravity / Gemini (familia Gemini 4 Carbon) · Inicio: 2026-12-03T20:04:00-03:00 · Cierre: 2026-12-03T20:39:00-03:00 (America/Argentina/Buenos_Aires).
- Orden del usuario: actualizar secuencialmente los precios de Yaguar, La Anónima y Makro (con autorización previa de scraping), validar, publicar en GitHub/Vercel (autorizado) y registrar HANDOFF.
- Archivos modificados: `src/data/live-prices.json`, `src/data/price-history.json.gz`, `src/data/sources.json`, `agent_memory/HANDOFF.md`, `agent_memory/CURRENT_STATE.md`, `agent_memory/TASKS.md`, `agent_memory/LEARNINGS.md` y `agent_memory/history/2026-12-03_2039_Antigravity_Gemini_DATA-YAG-ANON-MAKRO-SYNC-003.md`.
- Consolidación previa: se cerró el merge local pendiente del 01/12 (`a73915d` + `1e904d4`) en `8e36309` (270.754 históricos).
- Resultado del scraping secuencial (03/12):
  - **Yaguar:** código `0` en `104.29s` → `1.682` precios verificados en Yaguar Mayorista Neuquén, estado `ok`, `0` errores, `0` avisos.
  - **La Anónima:** código `0` en `112.46s` → `636` precios verificados en Paseo de la Patagonia, estado `ok`, `0` errores, `1` aviso de presentación contradictoria (`ean_7790272000954`).
  - **Makro:** código `1` en `29.46s` → estado `error` (`Makro: lista futura o de más de 7 días`). Verificado contra `014e19f` (último éxito `2026-12-02T08:25:56Z`): la lista publicada en `/canastabasicaneuquen/` correspondía al período `26/11/2026 al 02/12/2026` y aún no fue renovada por Makro. Sus `36` cotizaciones previas quedan preservadas en catálogo e histórico conforme D11/D20/D23/D24.
- Reconciliación con `origin/main` (`c4a5a99`, incluyendo `014e19f`): commit `d7bd812ec8f61c1b850059d36335500141ec7e9a` con `18.834` productos, `20.145` observaciones, `304.896` históricos (`0` pérdidas verificadas sobre base, local y remoto) y `src/data/branches.json` sin rotación innecesaria.
- Evidencia de pruebas: Python `79/79` OK (`6.419s`), Node `35/35` pass, `npx tsc --noEmit` código `0`, `npm run build` código `0` (`32.30s`), `gzip -t src/data/price-history.json.gz` OK. Publicado en `origin/main` (despliegue automático Git en Vercel).


## FEAT-SEPA-CURLCFFI-AUTO-001 · COMPLETADO
- Responsable: Antigravity / Gemini (familia Gemini 4 Carbon) · Inicio: 2026-12-03T21:58:00-03:00 · Cierre: 2026-12-03T22:20:00-03:00 (America/Argentina/Buenos_Aires).
- Orden del usuario: implementar y automatizar la solución funcional híbrida (`Polars` sobre SEPA Mayorista para Makro Neuquén y respaldo automático de Yaguar Neuquén con detalle de bultos/promociones + `curl_cffi` para impersonación TLS en web scrapers como La Anónima), dejándolo 100% automatizado en GitHub Actions.
- Archivos creados o modificados: `requirements.txt`, `.gitignore`, `scripts/scrapers/sepa_mayorista.py`, `scripts/scrapers/sync_verified_prices.py`, `src/utils/dataQuality.ts`, `.github/workflows/sync-prices.yml`, `tests/test_sepa_mayorista.py`, `tests/data-quality.test.cjs`, `src/data/live-prices.json`, `src/data/price-history.json.gz`, `src/data/sources.json`, y los 5 documentos de `agent_memory/` + `agent_memory/history/2026-12-03_2220_Antigravity_Gemini_FEAT-SEPA-CURLCFFI-AUTO-001.md`.
- Resultado productivo (`370c37d8bfbae3c91640f03c5662deb06f1ba2c5`):
  - **Makro Neuquén (`--source makro`):** código `0` → **2.187 cotizaciones verificadas con EAN-13** de Sucursal 17 (Teodoro Planas 4141), estado `ok`, `0` errores. Pasa de error/36 ítems a ser la 2ª cadena con mayor cobertura del comparador (2.223 observaciones totales).
  - **Yaguar Neuquén:** conserva sus 1.682 cotizaciones web con fotos/stock y añade failover automático a SEPA Mayorista Suc. 8 ante `HTTP 403` en runners de EE. UU. (con `min_quantity`/`quantity_multiple` de bultos *"Llevando X unidades..."*, descuentos directos y leyendas de promos).
  - **La Anónima y demás tiendas web:** usan ahora `curl_cffi` (`impersonate='chrome131'`) en `request_with_retry()`.
  - **GitHub Actions (`.github/workflows/sync-prices.yml`):** instala automáticamente `requirements.txt` con caché `pip` y ejecuta Node/build con `NODE_OPTIONS=--max-old-space-size=4096`.
- Evidencia de pruebas: Python `84/84` OK (`4.283s` en `.venv` y `4.603s` en sistema), Node `35/35` pass, `npx tsc --noEmit` OK, `npm run build` OK (`28.80s`), paridad `dist/data/live-prices.json` OK, `gzip -t` OK (`307.083` históricos). Publicado en `origin/main` y desplegado en Vercel.
