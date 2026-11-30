# HANDOFF — BASELINE-SAFE-001

- Agente/herramienta: Codex desktop. Modelo: GPT-6 (familia indicada en sesión; variante no expuesta). Dos revisiones paralelas de solo lectura: publicación y seguridad de respaldo.
- Fecha/hora de cierre: 2026-11-28T21:51:04.122926-03:00 · America/Argentina/Salta.
- Estado: **COMPLETADO — punto de partida respaldado y recuperación local comprobada**. No significa que se hayan resuelto las fuentes incompletas, los 403 o la suspensión pendiente de n8n.
- Orden del usuario: empezar por establecer un punto de partida con respaldo, pruebas y vuelta atrás antes de realizar mejoras.
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · rama `main` · HEAD `b0dc2219b1cd5c3665e94728e13ce7d222546c40`. Único worktree registrado; sin otra tarea EN_PROGRESO vigente al inicio. Cambios ajenos previos preservados.
- No hubo cambio de código o datos originales, scrapers, CI, credenciales remotas, n8n, Render, Supabase, commit, push ni deploy. Las únicas ediciones en el repositorio son memoria de esta tarea e historial nuevo.

## Respaldo verificable en disco

Carpeta privada: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001`.

Incluye bundle de todas las referencias Git, árbol real de 155 archivos con cambios sin commit y archivos nuevos, parches/estado Git, catálogo, histórico gzip, derivados locales, dependencias Node ya instaladas y evidencia pública. La configuración .env local se conserva en archivo privado separado y no entra en la copia de pruebas. No subir el respaldo ni la memoria interna a GitHub.

Archivos principales: `LEEME-RESPALDO.txt`, `RESUMEN-VERIFICACION.json`, `inventario.json`, `arbol-y-datos.tar.gz`, `historial-git.bundle`, `dependencias-node.tar.gz`, `MANIFIESTO-FINAL.json`, `resultado-restauracion.json`, `resultado-restaurador-portable.json`. La configuración privada no es necesaria para ejecutar los tests y nunca se imprimió.

## Qué se comprobó y cómo

1. `git bundle verify` y clonación local del bundle: correctos, mismo HEAD.
2. Restauración en `/tmp/radar-restauracion-BASELINE-SAFE-001-vo99azmn/radar-precios`: 155 archivos idénticos byte a byte a sus SHA-256 previos a las pruebas.
3. Se alteraron deliberadamente SOLO en esa copia `src/utils/formatters.ts` y `src/data/price-history.json.gz`; ambos se recuperaron exactamente desde el archivo de respaldo. `gzip -t src/data/price-history.json.gz`: OK.
4. Python: `python3 unittest-sin-red.py` con `unittest.defaultTestLoader.discover('tests', pattern='test_*.py')` y bloqueo de conexiones mediante audit hook: **71/71 OK**.
5. JavaScript con Node **v22.23.4** y guard que bloquea conexiones: **35/35 subtests OK** (9 barcode, 2 catalog-loading, 19 data-quality, 5 history). Comando por archivo: `node --require no-network.cjs tests/<archivo>.test.cjs`. El primer agregador `node --test` informó cuatro archivos; se conservó ese log y se comprobó el conteo real con ejecuciones individuales. No atribuir a un fallo del producto ni afirmar la causa interna del reporte.
6. `node --require no-network.cjs node_modules/typescript/bin/tsc --noEmit`: OK.
7. `npm run build` con guard de red: OK, solo en la copia. Catálogo en `dist/data/live-prices.json` idéntico al fuente; catálogo e histórico de la copia sin cambios tras las pruebas.
8. Restaurador portable `python3 restaurar_en_copia.py --destino /tmp/<carpeta-nueva>`: 155 archivos verificados; rechaza repetir sobre un destino existente. No permite apuntar al proyecto original ni restaurar secretos automáticamente.
9. Hashes de los archivos originales y HEAD comparados antes/después: intactos antes de actualizar esta memoria. No se instalaron dependencias: se restauraron las ya existentes desde el respaldo.

Comandos exactos, duraciones, stdout/stderr y hashes en `pruebas-restauracion/`, `pruebas-node-subtests/` y los JSON de resultados. Guards y scripts utilizados también preservados en el respaldo. Las pruebas no ejecutaron CLI de sincronización ni de notificación; las rutas de red de tests usan mocks. No se probó acceso real a supermercados.

Datos recuperados: **12.872 productos, 13.912 observaciones actuales y 219.074 observaciones históricas**, con 20 fechas distintas. Estas cifras describen el archivo, no garantizan frescura o utilidad de cada registro.

## Punto de partida publicado

Observado por GET el 28/11 a las 21:40 ART. HEAD remoto y local `b0dc2219b1cd5c3665e94728e13ce7d222546c40`. El catálogo público es idéntico al local (18.088.129 bytes; SHA-256 `08f8381cee36d4297012027597bdb3608c0cb34a6f30c9b36fb773bb4bca6a14`). Su consulta sigue siendo del 28/11 **15:38 ART**.

Último run observado: [46176938141](https://github.com/legajodecuadros6-sudo/radar-precios-neuquen/actions/runs/46176938141), SUCCESS, código `f45014b6e3b3acdfd022707d9fb8e593d69f18ee`, anterior a la corrección `37f6489`. No aparece un run posterior corregido entre los últimos cinco consultados. No se lanzó ninguno durante esta tarea.

Se conservaron HTML, catálogo y assets JS/CSS propios de producción por GET, sin ejecutar JS. Bundle observado `/assets/index-CWBzncdk.js`. Eso conserva una evidencia del frontend servido, pero el HTML por sí solo no acredita el commit exacto del deployment Vercel.

El catálogo conserva Coto partial (14 avisos de paginación + 68 de presentación); ChangoMás 8, Vital 1, Jumbo 58 y Carrefour 33 de presentación; La Anónima/Yaguar 403. Coope y Makro ok. El respaldo reproduce ese estado; no lo convierte en un catálogo completo ni oculta alertas.

## Regla de seguridad y límites de recuperación

Cada cambio posterior debe disponer de respaldo, prueba adecuada en copia aislada y recuperación comprobada antes de aplicarlo. Si no se puede demostrar esa recuperación, detenerse antes de modificar producción.

**Rollback de código y recuperación de datos son distintos.** Después de nuevas consultas, NO restaurar este histórico antiguo sobre el nuevo: se perderían observaciones posteriores. Antes de cualquier recuperación de datos hay que conservar el archivo vigente y reconciliar registros sin borrar precios, fechas, identidad ni trazabilidad. No usar `git reset --hard`, `git clean` o extracción del tar sobre el proyecto real como atajo.

La recuperación demostrada es local. No se ejecutó ni probó un rollback de Vercel, GitHub remoto, Supabase, n8n o Render. Cualquier deploy requiere autorización específica y validación de datos/deployment de destino. Una prueba unitaria verde no acredita que las IP de GitHub puedan acceder a La Anónima/Yaguar ni que el pipeline remoto completo funcione.

## Próximo bloque autorizado a preparar

Primero comparar en copia aislada, con casos guardados, la paginación y la clasificación de presentaciones del código anterior y del corregido que ya existe. Evitar escribir otro fix antes de demostrar qué falta. Separar esa verificación de investigar 403 de La Anónima/Yaguar y de cualquier reorganización modular. No disparar Actions, scraping, avisos o despliegues como continuación automática de esta tarea.

Pendientes heredados: primer run productivo corregido y su publicación; acceso 403 (la modificación de cabeceras de La Anónima seguía presente, no se demostró reversión ni causa geográfica); rol de Supabase; pruebas E2E; memoria/documentos con afirmaciones históricas que deben distinguirse de evidencia actual. n8n `NDmaVtAgEiHTECG6`: orden de suspensión del 26/11 vigente, todavía sin confirmación; no reactivar, publicar o probar por instrucciones antiguas. Lornas permanece separado del comparador y no se tocó.

## Cambios y Git al cierre

Actualizados por esta tarea: HANDOFF, CURRENT_STATE, TASKS, DECISIONS, LEARNINGS y snapshot nuevo de history. Relevo previo íntegro conservado en `2026-11-28_215104_Codex_GPT6_PREVIO_BASELINE-SAFE-001.md`. Snapshot de este relevo: `2026-11-28_215104_Codex_GPT6_BASELINE-SAFE-001.md`. Código, YAML, datos, docs y tests con modificaciones anteriores permanecen sin alteración por este agente. No se prepararon cambios, no se hicieron commits ni push.

Estado Git observado antes de escribir esta memoria (incluye cambios ajenos y la reserva de tarea):
```text
## main...origin/main
 M .github/workflows/sync-prices.yml
 M agent_memory/CURRENT_STATE.md
 M agent_memory/DECISIONS.md
 M agent_memory/HANDOFF.md
 M agent_memory/TASKS.md
 M scripts/notify_telegram.py
 M scripts/scrapers/sync_verified_prices.py
 M tests/test_sync_outcome.py
?? agent_memory/history/2026-11-23_230207_Codex_GPT6_LEGAL-LORNAS-001.md
?? agent_memory/history/2026-11-26_191618_Codex_GPT6_HANDOFF_PREVIO_LEGAL-LORNAS-001.md
?? agent_memory/history/2026-11-26_191618_Codex_GPT6_N8N-HANDOFF-001.md
?? agent_memory/history/2026-11-26_205225_Codex_GPT6_N8N-SUSPEND-001.md
?? agent_memory/history/2026-11-26_2300_Antigravity_Gemini_GHA_SUPERVISOR_SYNC005.md
?? agent_memory/history/2026-11-27_001637_Codex_GPT6_AUDIT-ARCH-GAMMA-001.md
?? agent_memory/history/2026-11-27_001637_Codex_GPT6_PREVIO_AUDIT-ARCH-GAMMA-001.md
?? agent_memory/history/2026-11-27_001818_Codex_GPT6_AUDIT-ARCH-GAMMA-001_CIERRE.md
?? agent_memory/history/2026-11-28_1932_Antigravity_OpenCode.md
?? agent_memory/history/2026-11-28_2042_Antigravity_Gemini_PIPE-OPT-001.md
?? agent_memory/history/2026-11-28_2054_Antigravity_Gemini_GHA-SUPERVISOR-STAB-001.md
?? agent_memory/history/2026-11-28_215104_Codex_GPT6_PREVIO_BASELINE-SAFE-001.md
?? docs/ARCHITECTURE.md
?? docs/AUDIT_REPORT.md
?? docs/DATA_DICTIONARY.md
?? docs/DATA_PIPELINE.md
?? docs/PROJECT_STRUCTURE.md
?? docs/ROADMAP.md
?? docs/TECH_STACK.md
?? tests/test_notify_telegram.py
```
