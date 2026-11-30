# HANDOFF — CI-GIT-PUBLISH-001

- Agente/herramienta: Codex desktop · modelo GPT-6 (familia indicada en sesión; variante no expuesta). Sin delegación en esta tarea.
- Fecha/hora: 2026-11-28T22:33:38.034290-03:00 · America/Argentina/Salta.
- Estado: **COMPLETADO — corrección de Git publicada y despliegue comprobado**. Primer run del workflow con esta corrección aún pendiente; Telegram y 403 no resueltos.
- Autorización del usuario: «Publicar la corrección de Git que quedó preparada, publica esto y despues continuamos». Solo ese bloque; no continuar automáticamente con Telegram, scraping, 403, n8n o modularización.
- Repositorio: `/home/rodrigo/Escritorio/ANTIGRAVITY/radar-precios` · main local/origin `eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b`. Remoto confirmado por ls-remote y API. Índice vacío. Único worktree, tareas previas completadas al inicio; cambios previos preservados.

## Publicación exacta

Commit [`eeedef0`](https://github.com/legajodecuadros6-sudo/radar-precios-neuquen/commit/eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b) — `fix(ci): detener guardado de precios ante fallos de Git`.

Incluye exclusivamente `.github/workflows/sync-prices.yml` y `tests/test_sync_git_workflow.py`. Publicado mediante `git push origin HEAD:main` sin fuerza.

El guardado exige main, consulta el SHA remoto antes del commit y falla explícitamente si fetch/push falla o main cambió. Sin rebase, autostash, reset ni reconciliación automática del histórico. Sin cambios en datos no crea commit ni hace push. Una carrera posterior al fetch se rechaza por Git sin forzar.

Antes del guardado conserva, mediante artifact propuesto `sync-diagnosis-${{ github.run_id }}-${{ github.run_attempt }}`, solo catálogo, histórico gzip y fuentes; retención de 7 días. Upload con if: always(). No es respaldo permanente ni garantía frente a cancelación/timeout/plataforma. Si falla ese paso, el guardado posterior se omite.

Se aplicó al índice únicamente `propuesta-publicable.patch`, contra la base publicada `60bec323c37b60330c8dccc733d31fb0cbbeb7d8`, y se verificaron nombres, contenido y árbol antes de commit. El YAML de trabajo conserva DOS adiciones previas sin publicar: paso extra de validación gzip/estructura y WORKFLOW_STATUS. No incluirlas inadvertidamente en el siguiente commit. Notify y test_notify no se modificaron ni publicaron.

## Pruebas y respaldo

Respaldo de publicación: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_222842_CI-GIT-PUBLISH-001`. Guarda archivos originales de trabajo/memoria, parche exacto, hashes del índice, verificación de GitHub/web y rollback del commit.

Respaldo de preparación y bundle: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_221137_CI-GIT-SAFE-001`. Se verificó completo su MANIFIESTO-FINAL.json antes de preparar el índice; los archivos locales coinciden con los probados. Evidencia anterior válida: 74 Python (66 existentes + 8 nuevos) en copia sin conexiones; 8 tests del bloque Git real también pasaron con la propuesta publicable limpia. PyYAML/Bash/diff-check OK. No se repitieron suites sin cambio de código. No atribuir las 5 pruebas de Telegram pendientes al commit.

Antes del push se clonó el commit local en `/tmp/radar-ci-publish-rollback-b663fbbr/repo` y se ejecutó `git revert --no-commit eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b`: árbol resultante exactamente igual al padre, catálogo/histórico/fuentes/branches intactos. Ver rollback-commit-comprobado.json. La reversión remota de producción no se ejecutó; quedó probado el mecanismo local del commit. Ante una futura reversión, revisar/aplicar/probar el revert; no restaurar un histórico viejo sobre precios posteriores.

Baseline íntegra/restaurador portable anterior: `/home/rodrigo/Escritorio/proyecto chat gpt curso IA /respaldos-radar/2026-11-28_214017_BASELINE-SAFE-001`. Respaldo y memoria privados, nunca subidos a GitHub. No se copiaron .env ni credenciales al commit o a la copia de pruebas.

## Resultado remoto comprobado

- GitHub confirma `eeedef0fcf9fd7228f85cc9bd9631bc3ba7ba42b` y exactamente dos archivos. origin/main y HEAD local coinciden; índice vacío.
- Estado Vercel asociado SUCCESS, “Deployment has completed”: https://vercel.com/radar-de-precios/radar-precios-neuquen/GjdqLCjUQ9REZsjSxC7qX1ZC9jxm. No se ejecutó deploy CLI adicional.
- Después del SUCCESS: GET de web, JS, CSS y catálogo HTTP 200. Assets públicos sin cambios: index-CWBzncdk.js e index-COKXWCMA.css.
- Catálogo público idéntico al original: SHA-256 `08f8381cee36d4297012027597bdb3608c0cb34a6f30c9b36fb773bb4bca6a14`; 12.872 productos, 13.912 observaciones; consulta 2026-11-28 15:38 ART. Historial original intacto (219.074 observaciones en baseline). No hay precios/fechas nuevas por esta publicación.
- API de GitHub reconoce workflow 398934037 `sync-prices.yml` como **active**. Cron diario sigue `0 11 * * *` = 08:00 Argentina, sujeto a cola de GitHub; dispatch manual se mantiene.
- No se lanzó dispatch ni scraping. Último run listado sigue 46176938141 con f45014b..., anterior a 37f6489, 60bec32 y este commit. El upload de artifact y guardado nuevo todavía no se han comprobado en una ejecución real.

La primera consulta filtrada in_progress devolvió recuento total 2 pero lista vacía; se revisaron después los diez runs más recientes y todos estaban terminados. No interpretar ese recuento aislado como dos procesos activos ni como diagnóstico del proyecto.

## Qué queda y próximo paso

1. Verificar el primer run automático o explícitamente autorizado con la corrección: pruebas, nuevos datos/histórico, artifact y commit. Publicación y tests locales no acreditan acceso a todos los supermercados ni éxito del workflow remoto completo.
2. Cuando el usuario continúe: corregir aviso Telegram de fallos con catálogo presente, luego política de reintentos/retry_after y duplicación por respuesta perdida. No activar nuevas recuperaciones ni enviar pruebas por iniciativa de este cierre.
3. 403 La Anónima/Yaguar pendientes; causa geográfica no probada, fix de cabeceras seguía presente. Coto omite ciertos fallos parciales en lógica heredada; investigar separado. Fuentes incompletas en datos actuales siguen siendo anteriores a los fixes; no afirmar resuelto sin nuevas observaciones.
4. n8n NDmaVtAgEiHTECG6: orden de suspensión del 26/11 vigente, no confirmada; no reactivar/probar por instrucciones históricas. Render y Supabase no tocados; su estabilidad/rol sigue pendiente. Lornas intacto. E2E/modularización/Data Science pendientes.
5. Preferencia expresa nueva del usuario: **no crear radar-precios-estudio/ ni ejercicios/notebooks/datos_de_prueba/informes del curso**. Fue una propuesta conceptual descartada para evitar confusión. No se creó esa carpeta ni se inició modularización.

## Memoria y Git al cierre

Actualizados localmente HANDOFF, CURRENT_STATE, TASKS, DECISIONS, LEARNINGS y snapshot `2026-11-28_223338_Codex_GPT6_CI-GIT-PUBLISH-001.md`; relevo anterior ya archivado íntegro en `2026-11-28_221855_Codex_GPT6_CI-GIT-SAFE-001.md`. No se hizo commit/push de memoria, historial interno, docs de auditoría ni backups.

Persisten cambios sin stage del YAML (solo dos adiciones previas), notify, cinco documentos de memoria, snapshots, siete docs de auditoría y test_notify nuevo. El nuevo test_sync_git_workflow ya está versionado en el commit publicado. Índice vacío. Ningún dato o archivo ajeno eliminado.
