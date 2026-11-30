# ROADMAP.md — Hoja de ruta de implementación del Radar de Precios

> Generada a partir del informe de auditoría (`docs/AUDIT_REPORT.md`, sección J). Las etapas se ejecutan solo con autorización explícita del usuario. No se ha implementado ninguna todavía.

## Orden obligatorio (prompt maestro §165-182)

1. Auditar y documentar la arquitectura actual. ✅ (esta entrega: `docs/`)
2. Identificar y corregir las causas de las actualizaciones incompletas.
3. Perfeccionar el Data Pipeline de Python.
4. Garantizar la sincronización con Supabase y el frontend.
5. Reforzar GitHub Actions como supervisor interno.
6. Simplificar n8n como supervisor externo.
7. Verificar seguridad y respaldos.
8. Realizar pruebas de extremo a extremo.
9. Organizar progresivamente la arquitectura modular.
10. Perfeccionar el dataset histórico.
11. Crear un laboratorio de Data Science.
12. Incorporar análisis avanzados e insights.
13. Entrenar y evaluar modelos de Machine Learning cuando esté justificado.
14. Desarrollar una plataforma de inteligencia de precios.

## Detalle por etapa

### Etapa 1 — Auditar y documentar (HECHA)
- **Objetivo:** comprender arquitectura, identificar errores, causas reales y hoja de ruta.
- **Tareas:** inventario de archivos, lectura de workflow/scrapers/servicios/datos, ejecución de pruebas, contraste memoria vs código.
- **Archivos afectados:** `docs/AUDIT_REPORT.md`, `docs/PROJECT_STRUCTURE.md`, `docs/ARCHITECTURE.md`, `docs/DATA_PIPELINE.md`, `docs/DATA_DICTIONARY.md`, `docs/TECH_STACK.md`, `docs/ROADMAP.md`, `agent_memory/*`.
- **Dependencias:** ninguna.
- **Prioridad:** crítica.
- **Tecnologías:** documentación Markdown.
- **Riesgos:** ninguno (solo lectura).
- **Pruebas:** contraste de evidencia contra código, Git, tests y datos.
- **Criterio de finalización:** informe entregado y HANDOFF actualizado.

### Etapa 2 — Corregir causas de actualizaciones incompletas
- **Objetivo:** que GitHub Actions no oculte fallos parciales y que los precios vencidos sean visibles.
- **Tareas:**
  a. Revisar `continue-on-error: true` en el paso `sync` de `.github/workflows/sync-prices.yml`.
  b. Revisar `report_sync_outcome()` en `sync_verified_prices.py`: que falle el workflow si alguna cadena activa devuelve `error` o si hay precios vencidos por ventana.
  c. Separar "parcial con advertencia" de "éxito pleno" en la notificación de Telegram.
  d. Añadir banner de caducidad por fuente en `CoveragePanel` (UI) cuando una fuente supera 72 h / 168 h.
- **Archivos afectados:** `.github/workflows/sync-prices.yml`, `scripts/scrapers/sync_verified_prices.py`, `src/utils/dataQuality.ts`, componentes UI.
- **Dependencias:** autorización del usuario para modificar CI y UI.
- **Prioridad:** crítica.
- **Tecnologías:** GitHub Actions, Python, TypeScript/React.
- **Riesgos:** cambiar la semántica de éxito de CI puede alterar notificaciones existentes y flujos de despliegue.
- **Pruebas:** simular fallo de una fuente y verificar que el workflow marque fallo; verificar banner de caducidad.
- **Criterio de finalización:** GHA distingue éxito pleno de parcial con advertencia; precios vencidos son visibles y alertados.

### Etapa 3 — Perfeccionar el Data Pipeline de Python
- **Objetivo:** recuperar La Anónima y Yaguar en runners de nube; reducir errores de identidad de producto.
- **Tareas:**
  a. Proxy residencial argentino o runner self-hosted para Yaguar (geobloqueo Cloudflare fuera de EZE).
  b. Mantener User-Agent Chrome 131 + Client Hints para La Anónima (ya resuelto localmente, pendiente en nube).
  c. Revisar el guard de identidad por EAN: permitir ID por cadena cuando la presentación (unidad/net_content) difiera, en lugar de descartar.
  d. Aumentar páginas/límite de Coto para reducir recortes (83 errores de tope de página).
- **Archivos afectados:** `scripts/scrapers/sync_verified_prices.py`.
- **Dependencias:** acceso de red, autorización del usuario.
- **Prioridad:** alta.
- **Tecnologías:** Python, red.
- **Riesgos:** fallos externos persistentes (403, geobloqueo).
- **Pruebas:** pruebas de scraping en vivo; verificar que 9 cadenas entreguen datos o declaren error claramente.
- **Criterio de finalización:** 9 cadenas con datos o error declarado claramente; sin fallos silenciosos.

### Etapa 4 — Garantizar sincronización con Supabase y el frontend
- **Objetivo:** definir si Supabase se reactiva como escritura o se retira el código residual de lectura.
- **Tareas:**
  a. Decisión del usuario (D20 pendiente): reactivar sincronización bidireccional o retirar código residual.
  b. Si se reactúa: implementar escritura efectiva desde GHA a Supabase (products, price_observations) con verificación de escritura.
  c. Si se retira: limpiar `src/lib/supabase.ts`, `productService.mergeCloudData`, referencias en UI.
- **Archivos afectados:** `src/lib/supabase.ts`, `src/services/productService.ts`, `scripts/supabase/schema.sql`, `sync_migration.sql`.
- **Dependencias:** decisión del usuario; credenciales Supabase.
- **Prioridad:** media.
- **Tecnologías:** Supabase/PostgreSQL, TypeScript.
- **Riesgos:** datos desfasados; confusión sobre fuente de verdad.
- **Pruebas:** verificar REST count=exact de las 4 tablas; verificar que no se sobrescriban observaciones más recientes.
- **Criterio de finalización:** decisión documentada y aplicada; fuente de verdad clara.

### Etapa 5 — Reforzar GitHub Actions como supervisor interno
- **Objetivo:** validación del pipeline, detección de errores por supermercado, reintentos controlados, protección de precios anteriores, notificaciones por Telegram.
- **Tareas:**
  a. Reintentos controlados por fuente en caso de fallo transitorio.
  b. Clasificación de resultados por cadena (ok / partial / error) visible en el resumen de GitHub y Telegram.
  c. Protección de precios anteriores: nunca sobrescribir; merge append-only ya implementado, verificar.
  d. Recuperación de errores conocidos (403, recortes de página).
- **Archivos afectados:** `.github/workflows/sync-prices.yml`, `scripts/notify_telegram.py`, `scripts/scrapers/sync_verified_prices.py`.
- **Dependencias:** etapa 2.
- **Prioridad:** media.
- **Tecnologías:** GitHub Actions, Python, Telegram.
- **Riesgos:** sobrecarga de CI; notificaciones ruidosas.
- **Pruebas:** ejecutar workflow con fallos simulados; verificar reporte diario en Telegram.
- **Criterio de finalización:** reporte diario confiable y clasificable por fuente.

### Etapa 6 — Simplificar n8n como supervisor externo
- **Objetivo:** despublicar el supervisor n8n `NDmaVtAgEiHTECG6` o confirmar su estado; liberar Render si corresponde.
- **Tareas:**
  a. Recuperar acceso a n8n y despublicar el workflow principal (conservar nodos y credenciales).
  b. Verificar que no hay ejecuciones en curso.
  c. No suspender Render ni cambiar GitHub Actions ni precios ni scrapers.
- **Archivos afectados:** ninguno del repositorio (registro en `agent_memory/`).
- **Dependencias:** acceso a n8n.
- **Prioridad:** media.
- **Tecnologías:** n8n, Render.
- **Riesgos:** supervisor fantasma ejecutándose; gasto en Render (512 MB).
- **Pruebas:** verificar estado Published/Unpublished en n8n.
- **Criterio de finalización:** n8n despublicado o estado confirmado y documentado.

### Etapa 7 — Verificar seguridad y respaldos
- **Objetivo:** auditar RLS, permisos, exposición de claves, GitHub Secrets, variables de entorno, tokens, credenciales de Telegram, service_role de Supabase.
- **Tareas:**
  a. Verificar que no se impriman ni guarden tokens en memoria ni logs.
  b. Auditar políticas RLS de Supabase (lectura pública en las 4 tablas).
  c. Verificar respaldos y procedimiento de restauración.
  d. Rotar GitHub Secrets si es necesario.
- **Archivos afectados:** ninguno del código (registro de hallazgos en `docs/AUDIT_REPORT.md` H9).
- **Dependencias:** acceso a GitHub Secrets y Supabase.
- **Prioridad:** media.
- **Tecnologías:** GitHub Secrets, Supabase RLS.
- **Riesgos:** exposición de credenciales.
- **Pruebas:** revisar que no se expongan valores de credenciales en informes ni logs.
- **Criterio de finalización:** informe de seguridad sin hallazgos de exposición de credenciales.

### Etapa 8 — Pruebas de extremo a extremo
- **Objetivo:** reconstruir y documentar el recorrido real precio → usuario.
- **Tareas:**
  a. Seleccionar cotizaciones representativas y rastrear: fuente → recolectado → transformado → almacenado → mostrado.
  b. Comparar precio en la fuente vs precio mostrado en la app.
  c. Verificar que los datos vencidos no participen en comparaciones vigentes.
- **Archivos afectados:** `tests/` (nuevas pruebas E2E, solo lectura).
- **Dependencias:** etapas 2-4.
- **Prioridad:** media.
- **Tecnologías:** pruebas de solo lectura contra datos reales.
- **Riesgos:** ninguno (solo lectura).
- **Pruebas:** recorrido documentado y verificado con cotizaciones reales.
- **Criterio de finalización:** recorrido E2E documentado para al menos un producto por cadena.

### Etapa 9 — Arquitectura modular progresiva
- **Objetivo:** facilitar mantenimiento y aprendizaje sin romper imports.
- **Tareas:**
  a. Reorganizar progresivamente: `data_collection/`, `data_engineering/`, `data_storage/`, `datasets/`, `data_analysis/`, `price_intelligence/`, `monitoring/`, `security/`.
  b. Mantener imports funcionales y rutas absolutas corregidas (ej. `run_all_scrapers.py` tiene rutas externas al proyecto).
- **Archivos afectados:** `src/`, `scripts/`.
- **Dependencias:** etapa 8.
- **Prioridad:** baja (progresiva).
- **Tecnologías:** Python, TypeScript.
- **Riesgos:** romper imports relativos y rutas absolutas.
- **Pruebas:** tests de integración.
- **Criterio de finalización:** estructura modular funcionando con tests verdes.

### Etapa 10 — Perfeccionar el dataset histórico
- **Objetivo:** optimizar el histórico gzip y considerar lazy load del catálogo.
- **Tareas:**
  a. Evaluar mover `live-prices.json` y `price-history.json.gz` a `public/data/` con fetch lazy (H3: bundle ya pesa 12,5 MB / live-prices 13,6 MB).
  b. Verificar que el histórico sobreviva a actualizaciones.
- **Archivos afectados:** `public/data/`, `scripts/build-history.mjs`, `src/data/`.
- **Dependencias:** etapa 8.
- **Prioridad:** alta (el bundle ya es grande).
- **Tecnologías:** JavaScript/Node, JSON, gzip.
- **Riesgos:** UX en móvil 3G si el bundle sigue creciendo.
- **Pruebas:** verificar tamaño del bundle y tiempo de carga.
- **Criterio de finalización:** histórico accesible sin inflar el bundle del cliente.

### Etapas 11-14 — Data Science, ML y plataforma de inteligencia
- Solo cuando esté justificado (prompt maestro §584): priorizar herramientas gratuitas y sin tokens de IA.
- 11. Laboratorio de Data Science (notebooks, análisis exploratorio).
- 12. Análisis avanzados e insights (evolución de precios, estadísticas).
- 13. Modelos de ML solo si hay dataset suficiente y justificación de negocio.
- 14. Plataforma de inteligencia de precios (recomendaciones, alertas de ahorro).
