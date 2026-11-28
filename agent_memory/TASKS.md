# TAREAS — Radar de Precios Neuquén

**Convención:** `[ ]` pendiente · `[~]` en progreso · `[x]` completada y verificada (con evidencia).
**Regla:** no marcar `[x]` sin verificación real (código corrido, test verde, o comprobación directa).
**Última actualización:** 2026-11-28T19:32:38-03:00 · **Responsable:** Antigravity (OpenCode, nemotron-3.5-super-vl-free)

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
- [ ] **Etapa 5 — Reforzar GHA como supervisor interno** (reintentos controlados, clasificación por fuente, protección de precios anteriores).
- [ ] **Etapa 6 — Despublicar n8n `NDmaVtAgEiHTECG6` o confirmar estado** (suspensión solicitada 26-11, no confirmada).
- [ ] **Etapa 7 — Auditoría de seguridad y respaldos** (secrets, RLS, rotación de tokens).
- [ ] **Etapa 8 — Pruebas de extremo a extremo** (recorrido precio → usuario).
- [ ] **Etapa 9 — Arquitectura modular progresiva**.
- [ ] **Etapa 10 — Histórico fuera del bundle / fetch lazy** (bundle 12,5 MB, live-prices 13,6 MB).
- [ ] **Etapas 11-14 — Data Science, ML y plataforma de inteligencia** (solo cuando esté justificado).
- [x] **Sincronizar origin/main con el local** — fast-forward `39e7a25..94878f0` (28-11).
- [x] **Commit + push** de FIX-INCOMPLETE-SYNC-001 (`37f6489`) y **deploy** en Vercel (ambos autorizados).
- [ ] **Verificación del primer run real en GHA** con el código corregido.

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
