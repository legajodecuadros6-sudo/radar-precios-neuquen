import { Product, PriceObservation } from '../types';
import { INITIAL_PRODUCTS, INITIAL_PRICE_OBSERVATIONS } from '../data/database';
import snapshot from '../data/live-prices.json';
import { supabase, isSupabaseConfigured } from '../lib/supabase';
import { mapSupermarketId, mergePrices, productUnitPrice } from '../utils/dataQuality';

import { catalogCategory, productImage } from '../utils/catalogViews';
export const presentProduct = (p: Product): Product => ({ ...p, category: catalogCategory(p), image_url: productImage(p) });

type Row = Record<string, any>;
export interface DataFetchResult {
  products: Product[];
  observations: PriceObservation[];
  sources?: Record<string, any>;
  isLiveCloud: boolean;
  message: string;
  excluded?: { products: number; prices: number };
}

export function buildRadarData(snap: { products?: any[]; observations?: any[]; sources?: Record<string, any> }): DataFetchResult {
  const rawProducts = snap?.products || [];
  const rawObservations = snap?.observations || [];
  return {
    products: [
      ...INITIAL_PRODUCTS.filter(p => !p.ean || !rawProducts.some((real: any) => 'ean' in real && real.ean === p.ean)).map(p => ({ ...p, ean_aliases: [] })),
      ...(rawProducts as Product[])
    ].map(presentProduct),
    observations: mergePrices(
      INITIAL_PRICE_OBSERVATIONS.map(o => ({ ...o, is_verified: false, notes: 'Registro anterior sin trazabilidad suficiente' })),
      rawObservations as PriceObservation[]
    ),
    sources: snap?.sources,
    isLiveCloud: false,
    message: 'Última importación guardada. Cada precio indica su fuente y fecha.'
  };
}

// Retain historical source files, but never treat their hardcoded prices as fresh evidence.
export const localData: DataFetchResult = buildRadarData(snapshot);

export function mergeCloudData(productRows: Row[], priceRows: Row[], branchRows: Row[], baseData: DataFetchResult = localData): DataFetchResult {
  const products = new Map(baseData.products.map(p => [p.id, p]));
  const ids = new Map<string, string>();
  const excluded = { products: 0, prices: 0 };
  for (const row of productRows) {
    if (!row.id || !row.name) { excluded.products++; continue; }
    const existing = products.get(row.id);
    // Legacy cloud units conflict with EANs in the test catalog: never merge by EAN alone.
    if (existing) { ids.set(row.id, existing.id); continue; }
    const product: Product = {
      id: String(row.id), name: String(row.name), brand: String(row.brand || 'Sin marca'),
      category: row.category || 'Almacén', ean: row.ean || undefined, ean_aliases: [],
      image_url: row.image_url && !row.image_url.includes('unsplash.com') ? row.image_url : '',
      unit_measure: row.unit_measure || 'unidad', net_content_number: Number(row.net_content_number) || 1,
      net_content_str: row.net_content_str || row.unit || 'Unidad', description: row.description
    };
    // A duplicate barcode with conflicting product identity is quarantined until reviewed.
    if (product.ean && [...products.values()].some(p => p.ean === product.ean)) { excluded.products++; continue; }
    products.set(product.id, presentProduct(product)); ids.set(row.id, product.id);
  }
  const observations: PriceObservation[] = [];
  for (const row of priceRows) {
    const pid = ids.get(row.product_id), product = pid ? products.get(pid) : undefined;
    const branch = branchRows.find(b => b.id === row.supermarket_id);
    const chain = mapSupermarketId(branch?.brand || row.supermarket_id || '');
    const regular = Number(row.regular_price), price = row.offer_price == null ? regular : Number(row.offer_price);
    if (!product || !chain || !Number.isFinite(price) || price <= 0 || row.in_stock === false) { excluded.prices++; continue; }
    observations.push({
      id: String(row.id), product_id: product.id, supermarket_id: chain,
      branch_id: row.branch_id || branch?.id, branch_name: branch?.branch_name || row.supermarket_id,
      branch_address: row.branch_address || branch?.address, regular_price: regular || price, current_price: price,
      ...productUnitPrice(price, product), query_date: row.observed_at || row.updated_at || '',
      source_url: row.source_url || '', source_name: row.source_name,
      is_verified: row.is_verified === true && Boolean(row.source_url), is_demo: row.is_demo === true,
      channel: row.channel, min_quantity: Number(row.min_quantity) || 1, quantity_multiple: Number(row.quantity_multiple) || 1,
      promo_condition: row.promo_condition || undefined
    });
  }
  return { products: [...products.values()], observations: mergePrices(baseData.observations, observations), sources: baseData.sources, isLiveCloud: true, excluded, message: 'Catálogo consultado. La conexión no garantiza precios vigentes.' + (excluded.products || excluded.prices ? ` Se excluyeron ${excluded.products} productos y ${excluded.prices} cotizaciones por identidad sin confirmar, datos incompletos o falta de disponibilidad.` : '') };
}

let cachedRadarData: DataFetchResult | null = null;
let pendingFetch: Promise<DataFetchResult> | null = null;

type Snapshot = {
  products: Product[];
  observations: PriceObservation[];
  sources?: Record<string, unknown>;
};

async function readCatalogRows(table: string, expected: number) {
  const rows = [];
  while (rows.length < expected) {
    const { data, error } = await supabase!.from(table).select('payload')
      .order('id').range(rows.length, rows.length + 999);
    if (error || !data?.length) throw new Error('Catálogo incompleto');
    for (const row of data) rows.push(row.payload);
  }
  if (rows.length !== expected) throw new Error('Cambió la cantidad de registros');
  return rows;
}

async function cloudCatalog(): Promise<DataFetchResult> {
  const { data: meta, error } = await supabase!.from('radar_sync')
    .select('revision,products,prices,sources').eq('id', 1).single();
  if (error || !meta?.products || !meta.prices) throw new Error('Sin publicación en Supabase');
  const [products, observations] = await Promise.all([
    readCatalogRows('radar_products', meta.products),
    readCatalogRows('radar_prices', meta.prices)
  ]);
  const { data: end } = await supabase!.from('radar_sync').select('revision').eq('id', 1).single();
  if (end?.revision !== meta.revision) throw new Error('El catálogo cambió durante la descarga');
  return {
    products: products.map(presentProduct), observations, sources: meta.sources,
    isLiveCloud: true, message: 'Precios de Supabase con la fecha de cada consulta.'
  };
}

async function downloadCatalog(): Promise<DataFetchResult> {
  if (isSupabaseConfigured && supabase) {
    try {
      return await cloudCatalog();
    } catch {
      if (cachedRadarData) {
        return { ...cachedRadarData, message: 'Conexión interrumpida. Se conserva la última consulta de esta sesión.' };
      }
    }
  }
  const response = await fetch('/data/live-prices.json', { cache: 'no-cache' });
  if (!response.ok) throw new Error('No se pudo descargar el catálogo.');
  const data: Snapshot = await response.json();
  if (!Array.isArray(data?.products) || !Array.isArray(data?.observations)) {
    throw new Error('No se pudo descargar un catálogo válido.');
  }
  return {
    products: data.products.map(presentProduct), observations: data.observations, sources: data.sources,
    isLiveCloud: false, message: 'Catálogo de respaldo. Cada precio indica su fecha de consulta.'
  };
}

export async function fetchLiveRadarData(): Promise<DataFetchResult> {
  if (cachedRadarData && !isSupabaseConfigured) return cachedRadarData;
  if (!pendingFetch) {
    pendingFetch = downloadCatalog().then(data => {
      cachedRadarData = data;
      return data;
    }).finally(() => { pendingFetch = null; });
  }
  return pendingFetch;
}
