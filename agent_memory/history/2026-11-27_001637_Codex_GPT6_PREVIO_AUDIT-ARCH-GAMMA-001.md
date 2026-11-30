# HANDOFF — GHA-SUPERVISOR-SYNC-005

- **Agente / herramienta:** Antigravity. **Modelo:** Gemini 3.8 Flash.
- **Fecha/hora de este relevo:** 2026-11-26T23:00:00-03:00 (America/Argentina/Salta).
- **ID y descripción:** GHA-SUPERVISOR-SYNC-005 — Reemplazo del supervisor n8n por supervisor nativo en GitHub Actions con alertas a Telegram, corrección de scrapers (Makro, La Anónima, Yaguar), sincronización general (11.443 precios frescos) y reconciliación histórica a 172.958 cotizaciones.
- **Estado:** COMPLETADO y desplegado en producción Vercel y GitHub Actions.
- **Rama / HEAD:** `main` · commit `39e7a25` (y commits anteriores `7cfdaee`, `3da3338`, `d58065c`).
- **Producción Vercel:** `https://radar-precios-neuquen.vercel.app` (HTTP 200, 12.806 productos activos y 9 cadenas con precios vigentes al 26/11/2026).

---

## 1. Trabajo Realizado en esta Sesión

### A. Diagnóstico y Corrección de Scrapers
1. **Makro (Recuperado al 100%):**
   - **Causa raíz:** Makro actualizó las ofertas de canasta básica en el pie de página (`valida ... del 26/11/2026 al 02/12/2026`), pero el webmaster dejó un encabezado estático de "31 de octubre" (`mlp-lista-precios__fecha`). El parser antiguo fallaba por considerar la lista vencida (>7 días).
   - **Solución:** Se amplió `parse_makro()` en `scripts/scrapers/sync_verified_prices.py` con soporte prioritario del rango legal activo del pie de página (Decisión D23).
   - **Resultado:** 36 precios frescos de canasta básica de Neuquén incorporados con fecha 26/11/2026.
2. **La Anónima (Desbloqueado en GitHub Actions):**
   - **Causa raíz:** En runners de GitHub Actions (Azure EE.UU.), Cloudflare devolvía HTTP 403 Forbidden por User-Agent y client hints obsoletos.
   - **Solución:** Se implementaron encabezados modernos de Google Chrome 131 sobre Windows 10 con client hints completos (`Sec-Ch-Ua`, `Sec-Fetch-*`, `Accept-Language: es-AR`).
   - **Resultado:** **Éxito total en GitHub Actions (Run #32)**. Pasó de 403 a HTTP 200 OK, recolectando **616 precios** directamente desde la nube.
3. **Yaguar (Operativo con preservación):**
   - Funciona 100% en ejecuciones locales (1.681 precios vigentes).
   - En GitHub Actions Cloud devuelve HTTP 403 por geobloqueo estricto de Cloudflare para IPs fuera de Argentina (`EZE`).
   - El sistema preserva íntegramente sus 1.681 cotizaciones en la web pública sin sobrescribirlas.

### B. Sincronización y Reconciliación Histórica (SYNC-005)
- **11.443 cotizaciones frescas recolectadas hoy** para las 9 cadenas de Neuquén.
- **Catálogo activo (`src/data/live-prices.json`):** 12.806 productos y 13.830 cotizaciones.
- **Reconciliación histórica (Reglas D7 y D17):** Se combinaron los 161.515 registros remotos de GitHub Actions con los 145.882 locales, alcanzando **172.958 cotizaciones acumuladas sin pérdida de datos** en `src/data/price-history.json.gz`.
- **Desglose de precios en producción:**
  - Coto: 7.203 precios
  - Yaguar: 1.681 precios
  - Cooperativa Obrera: 799 precios
  - La Anónima: 616 precios
  - Carrefour: 475 precios
  - Jumbo: 350 precios
  - ChangoMás: 190 precios
  - Vital: 93 precios
  - Makro: 36 precios
- **Build y Tests:** 54 tests Python OK, 35 tests Node PASS, `npm run build` exitoso (`index-nbUNb6OA.js`). Paridad byte a byte confirmada con `dist/data/live-prices.json`.
- **Deploy en Vercel:** Desplegado y verificado en vivo.

### C. Supervisor Nativo en GitHub Actions (Reemplazo de n8n)
- **Script creado:** `scripts/notify_telegram.py`. Analiza `live-prices.json`, diagnostica el estado de cada supermercado y envía el reporte formateado a Telegram mediante la API oficial.
- **Workflow integrado:** Se añadió el paso `Notificar estado por Telegram` con `if: always()` en `.github/workflows/sync-prices.yml`.
- **Secretos configurados en GitHub:**
  - `TELEGRAM_BOT_TOKEN`: Token oficial del bot `@visorradarbot`.
  - `TELEGRAM_CHAT_ID`: `1872456237`.
- **Verificación en producción:** Runs #31 y #32 ejecutados en GitHub Actions (`success`), enviando el reporte diario con éxito directamente al teléfono del usuario.

### D. Estado de n8n / Render
- El usuario solicitó apagar/suspender n8n en Render para eliminar problemas de OOM (512MB RAM), reactivaciones lentas y complejidad innecesaria.
- El relevo `N8N-SUSPEND-001` documentó el intento de suspensión y el estado en el que quedó el servicio.

---

## 2. Aclaración Fundamental de Alcance

1. **Indumentaria Lornas (TEMPORAL / NO ES PARTE DE RADAR DE PRECIOS):**
   Las rutas `/indumentaria-lornas/privacidad/`, `/condiciones/`, `/eliminar-datos/` y su WhatsApp son un alojamiento **estrictamente temporal** para la verificación de cuenta ante Meta Developers. **Una vez que Meta apruebe el número, serán eliminadas por completo del repositorio.**
2. **Supervisor Oficial:**
   El supervisor oficial del proyecto ahora corre **100% dentro de GitHub Actions** (gratuito, sin límite de 512MB de RAM y sin servidores externos).

---

## 3. Próximas Acciones y Pendientes

1. **Yaguar en GitHub Actions (Opcional):**
   - Actualmente 8 de 9 cadenas corren solas en GitHub Actions. Yaguar mantiene sus 1.681 precios y se actualiza localmente.
   - Si se desea automatizar Yaguar al 100% en la nube, opciones evaluadas:
     a) Configurar secreto `ARGENTINA_PROXY_URL` con un proxy residencial argentino para enrutar solo las consultas de Yaguar.
     b) Configurar un **GitHub Self-Hosted Runner** gratuito en la PC local de Neuquén para ejecutar el workflow diario con IP residencial.
2. **Completar suspensión de n8n en Render:**
   - Asegurarse de que el servicio `n8n.latest` en Render.com esté pausado/suspendido para evitar ejecuciones o avisos duplicados.
3. **Pendientes técnicos generales:**
   - `DATA-ANONIMA`: Evaluar persistencia de cookies preflight.
   - `DATA-JUMBO`: Profundizar validación de cobertura logística.
   - `SUPABASE`: Retirar código residual de sincronización si se mantiene JSON puro.
   - `UI-FRESH`: Homogeneizar textos de caducidad en interfaz (72h vs 168h).
