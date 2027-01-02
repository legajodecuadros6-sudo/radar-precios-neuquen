"""Catálogo operativo de Radar. Cada publicación es una transacción completa."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlsplit

import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'scrapers'))
from sync_verified_prices import SNAPSHOT, atomic_json, freshness_hours, observation_is_usable

WARNING_BYTES = 400_000_000
STOP_BYTES = 450_000_000


def check_size(conn):
    size, = conn.execute("select pg_database_size(current_database())").fetchone()
    print(f'Base PostgreSQL: {size / 1_000_000:.2f} MB')
    if size >= STOP_BYTES:
        raise ValueError('Publicación detenida por el margen de seguridad de 450 MB.')
    if size >= WARNING_BYTES:
        print('::warning::La base de Radar alcanzó 400 MB.')


def load_current(conn):
    meta = conn.execute('select last_attempt, sources, branches from public.radar_sync where id=1').fetchone()
    if not meta:
        return None
    stamp, sources, branches = meta
    return {
        'last_attempt': stamp.isoformat(), 'branches': branches, 'sources': sources,
        'products': [r[0] for r in conn.execute('select payload from public.radar_products order by id')],
        'observations': [r[0] for r in conn.execute('select payload from public.radar_prices order by id')]
    }


def publish(conn, data):
    conn.execute('select pg_advisory_xact_lock(731052)')
    check_size(conn)
    stamp = datetime.fromisoformat(data['last_attempt'])
    previous = conn.execute('select last_attempt from public.radar_sync where id=1').fetchone()
    if previous and stamp < previous[0]:
        raise ValueError('Hay una actualización más reciente en Supabase.')
    now = datetime.now(timezone.utc)
    if not data['observations'] or not data['products'] or stamp > now:
        raise ValueError('Catálogo vacío o con fecha futura.')
    for obs in data['observations']:
        age = now - datetime.fromisoformat(obs['query_date'])
        if not observation_is_usable(obs) or not timedelta() <= age <= timedelta(hours=freshness_hours(obs['supermarket_id'])):
            raise ValueError('Se rechazó una cotización vencida o sin verificar.')
    conn.execute('create temporary table incoming_products (like public.radar_products including constraints) on commit drop')
    conn.execute('create temporary table incoming_prices (like public.radar_prices including constraints) on commit drop')
    with conn.cursor() as cursor:
        with cursor.copy('copy incoming_products (id,payload) from stdin') as copy:
            for product in data['products']:
                copy.write_row((product['id'], Jsonb(product)))
        with cursor.copy('copy incoming_prices (id,product_id,chain,branch_id,channel,observed_at,price,payload) from stdin') as copy:
            for obs in data['observations']:
                copy.write_row((obs['id'], obs['product_id'], obs['supermarket_id'], obs['branch_id'],
                                obs['channel'], obs['query_date'], obs['current_price'], Jsonb(obs)))
    conn.execute('create unique index on incoming_products(id)')
    conn.execute('create unique index on incoming_prices(id)')
    conn.execute('''insert into public.radar_products as old select * from incoming_products
        on conflict (id) do update set payload=excluded.payload
        where old.payload is distinct from excluded.payload''')
    conn.execute('''delete from public.radar_prices p where not exists
        (select from incoming_prices i where i.id=p.id)''')
    conn.execute('''insert into public.radar_prices as old select * from incoming_prices
        on conflict (id) do update set product_id=excluded.product_id, chain=excluded.chain,
        branch_id=excluded.branch_id, channel=excluded.channel, observed_at=excluded.observed_at,
        price=excluded.price, payload=excluded.payload
        where old.payload is distinct from excluded.payload and old.observed_at <= excluded.observed_at''')
    conn.execute('''delete from public.radar_products p where not exists
        (select from incoming_products i where i.id=p.id)''')
    for name in ('products', 'prices'):
        different, = conn.execute(f'''select exists(
            select 1 from public.radar_{name} p full join incoming_{name} i using (id)
            where p.payload is distinct from i.payload)''').fetchone()
        if different:
            raise ValueError(f'Falló la verificación de {name}.')
    conn.execute('''insert into public.radar_sync values (1,%s,%s,%s,%s,%s,%s)
        on conflict (id) do update set last_attempt=excluded.last_attempt, revision=excluded.revision,
        products=excluded.products, prices=excluded.prices, sources=excluded.sources, branches=excluded.branches''',
        (stamp, uuid4(), len(data['products']), len(data['observations']), Jsonb(data['sources']), Jsonb(data['branches'])))
    check_size(conn)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['init', 'read', 'publish'])
    args = parser.parse_args()
    url = os.environ.get('SUPABASE_DB_URL', '')
    endpoint = urlsplit(url)
    project = 'rekuybkmsimxacredmrw'
    direct = endpoint.hostname == f'db.{project}.supabase.co'
    pooled = (endpoint.hostname or '').endswith('.pooler.supabase.com') and (
        endpoint.username or '').endswith('.' + project)
    if not (direct or pooled):
        sys.exit('Se requiere la conexión PostgreSQL del proyecto radar-precios-neuquen.')
    with psycopg.connect(url, sslmode='require', connect_timeout=20, prepare_threshold=None) as conn:
        if args.action == 'init':
            conn.execute(Path(__file__).with_suffix('.sql').read_text())
        elif args.action == 'read':
            conn.execute('set transaction isolation level repeatable read')
            check_size(conn)
            if conn.execute("select to_regclass('public.radar_sync')").fetchone()[0] is None:
                conn.execute(Path(__file__).with_suffix('.sql').read_text())
            data = load_current(conn)
            if data:
                atomic_json(SNAPSHOT, data)
        else:
            publish(conn, json.loads(SNAPSHOT.read_text()))


if __name__ == '__main__':
    try:
        main()
    except psycopg.Error as exc:
        sys.exit(f'Falló PostgreSQL ({exc.sqlstate or type(exc).__name__}). Revisar conexión, permisos y esquema.')
