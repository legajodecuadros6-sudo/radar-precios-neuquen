#!/usr/bin/env python3
"""
scripts/notify_telegram.py
Envía reporte y alertas de sincronización de Radar de Precios a Telegram.
Diseñado para ejecutarse al final del workflow de GitHub Actions.
"""

import os
import sys
import json
import time
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone, timedelta

def format_date_arg(iso_str):
    if not iso_str:
        return "Sin fecha"
    try:
        dt = datetime.fromisoformat(iso_str)
        # Convertir a hora de Argentina (UTC-3)
        dt_arg = dt.astimezone(timezone(timedelta(hours=-3)))
        return dt_arg.strftime('%d/%m/%Y %H:%M:%S hs (ART)')
    except Exception:
        return iso_str[:19]

def observation_is_usable(observation):
    """Mismas condiciones mínimas que priceIsUsable del frontend."""
    if not observation.get('is_verified') or observation.get('is_demo') or not observation.get('branch_id'):
        return False
    if observation.get('price_validation') == 'pending':
        return False
    price = observation.get('current_price')
    if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
        return False
    return str(observation.get('source_url') or '').startswith('https://')

def build_report():
    workflow_status = os.environ.get('WORKFLOW_STATUS', '').lower()
    run_url = os.environ.get('GITHUB_RUN_URL', '')
    url_footer = f"\n🔗 [Ver ejecución en GitHub Actions]({run_url})" if run_url else ""

    catalog_path = 'src/data/live-prices.json'
    if not os.path.exists(catalog_path):
        if workflow_status in ('failure', 'cancelled'):
            return (
                f"🚨 *Radar de Precios Neuquén — Alerta de Supervisor*\n"
                f"⚠️ *Falla crítica en el workflow de GitHub Actions*\n\n"
                f"El job finalizó con estado *{workflow_status.upper()}* antes de generar o actualizar el catálogo.\n"
                f"Revisar el registro de pruebas o compilación."
                + url_footer
            )
        return "⚠️ Error: No se encontró el archivo del catálogo (live-prices.json)."

    try:
        with open(catalog_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        return f"⚠️ Error al leer live-prices.json: {e}"

    stamp = data.get('last_attempt', '')
    products = data.get('products', [])
    observations = data.get('observations', [])
    sources = data.get('sources', {})

    total_prods = len(products)
    total_obs = len(observations)
    date_formatted = format_date_arg(stamp)

    # Evaluar estado global contra lo que la app puede mostrar (72 h; Makro 7 días)
    degraded = []
    incomplete = []

    chain_names = {
        'coto': 'Coto',
        'yaguar': 'Yaguar Mayorista',
        'cooperativa_obrera': 'Coope Obrera',
        'la_anonima': 'La Anónima',
        'carrefour': 'Carrefour',
        'jumbo': 'Jumbo',
        'changomas': 'ChangoMás',
        'vital': 'Vital Mayorista',
        'makro': 'Makro'
    }

    # Cantidad de precios que la app todavía muestra como vigentes.
    now = datetime.now(timezone.utc)
    fresh = {}
    for observation in observations:
        if not observation_is_usable(observation):
            continue
        try:
            observed = datetime.fromisoformat(str(observation.get('query_date')))
        except (TypeError, ValueError):
            continue
        limit = (7 * 24 if observation.get('supermarket_id') == 'makro' else 72) * 3600
        if 0 <= (now - observed).total_seconds() <= limit:
            chain = observation.get('supermarket_id')
            fresh[chain] = fresh.get(chain, 0) + 1

    lines_chains = []

    for key, name in chain_names.items():
        src = sources.get(key, {})
        status = src.get('status', 'pending')
        msg = src.get('message', '')
        fresh_count = fresh.get(key, 0)

        count_str = ""
        if ' precios consultados' in msg:
            count_str = f" ({msg.split(' precios')[0]} precios)"

        if status == 'ok':
            warn_count = len(src.get('warnings') or [])
            detail = f" · {warn_count} aviso(s)" if warn_count else ""
            lines_chains.append(f"• *{name}:* ✅ OK{count_str}{detail}")
        elif status == 'partial':
            warn_count = len(src.get('errors') or [])
            detail = f" · {warn_count} aviso(s)" if warn_count else ""
            lines_chains.append(f"• *{name}:* 🟡 Parcial{count_str}{detail}")
            incomplete.append(name)
        elif status == 'error':
            lines_chains.append(f"• *{name}:* 🔴 Error: {(msg or 'Fallo')[:60]}")
            degraded.append(name)
        elif status == 'pending':
            lines_chains.append(f"• *{name}:* ⚪ Pendiente")
            continue

        if fresh_count == 0:
            lines_chains[-1] += " · ⛔ sin precios vigentes"
            if name not in degraded:
                degraded.append(name)

    if degraded and incomplete:
        status_header = f"⚠️ *Atención: {len(degraded)} cadena(s) con error o sin precios vigentes · {len(incomplete)} con avisos*"
    elif degraded:
        status_header = f"⚠️ *Atención: {len(degraded)} cadena(s) sin precios vigentes o con error*"
    elif incomplete:
        status_header = f"🟡 *Sincronización incompleta: {len(incomplete)} cadena(s) con avisos*"
    else:
        status_header = "✅ *Sincronización completa (todas las cadenas con precios vigentes)*"

    run_url = os.environ.get('GITHUB_RUN_URL', '')
    url_footer = f"\n🔗 [Ver ejecución en GitHub Actions]({run_url})" if run_url else ""

    report = (
        f"🛰️ *Radar de Precios Neuquén*\n"
        f"{status_header}\n\n"
        f"📅 *Fecha:* {date_formatted}\n"
        f"📦 *Catálogo:* {total_prods:,} productos · {total_obs:,} cotizaciones\n\n"
        f"*Estado por Supermercado:*\n"
        + "\n".join(lines_chains)
        + url_footer
    )

    return report

def send_telegram(token, chat_id, message, max_retries=3, backoff_factor=1.0):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        'chat_id': chat_id,
        'text': message,
        'parse_mode': 'Markdown',
        'disable_web_page_preview': True
    }
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    
    last_err = None
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=15) as res:
                res_data = json.loads(res.read().decode('utf-8'))
                return res_data.get('ok', False)
        except urllib.error.HTTPError as err:
            last_err = err
            # 429 = Rate limit en Telegram; 500, 502, 503, 504 = transitorios
            if err.code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                sleep_time = backoff_factor * (2 ** attempt)
                time.sleep(sleep_time)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionResetError, OSError) as err:
            last_err = err
            if attempt < max_retries - 1:
                sleep_time = backoff_factor * (2 ** attempt)
                time.sleep(sleep_time)
                continue
            raise
    if last_err:
        raise last_err
    return False

def main():
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat_id = os.environ.get('TELEGRAM_CHAT_ID')

    report_text = build_report()
    print("=== REPORTE GENERADO ===")
    print(report_text)
    print("========================")

    if not token or not chat_id:
        print("[AVISO] Variables TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID no configuradas en el entorno. No se envía mensaje.")
        return 0

    try:
        print(f"[INFO] Enviando reporte a Telegram (Chat ID: {chat_id})...")
        success = send_telegram(token, chat_id, report_text)
        if success:
            print("[ÉXITO] Mensaje de Telegram enviado correctamente.")
        else:
            print("[ERROR] Telegram API devolvió respuesta no exitosa.")
    except Exception as e:
        print(f"[ERROR] No se pudo enviar el mensaje a Telegram: {e}")
        return 0

    return 0

if __name__ == '__main__':
    sys.exit(main())
