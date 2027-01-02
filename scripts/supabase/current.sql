-- Las tablas iniciales de la aplicación son independientes de este catálogo.
create table if not exists public.radar_products (
    id text primary key,
    payload jsonb not null check (payload->>'id' = id)
);
create table if not exists public.radar_prices (
    id text primary key,
    product_id text not null references public.radar_products(id),
    chain text not null,
    branch_id text not null,
    channel text not null,
    observed_at timestamptz not null,
    price numeric not null check (price > 0),
    payload jsonb not null,
    unique (product_id, branch_id, channel),
    check (payload->>'id' = id and payload->>'product_id' = product_id),
    check (payload->>'is_verified' = 'true' and payload->>'source_url' like 'https://%')
);
create table if not exists public.radar_sync (
    id integer primary key check (id = 1),
    last_attempt timestamptz not null,
    revision uuid not null,
    products integer not null check (products > 0),
    prices integer not null check (prices > 0),
    sources jsonb not null,
    branches jsonb not null
);
alter table public.radar_products enable row level security;
alter table public.radar_prices enable row level security;
alter table public.radar_sync enable row level security;
revoke all on public.radar_products, public.radar_prices, public.radar_sync from public, anon, authenticated;
grant select on public.radar_products, public.radar_prices, public.radar_sync to anon, authenticated;
drop policy if exists radar_read on public.radar_products;
drop policy if exists radar_read on public.radar_prices;
drop policy if exists radar_read on public.radar_sync;
create policy radar_read on public.radar_products for select to anon, authenticated using (true);
create policy radar_read on public.radar_prices for select to anon, authenticated using (true);
create policy radar_read on public.radar_sync for select to anon, authenticated using (true);
