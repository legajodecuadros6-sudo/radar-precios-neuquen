import { BasketItem, PriceObservation } from '../types';
import { SupermarketBranchExtended } from '../data/supermarkets';
import { calculateBasketOptimization } from './basketOptimizer';
import { priceIsUsable } from './dataQuality';

export interface LatLng {
  lat: number;
  lng: number;
}

export type TravelMode = 'driving' | 'walking';

export interface RouteMetrics {
  distanceMeters: number;
  durationSeconds: number;
  geometry: [number, number][];
  isFallback: boolean;
  mode: TravelMode;
}

export interface DualRouteMetrics {
  driving: RouteMetrics;
  walking: RouteMetrics;
}

export interface CheapestStoreRecommendation {
  branch: SupermarketBranchExtended;
  source: 'basket' | 'catalog';
  reason: string;
  total?: number;
  savings?: number;
  itemsCovered?: number;
  itemsTotal?: number;
  winsCount?: number;
  comparedProducts?: number;
}

const EARTH_RADIUS_METERS = 6371000;
const routeCache = new Map<string, RouteMetrics>();

export function haversineDistanceMeters(a: LatLng, b: LatLng): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(b.lat - a.lat);
  const dLng = toRad(b.lng - a.lng);
  const lat1 = toRad(a.lat);
  const lat2 = toRad(b.lat);

  const sinDLat = Math.sin(dLat / 2);
  const sinDLng = Math.sin(dLng / 2);
  const h = sinDLat * sinDLat + Math.cos(lat1) * Math.cos(lat2) * sinDLng * sinDLng;
  return 2 * EARTH_RADIUS_METERS * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function estimateFallbackRoute(origin: LatLng, dest: LatLng, mode: TravelMode): RouteMetrics {
  const straightMeters = haversineDistanceMeters(origin, dest);
  // Urban grid detour factor (~1.28x over straight line)
  const distanceMeters = Math.round(straightMeters * 1.28);
  const speedMetersPerSec = mode === 'driving' ? 8.89 : 1.33; // ~32 km/h car, ~4.8 km/h foot
  const baseOverheadSec = mode === 'driving' ? 60 : 0;
  const durationSeconds = Math.max(60, Math.round(distanceMeters / speedMetersPerSec + baseOverheadSec));

  return {
    distanceMeters,
    durationSeconds,
    geometry: [
      [origin.lat, origin.lng],
      [dest.lat, dest.lng],
    ],
    isFallback: true,
    mode,
  };
}

export function formatDistance(meters: number): string {
  if (!Number.isFinite(meters) || meters < 0) return '—';
  if (meters < 1000) {
    return `${Math.round(meters / 10) * 10 || Math.round(meters)} m`;
  }
  const km = meters / 1000;
  return `${km.toFixed(1).replace('.', ',')} km`;
}

export function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds <= 0) return '—';
  const totalMinutes = Math.max(1, Math.round(seconds / 60));
  if (totalMinutes < 60) {
    return `${totalMinutes} min`;
  }
  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  return mins > 0 ? `${hours} h ${mins} min` : `${hours} h`;
}

export function buildGoogleMapsDirectionsUrl(
  dest: LatLng,
  origin?: LatLng | null,
  mode: TravelMode = 'driving'
): string {
  const params = new URLSearchParams({
    api: '1',
    destination: `${dest.lat},${dest.lng}`,
    travelmode: mode,
  });
  if (origin) {
    params.set('origin', `${origin.lat},${origin.lng}`);
  }
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}

export function pickClosestBranchForChain(
  branches: SupermarketBranchExtended[],
  supermarketId: string,
  preferredBranchId?: string,
  userLocation?: LatLng | null
): SupermarketBranchExtended | undefined {
  const cleanPreferred = preferredBranchId?.split('|')[0];
  if (cleanPreferred) {
    const exact = branches.find(b => b.id === cleanPreferred);
    if (exact) return exact;
  }
  const chainBranches = branches.filter(b => b.supermarket_id === supermarketId);
  if (chainBranches.length === 0) return undefined;
  if (!userLocation || chainBranches.length === 1) return chainBranches[0];

  return [...chainBranches].sort(
    (a, b) =>
      haversineDistanceMeters(userLocation, { lat: a.lat, lng: a.lng }) -
      haversineDistanceMeters(userLocation, { lat: b.lat, lng: b.lng })
  )[0];
}

export function findCheapestSupermarketBranch(
  branches: SupermarketBranchExtended[],
  items: BasketItem[],
  observations: PriceObservation[],
  userLocation?: LatLng | null
): CheapestStoreRecommendation | null {
  if (branches.length === 0) return null;

  // 1. If the user has products in their basket, use the basket optimizer
  if (items.length > 0 && observations.length > 0) {
    const analysis = calculateBasketOptimization(items, observations);
    const best = analysis.cheapest_single_store || analysis.single_trip[0];
    if (best) {
      const matched = pickClosestBranchForChain(
        branches,
        best.supermarket.supermarket_id,
        best.supermarket.id,
        userLocation
      );
      if (matched) {
        const isComplete = best.items_available === best.items_total;
        return {
          branch: matched,
          source: 'basket',
          reason: isComplete
            ? `Más barato para tu canasta (${best.items_available}/${best.items_total} productos)`
            : `Mejor cobertura y precio para tu canasta (${best.items_available}/${best.items_total} productos)`,
          total: best.total,
          savings: best.savings_vs_most_expensive,
          itemsCovered: best.items_available,
          itemsTotal: best.items_total,
        };
      }
    }
  }

  // 2. Otherwise, compute which active chain wins the most head-to-head product comparisons
  const usable = observations.filter(o => priceIsUsable(o) && !o.promo_condition);
  const byProduct = new Map<string, Map<string, { price: number; branchId: string }>>();

  for (const obs of usable) {
    let chainMap = byProduct.get(obs.product_id);
    if (!chainMap) {
      chainMap = new Map();
      byProduct.set(obs.product_id, chainMap);
    }
    const existing = chainMap.get(obs.supermarket_id);
    if (!existing || obs.current_price < existing.price) {
      chainMap.set(obs.supermarket_id, { price: obs.current_price, branchId: obs.branch_id || '' });
    }
  }

  const wins = new Map<string, { count: number; branchId: string }>();
  let comparedProducts = 0;

  for (const chainMap of byProduct.values()) {
    if (chainMap.size < 2) continue;
    comparedProducts += 1;
    let minPrice = Infinity;
    for (const entry of chainMap.values()) {
      if (entry.price < minPrice) minPrice = entry.price;
    }
    for (const [chainId, entry] of chainMap.entries()) {
      if (entry.price === minPrice) {
        const prev = wins.get(chainId);
        wins.set(chainId, {
          count: (prev?.count || 0) + 1,
          branchId: entry.branchId,
        });
      }
    }
  }

  if (wins.size === 0) return null;

  const sortedChains = [...wins.entries()].sort((a, b) => b[1].count - a[1].count);
  for (const [chainId, stat] of sortedChains) {
    const matched = pickClosestBranchForChain(branches, chainId, stat.branchId, userLocation);
    if (matched) {
      return {
        branch: matched,
        source: 'catalog',
        reason: `Líder en precios bajos (${stat.count} de ${comparedProducts} productos comparados)`,
        winsCount: stat.count,
        comparedProducts,
      };
    }
  }

  return null;
}

export async function fetchRealRoute(
  origin: LatLng,
  dest: LatLng,
  mode: TravelMode,
  signal?: AbortSignal
): Promise<RouteMetrics> {
  const cacheKey = `${mode}:${origin.lat.toFixed(4)},${origin.lng.toFixed(4)}->${dest.lat.toFixed(5)},${dest.lng.toFixed(5)}`;
  const cached = routeCache.get(cacheKey);
  if (cached) return cached;

  const baseUrl =
    mode === 'driving'
      ? 'https://routing.openstreetmap.de/routed-car/route/v1/driving'
      : 'https://routing.openstreetmap.de/routed-foot/route/v1/foot';

  const url = `${baseUrl}/${origin.lng},${origin.lat};${dest.lng},${dest.lat}?overview=full&geometries=geojson`;

  try {
    const response = await fetch(url, { signal });
    if (!response.ok) {
      throw new Error(`Routing HTTP ${response.status}`);
    }
    const data = await response.json();
    const route = data?.routes?.[0];
    if (!route || typeof route.distance !== 'number' || typeof route.duration !== 'number') {
      throw new Error('Invalid routing response');
    }

    const coords: [number, number][] = Array.isArray(route.geometry?.coordinates)
      ? route.geometry.coordinates.map(([lng, lat]: [number, number]) => [lat, lng])
      : [
          [origin.lat, origin.lng],
          [dest.lat, dest.lng],
        ];

    const metrics: RouteMetrics = {
      distanceMeters: route.distance,
      durationSeconds: route.duration,
      geometry: coords,
      isFallback: false,
      mode,
    };
    routeCache.set(cacheKey, metrics);
    return metrics;
  } catch (err) {
    if (signal?.aborted) {
      throw err;
    }
    return estimateFallbackRoute(origin, dest, mode);
  }
}

export async function fetchDualRoute(
  origin: LatLng,
  dest: LatLng,
  signal?: AbortSignal
): Promise<DualRouteMetrics> {
  const [driving, walking] = await Promise.all([
    fetchRealRoute(origin, dest, 'driving', signal),
    fetchRealRoute(origin, dest, 'walking', signal),
  ]);
  return { driving, walking };
}
