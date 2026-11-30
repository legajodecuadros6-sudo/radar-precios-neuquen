# HANDOFF — PUBLISH-SAFE-001

- Agente/herramienta: Codex desktop · modelo GPT-6 (familia indicada en sesión; variante no expuesta). Dos revisiones delegadas de solo lectura: scraper/pruebas y CI/Telegram.
- Fecha/hora: 2026-11-28T22:05:46.755140-03:00 · America/Argentina/Salta.
- Estado: **COMPLETADO — publicación selectiva comprobada**. Los cambios pendientes del supervisor se excluyeron por fallos funcionales; no se afirma que todos los pendientes estén resueltos.
- Autorización: usuario «si ya es seguro publicalos». Se publicó exclusivamente el subconjunto revisado y probado, con respaldo y reversión de commit comprobada.
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · rama `main` · HEAD local/remoto `60bec323c37b60330c8dccc733d31fb0cbbeb7d8`. Índice vacío al cierre. Único worktree y ninguna tarea concurrente vigente observada; los revisores no modificaron archivos.

## Qué se publicó y para qué

Commit [`60bec32`](https://github.com/legajodecuadros6-sudo/radar-precios-neuquen/commit/60bec323c37b60330c8dccc733d31fb0cbbeb7d8) — `fix(sync): validar importes y reintentar consultas temporales`.

Solamente `scripts/scrapers/sync_verified_prices.py` y `tests/test_sync_outcome.py`: hasta **3 intentos totales** (2 reintentos) por petición, con esperas acotadas ante 429/5xx y fallos de conexión; validación de precios finitos positivos entre $0,50 y $5.000.000 tras convertir centavos cuando corresponde. Las rutas, cabeceras y condiciones regionales se mantienen; el merge y la escritura del historial no se cambiaron.

La revisión encontró que un fallback incidental nuevo en ChangoMás aceptaba productos sin `name` ni `productName`. Se excluyó restaurando la expresión anterior `sku.get('name') or product['productName']`. Se probó que ese EAN nuevo no se acepta ni se persiste y que la fuente queda en error conservando los datos previos. No se agregó una nueva política general de nombres.

## Qué NO se publicó y por qué

Se conservaron byte a byte como cambios locales previos: `.github/workflows/sync-prices.yml`, `scripts/notify_telegram.py` y el archivo nuevo `tests/test_notify_telegram.py`.

1. `git pull --rebase origin main || true` oculta fallos de rebase/red/cambios sin preparar y continúa hacia push. No es un mecanismo de concurrencia comprobado y puede impedir publicar datos nuevos. No hay force-push.
2. La nueva alerta solo usa `WORKFLOW_STATUS` si no existe catálogo. Como el checkout trae uno versionado, un fallo de tests/build/push podría generar un resumen basado en datos anteriores, incluso de éxito. La prueba existente solo cubre fallo SIN catálogo.
3. Los reintentos de Telegram no respetan `retry_after` y pueden duplicar un mensaje cuando se pierde la respuesta tras enviarlo. No hay deduplicación.

El YAML y notificador remotos permanecen como estaban. Las adiciones de validación/artefacto tampoco se publicaron separadamente: pertenecen a ese conjunto pendiente. Deben corregirse y probarse en un bloque posterior antes de considerarlo funcionalmente completo. No se tocaron nodos, publicación ni ejecución de n8n; tampoco Render o Supabase.

## Respaldo y reversión comprobada

- Baseline íntegra anterior: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001`. Contiene árbol, datos, bundle Git, dependencias y recuperación local de 155 archivos comprobada. Configuración privada separada: nunca subir.
- Respaldo/evidencia de esta publicación: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_215748_PUBLISH-SAFE-001`. Incluye originales de los cinco archivos revisados, parche exacto publicado, logs, pruebas de regresión, verificación remota y estado de despliegue. Ninguna carpeta de respaldo se subió a GitHub.
- Antes del push se clonó el commit local en `/tmp/radar-rollback-publicacion-2swtc4b2/repo` y se ejecutó `git revert --no-commit 60bec323c37b60330c8dccc733d31fb0cbbeb7d8`. El árbol resultante coincidió **exactamente** con el árbol de `b0dc2219b1cd5c3665e94728e13ce7d222546c40`; catálogo, histórico y estado de fuentes intactos. Prueba: `rollback-commit-comprobado.json`.
- Reversión de este cambio de código: preparar `git revert 60bec323c37b60330c8dccc733d31fb0cbbeb7d8`, revisar y probar antes de publicar. Solo afecta esos dos archivos; no restaurar un histórico antiguo sobre observaciones posteriores. No usar reset/clean ni tar sobre el original.
- No se ejecutó rollback de GitHub/Vercel en producción. Está comprobado el parche inverso local, no una operación de recuperación remota de datos.

## Pruebas de la versión exacta publicada

En `/tmp/radar-publicar-seguro-ktxg80rd/radar-precios`, clonada del bundle con SOLO el par seleccionado, dependencias restauradas y sin `.env`:

- `/usr/bin/python3 <respaldo>/unittest-sin-red.py`: **66/66 OK**, audit hook bloquea red. Son cinco menos que la baseline de 71 porque la prueba de Telegram no forma parte del commit.
- Node v22.23.4, `node --require <respaldo>/no-network.cjs tests/<archivo>.test.cjs`: **35/35** subtests (9 barcode, 2 carga de catálogo, 19 calidad, 5 historia).
- `node --require <guard> node_modules/typescript/bin/tsc --noEmit`: OK.
- `NODE_OPTIONS='--require="<ruta guard>"' npm run build`: OK; catálogo de dist idéntico al fuente. Advertencia de tamaño del bundle existente, sin error de compilación.
- `gzip -t src/data/price-history.json.gz`: OK.
- Prueba conductual adicional con fixture ChangoMás y mocks: `main --source changomas --mas-terms aceite` no acepta producto sin nombre, exit 1 y conserva producto, observación e historial de control. Sin scraping ni escritura real.
- Primer intento de build falló antes de compilar por una ruta con espacios mal citada en NODE_OPTIONS del guard de pruebas. Se corrigió solo el comando de comprobación; el build posterior pasó. Ambos logs conservados. No era fallo del producto.

Comandos, hashes y logs completos en `procedimiento-verificacion.py`, `verificacion-candidato.json` y `*.log` dentro del respaldo. No se instalaron dependencias ni se volvieron a ejecutar suites que ya habían pasado tras corregir la ruta del guard.

## Resultado público verificado

GitHub confirmó el commit y exactamente dos archivos. `origin/main` coincide con `60bec323c37b60330c8dccc733d31fb0cbbeb7d8`. El estado Vercel asociado al commit es SUCCESS, “Deployment has completed”: https://vercel.com/radar-de-precios/radar-precios-neuquen/AgEP9RWtarTUhLEPtwjn52wxBGaS . No se ejecutó un deploy CLI adicional.

Después de ese SUCCESS se verificaron por GET la web, JS, CSS y catálogo: todos HTTP 200. Assets públicos siguen `/assets/index-CWBzncdk.js` y `/assets/index-COKXWCMA.css`, coherente con que no se modificó frontend. Ver `verificacion-post-despliegue.json`.

Catálogo público y original intactos: SHA-256 `08f8381cee36d4297012027597bdb3608c0cb34a6f30c9b36fb773bb4bca6a14`, **12.872 productos / 13.912 observaciones**, última consulta 28/11 15:38 ART. Historial original conservado (219.074 observaciones en la baseline). No se publicaron nuevas fechas ni precios.

No se disparó una sincronización manual. El workflow sigue cron diario `0 11 * * *` (08:00 Argentina, ejecución sujeta a cola de GitHub) y dispatch manual. Último run observado `46176938141` todavía usó `f45014b...`, anterior al fix `37f6489` y a esta publicación. El primer run nuevo queda pendiente; publicar código no acredita que los sitios externos permitan el acceso.

## Pendientes y límites vigentes

1. Verificar el primer run con código actualizado: precios nuevos preservando histórico, presentación/paginación y estado por fuente. No asumir que los mensajes de “actualización incompleta” desaparecieron: los datos publicados todavía son los anteriores.
2. Corregir y probar el conjunto CI/Telegram diferido, incluyendo concurrencia y reporte de fallos con catálogo presente. Conservar la política de reintentos acotados y evitar duplicados de notificación.
3. La Anónima/Yaguar siguen con 403 en la última consulta. No se probó causa geográfica ni eliminación de la modificación de cabeceras; esta publicación no lo resuelve. No implementar proxy ni nueva infraestructura sin revisar evidencia.
4. Los reintentos del scraper no cubren errores al leer/decodificar el cuerpo después de `urlopen`, ni `Retry-After`. `collect_coto` ya omitía ciertos errores parciales antes de este commit; investigar por separado. Sin garantías de éxito de cada supermercado.
5. n8n `NDmaVtAgEiHTECG6`: orden de suspensión del 26/11 sigue vigente; suspensión todavía sin confirmación por el bloqueo de control anterior. No activar/probar/publicar por órdenes históricas. Render no fue examinado ni modificado en esta tarea; no inferir su estabilidad de estas pruebas.
6. Decisión de rol de Supabase, E2E, modularización y Data Science siguen pendientes. Lornas sin cambios.

## Memoria y cambios locales

Actualizados localmente HANDOFF, CURRENT_STATE, TASKS, DECISIONS y LEARNINGS. Relevo anterior idéntico ya conservado en `2026-11-28_215104_Codex_GPT6_BASELINE-SAFE-001.md`. Snapshot de este relevo: `2026-11-28_220546_Codex_GPT6_PUBLISH-SAFE-001.md`. Memoria interna, docs de auditoría y respaldos no incluidos en el commit ni enviados.

Cambios Git restantes: YAML, notify y sus pruebas nuevas; cinco documentos de memoria; snapshots locales y siete docs de auditoría previos. Índice vacío. Ningún archivo ajeno eliminado ni descartado.
