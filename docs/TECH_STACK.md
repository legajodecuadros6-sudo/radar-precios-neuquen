# TECH_STACK.md — Inventario tecnológico del Radar de Precios

> Documentación de solo lectura generada durante la auditoría integral.

## 1. Frontend

| Tecnología | Versión | Finalidad | Ubicación | Estado | Mantener / Actualizar / Sustituir |
|---|---|---|---|---|---|
| React | 18.3.1 | Interfaz de usuario | `src/` | Activo | Mantener |
| Vite | 6.1.0 | Build y servidor de desarrollo | `vite.config.ts`, `package.json` | Activo | Mantener |
| TypeScript | ~5.7.2 | Tipado estático | `tsconfig.json`, `src/*.ts(x)` | Activo | Mantener |
| Tailwind CSS | 3.4.17 | Estilos utilitarios | `tailwind.config.js`, `postcss.config.js` | Activo | Mantener |
| Leaflet / react-leaflet | 1.9.4 / 4.2.1 | Mapa de sucursales de Neuquén | `src/components/NeuquenMapModal.tsx` | Activo | Mantener |
| gsap | 3.15.0 | Animaciones de interfaz | `package.json` | Activo | Evaluar si se usa |
| recharts | 2.15.1 | Gráficos de historial de precios | `src/components/` | Activo | Mantener |
| html5-qrcode | 2.3.8 | Lector de códigos de barras | `src/components/BarcodeScannerModal.tsx` | Activo | Mantener |
| lucide-react | 0.475.0 | Iconografía | `src/components/` | Activo | Mantener |
| clsx / tailwind-merge | 2.1.1 / 3.0.1 | Utilidades de clases CSS | `package.json` | Activo | Mantener |

## 2. Backend / Pipeline de datos

| Tecnología | Versión | Finalidad | Ubicación | Estado | Mantener / Actualizar / Sustituir |
|---|---|---|---|---|---|
| Python | 3.12 | Scrapers y orquestador de precios | `scripts/scrapers/sync_verified_prices.py` | Activo | Mantener |
| GitHub Actions | — | CI/CD diario (cron 11:00 UTC) | `.github/workflows/sync-prices.yml` | Activo | Mantener (revisar semántica de éxito/fallo) |
| Vercel | — | Hosting y auto-deploy desde Git | `.vercel/project.json` | Activo | Mantener |
| Git | — | Versionado de datos y código | Repositorio local/origin | Activo | Mantener |

## 3. Base de datos y almacenamiento

| Tecnología | Versión | Finalidad | Ubicación | Estado | Mantener / Actualizar / Sustituir |
|---|---|---|---|---|---|
| JSON versionado (Git) | — | Fuente de verdad: precios y histórico | `src/data/live-prices.json`, `price-history.json.gz` | Activo | Mantener |
| gzip | — | Compresión del histórico (102 MB → 3,9 MB) | `price-history.json.gz` | Activo | Mantener |
| Supabase (PostgreSQL) | — | Lectura opcional fusionada; tablas supermarkets/products/price_observations/price_history con RLS | `src/lib/supabase.ts`, `scripts/supabase/schema.sql` | Configurado, datos estancados (7 productos, 14 obs, historial 0) | Decidir: reactivar escritura o retirar código residual |

## 4. Automatización y monitoreo

| Tecnología | Versión | Finalidad | Ubicación | Estado | Mantener / Actualizar / Sustituir |
|---|---|---|---|---|---|
| Telegram Bot API | — | Notificaciones de estado de sync | `scripts/notify_telegram.py`, GitHub Secrets | Activo | Mantener |
| n8n / Render | — | Supervisor externo (solicitado suspender, no confirmado) | — | Bloqueado / pendiente | Despublicar n8n o confirmar estado; no tocar Render |
| GitHub Secrets | — | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Repositorio GitHub | Activo | Rotar periódicamente |

## 5. Pruebas

| Tecnología | Versión | Finalidad | Ubicación | Estado |
|---|---|---|---|---|
| Python unittest | — | Pruebas del importador, calidad, sync outcome | `tests/test_*.py` | 54 OK |
| Node --test | .test.cjs | Calidad de datos, historial, catálogo, lector de códigos | `tests/*.test.cjs` | 35 pass |
| TypeScript tsc | --noEmit | Tipado | `tsconfig.json` | exit 0 |

## 6. Tecnologías evaluadas y NO incorporadas (justificación)

| Tecnología | Por qué no se incorpora ahora |
|---|---|
| Pandas / Polars | El pipeline actual con JSON + Python estándar es suficiente; se evaluaría en etapa de Data Science (10-11 del roadmap) |
| DuckDB | Consultas analíticas sobre histórico; innecesario con el volumen actual |
| Pydantic / Pytest | Python unittest cubre las necesidades actuales |
| PyMuPDF / Tesseract / OpenCV | No hay documentos PDF ni imágenes de precios que procesar |
| Plotly / Scikit-learn / XGBoost / MLflow | No hay modelos de ML ni análisis avanzado operativo; no justificado (prompt maestro §584) |
| Docker / Apache Airflow / OpenSRE | Sobreingeniería para el alcance actual; GitHub Actions cubre la orquestación |

## 7. Prioridad de incorporación (gratuita, sin tokens de IA)

1. Proxy residencial argentino / runner self-hosted: desbloquear Yaguar en runners de nube (geobloqueo EZE).
2. Despublicar n8n y liberar Render: eliminar gasto y supervisor fantasma; GHA + Telegram ya cubre la supervisión.
3. (Opcional, etapa 10+) Pandas o DuckDB para análisis de series de precios, solo cuando se inicie Data Science.
