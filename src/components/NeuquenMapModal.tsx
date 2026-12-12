import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import {
  X,
  MapPin,
  Navigation,
  Clock,
  Compass,
  Layers,
  LocateFixed,
  Car,
  Footprints,
  Sparkles,
  Loader2,
  AlertCircle,
} from 'lucide-react';
import { MapContainer, TileLayer, Marker, Polyline, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import gsap from 'gsap';
import { SUPERMARKETS_NEUQUEN, SupermarketBranchExtended } from '../data/supermarkets';
import { PriceObservation } from '../types';
import { useBasket } from '../context/BasketContext';
import {
  LatLng,
  TravelMode,
  DualRouteMetrics,
  fetchDualRoute,
  findCheapestSupermarketBranch,
  formatDistance,
  formatDuration,
  haversineDistanceMeters,
  buildGoogleMapsDirectionsUrl,
} from '../utils/routing';
import { formatCurrency } from '../utils/formatters';

const NEUQUEN_DEFAULT_ORIGIN: LatLng = { lat: -38.9516, lng: -68.0591 };

// Component to handle smooth camera animation (fit route or fly to store)
const MapController: React.FC<{
  selectedStore: SupermarketBranchExtended | null;
  userLocation: LatLng;
  routeGeometry?: [number, number][];
}> = ({ selectedStore, userLocation, routeGeometry }) => {
  const map = useMap();

  useEffect(() => {
    if (routeGeometry && routeGeometry.length >= 2) {
      const bounds = L.latLngBounds(routeGeometry);
      map.fitBounds(bounds, { padding: [52, 52], maxZoom: 15, animate: true });
      return;
    }
    if (selectedStore) {
      const bounds = L.latLngBounds([
        [userLocation.lat, userLocation.lng],
        [selectedStore.lat, selectedStore.lng],
      ]);
      map.fitBounds(bounds, { padding: [52, 52], maxZoom: 15, animate: true });
    }
  }, [selectedStore, userLocation, routeGeometry, map]);

  return null;
};

// Allows the user to click on the map to manually reposition their starting point
const UserOriginPicker: React.FC<{
  enabled: boolean;
  onPick: (coords: LatLng) => void;
}> = ({ enabled, onPick }) => {
  useMapEvents({
    click(e) {
      if (enabled) {
        onPick({ lat: e.latlng.lat, lng: e.latlng.lng });
      }
    },
  });
  return null;
};

// Create custom animated HTML marker for Leaflet
const createRadarMarkerIcon = (
  store: SupermarketBranchExtended,
  isHovered: boolean,
  isSelected: boolean,
  isCheapest: boolean
) => {
  const borderColor = isCheapest ? '#10b981' : store.logo_color;
  const scale = isHovered || isSelected ? 'scale(1.28) translateY(-5px)' : 'scale(1)';

  return L.divIcon({
    className: 'custom-radar-pin',
    html: `
      <div class="relative flex items-center justify-center group" style="width: 52px; height: 52px;">
        <div class="absolute inset-0 rounded-full animate-ping opacity-30" style="background-color: ${borderColor}; animation-duration: 2.2s;"></div>
        ${
          isCheapest
            ? `<div style="position:absolute;top:-10px;left:50%;transform:translateX(-50%);background:#059669;color:#fff;font-size:8px;font-weight:900;padding:1px 5px;border-radius:9999px;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,0.28);border:1px solid #a7f3d0;letter-spacing:0.03em;">★ BARATO</div>`
            : ''
        }
        <div class="w-10 h-10 rounded-2xl flex items-center justify-center shadow-xl transition-all duration-300"
             style="background: white; border: ${isCheapest || isSelected ? '3px' : '2.5px'} solid ${borderColor}; transform: ${scale}; box-shadow: 0 10px 15px -3px ${borderColor}45;">
          <div class="w-7 h-7 flex items-center justify-center">
            ${store.logo_svg}
          </div>
        </div>
        <div class="absolute -bottom-1 w-2.5 h-2.5 rotate-45 shadow-xs" style="background-color: ${borderColor};"></div>
      </div>
    `,
    iconSize: [52, 52],
    iconAnchor: [26, 48],
  });
};

const createUserMarkerIcon = (isGps: boolean) =>
  L.divIcon({
    className: 'custom-user-pin',
    html: `
      <div class="relative flex items-center justify-center" style="width: 36px; height: 36px;">
        <div class="absolute inset-0 rounded-full animate-ping opacity-40" style="background-color: #0284c7;"></div>
        <div style="width: 18px; height: 18px; border-radius: 9999px; background: #0284c7; border: 3px solid #ffffff; box-shadow: 0 4px 12px rgba(2,132,199,0.55);"></div>
        <div style="position:absolute;bottom:-15px;left:50%;transform:translateX(-50%);background:#0f172a;color:#e0f2fe;font-size:9px;font-weight:800;padding:1px 6px;border-radius:9999px;white-space:nowrap;border:1px solid #38bdf8;">
          ${isGps ? 'Tu ubicación' : 'Punto de salida'}
        </div>
      </div>
    `,
    iconSize: [36, 36],
    iconAnchor: [18, 18],
  });

interface NeuquenMapModalProps {
  onClose: () => void;
  observations?: PriceObservation[];
}

export const NeuquenMapModal: React.FC<NeuquenMapModalProps> = ({
  onClose,
  observations = [],
}) => {
  const { items } = useBasket();

  const [userLocation, setUserLocation] = useState<LatLng>(NEUQUEN_DEFAULT_ORIGIN);
  const [locationMode, setLocationMode] = useState<'default' | 'gps' | 'manual'>('default');
  const [isLocating, setIsLocating] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [isPickingOrigin, setIsPickingOrigin] = useState(false);

  const [hoveredStore, setHoveredStore] = useState<SupermarketBranchExtended | null>(null);
  const [activeStore, setActiveStore] = useState<SupermarketBranchExtended | null>(null);
  const [activeZone, setActiveZone] = useState<'all' | 'ruta_22' | 'centro_shopping' | 'oeste_cercania'>('all');
  const [travelMode, setTravelMode] = useState<TravelMode>('driving');

  const [routeMetrics, setRouteMetrics] = useState<DualRouteMetrics | null>(null);
  const [isRouting, setIsRouting] = useState(false);

  const hoverCardRef = useRef<HTMLDivElement>(null);

  // Close on Escape key for accessible modal dismissal
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  // Compute cheapest supermarket branch from active basket or catalog comparison
  const cheapestRecommendation = useMemo(
    () => findCheapestSupermarketBranch(SUPERMARKETS_NEUQUEN, items, observations, userLocation),
    [items, observations, userLocation]
  );

  // Select the cheapest store automatically on open
  useEffect(() => {
    if (!activeStore && cheapestRecommendation) {
      setActiveStore(cheapestRecommendation.branch);
    }
  }, [activeStore, cheapestRecommendation]);

  // Request browser GPS location
  const requestUserLocation = useCallback(() => {
    if (!('geolocation' in navigator)) {
      setLocationError('Tu navegador no soporta geolocalización. Podés marcar tu punto en el mapa.');
      return;
    }
    setIsLocating(true);
    setLocationError(null);
    navigator.geolocation.getCurrentPosition(
      pos => {
        setUserLocation({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
        });
        setLocationMode('gps');
        setIsLocating(false);
        setIsPickingOrigin(false);
      },
      err => {
        setIsLocating(false);
        if (err.code === err.PERMISSION_DENIED) {
          setLocationError('Permiso de ubicación denegado. Podés tocar "Marcar salida" y elegir tu zona en el mapa.');
        } else {
          setLocationError('No pudimos obtener tu GPS ahora. Usamos Neuquén Centro o podés marcar tu punto.');
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
    );
  }, []);

  // Fetch real driving & walking route whenever origin or activeStore changes
  useEffect(() => {
    if (!activeStore) {
      setRouteMetrics(null);
      return;
    }
    const controller = new AbortController();
    setIsRouting(true);

    fetchDualRoute(
      userLocation,
      { lat: activeStore.lat, lng: activeStore.lng },
      controller.signal
    )
      .then(result => {
        setRouteMetrics(result);
        setIsRouting(false);
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setIsRouting(false);
        }
      });

    return () => controller.abort();
  }, [userLocation, activeStore]);

  // GSAP animation on hover card
  useEffect(() => {
    if (hoveredStore && hoverCardRef.current) {
      gsap.fromTo(
        hoverCardRef.current,
        { opacity: 0, y: 12, scale: 0.94 },
        { opacity: 1, y: 0, scale: 1, duration: 0.24, ease: 'back.out(1.6)' }
      );
    }
  }, [hoveredStore]);

  // Filtered stores based on zone, sorted with cheapest first then closest
  const displayedStores = useMemo(() => {
    const base =
      activeZone === 'all'
        ? SUPERMARKETS_NEUQUEN
        : SUPERMARKETS_NEUQUEN.filter(s => s.corridor_zone === activeZone);

    return [...base].sort((a, b) => {
      if (cheapestRecommendation?.branch.id === a.id) return -1;
      if (cheapestRecommendation?.branch.id === b.id) return 1;
      const da = haversineDistanceMeters(userLocation, { lat: a.lat, lng: a.lng });
      const db = haversineDistanceMeters(userLocation, { lat: b.lat, lng: b.lng });
      return da - db;
    });
  }, [activeZone, cheapestRecommendation, userLocation]);

  const activeRoute = routeMetrics ? routeMetrics[travelMode] : null;
  const isViewingCheapest =
    Boolean(activeStore && cheapestRecommendation && activeStore.id === cheapestRecommendation.branch.id);

  return (
    <div
      className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/75 backdrop-blur-md flex items-center justify-center p-2 sm:p-5 animate-in fade-in duration-200"
      role="dialog"
      aria-modal="true"
      aria-labelledby="neuquen-map-modal-title"
      onClick={e => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="bg-white w-full max-w-6xl rounded-3xl shadow-2xl border border-slate-200 overflow-hidden flex flex-col max-h-[94vh]">
        {/* Header with Radar Theme */}
        <div className="p-3.5 sm:p-4 border-b border-slate-800 flex items-center justify-between gap-3 bg-gradient-to-r from-slate-950 via-slate-900 to-indigo-950 text-white">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-2xl bg-cyan-500/20 border border-cyan-400/40 flex items-center justify-center text-cyan-400 shadow-inner shrink-0">
              <Compass className="w-5 h-5 animate-spin" style={{ animationDuration: '8s' }} />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 id="neuquen-map-modal-title" className="font-black text-sm sm:text-base text-white tracking-tight truncate">
                  Mapa de Sucursales y Rutas • Neuquén Capital
                </h2>
                <span className="bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 text-[10px] font-black px-2 py-0.5 rounded-full uppercase tracking-wider">
                  OSM Verificado
                </span>
              </div>
              <p className="text-[11px] sm:text-xs text-slate-400 truncate">
                Ubicaciones exactas con distancia real y tiempo estimado en auto y a pie
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={requestUserLocation}
              disabled={isLocating}
              className="px-3 py-1.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-extrabold text-xs flex items-center gap-1.5 transition-colors disabled:opacity-60 cursor-pointer"
            >
              {isLocating ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <LocateFixed className="w-3.5 h-3.5" />
              )}
              <span className="hidden sm:inline">
                {locationMode === 'gps' ? 'Actualizar GPS' : 'Usar mi ubicación'}
              </span>
              <span className="sm:hidden">GPS</span>
            </button>

            <button
              type="button"
              onClick={() => setIsPickingOrigin(prev => !prev)}
              className={`px-2.5 py-1.5 rounded-xl text-xs font-bold border transition-colors cursor-pointer ${
                isPickingOrigin
                  ? 'bg-amber-400 text-slate-950 border-amber-300'
                  : 'bg-white/10 hover:bg-white/20 text-slate-200 border-white/15'
              }`}
              title="Hacé clic en cualquier punto del mapa para fijar tu punto de salida"
            >
              {isPickingOrigin ? 'Tocá el mapa...' : 'Marcar salida'}
            </button>

            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar mapa de supermercados"
              className="w-9 h-9 rounded-full bg-white/10 hover:bg-white/20 text-white flex items-center justify-center transition-colors cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Location Error / Hint Bar */}
        {locationError && (
          <div className="px-4 py-2 bg-amber-50 border-b border-amber-200 text-amber-900 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>{locationError}</span>
          </div>
        )}

        {/* Active Route & Cheapest Supermarket Banner */}
        {activeStore && (
          <div className="px-4 py-2.5 bg-gradient-to-r from-emerald-950 via-slate-900 to-slate-900 border-b border-slate-800 text-white flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2.5">
            <div className="flex items-start sm:items-center gap-2.5 min-w-0">
              <div
                className="w-9 h-9 rounded-xl p-1 shrink-0 flex items-center justify-center bg-white"
                style={{ border: `2px solid ${isViewingCheapest ? '#10b981' : activeStore.logo_color}` }}
                dangerouslySetInnerHTML={{ __html: activeStore.logo_svg || '' }}
              />
              <div className="min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  {isViewingCheapest && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-[10px] font-black uppercase tracking-wider">
                      <Sparkles className="w-3 h-3" />
                      Supermercado más barato
                    </span>
                  )}
                  <span className="font-extrabold text-xs sm:text-sm text-white truncate">
                    {activeStore.name}
                  </span>
                  {isViewingCheapest && cheapestRecommendation?.total !== undefined && (
                    <span className="text-xs font-black text-emerald-300">
                      {formatCurrency(cheapestRecommendation.total)}
                    </span>
                  )}
                </div>
                <p className="text-[11px] text-slate-300 truncate">
                  {isViewingCheapest && cheapestRecommendation
                    ? cheapestRecommendation.reason
                    : activeStore.address}
                  {' · '}
                  <span className="text-cyan-300">
                    {locationMode === 'gps'
                      ? 'Desde tu GPS'
                      : locationMode === 'manual'
                      ? 'Desde tu punto marcado'
                      : 'Desde Neuquén Centro'}
                  </span>
                </p>
              </div>
            </div>

            {/* Driving vs Walking Distance & ETA Pills */}
            <div className="flex items-center gap-2 flex-wrap shrink-0">
              <button
                type="button"
                onClick={() => setTravelMode('driving')}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold flex items-center gap-1.5 border transition-all cursor-pointer ${
                  travelMode === 'driving'
                    ? 'bg-cyan-500 text-slate-950 border-cyan-300 shadow-md'
                    : 'bg-slate-800 text-slate-200 border-slate-700 hover:bg-slate-700'
                }`}
              >
                <Car className="w-3.5 h-3.5" />
                <span>Auto:</span>
                {isRouting ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : routeMetrics ? (
                  <span className="font-black">
                    {formatDuration(routeMetrics.driving.durationSeconds)} · {formatDistance(routeMetrics.driving.distanceMeters)}
                  </span>
                ) : (
                  <span>—</span>
                )}
              </button>

              <button
                type="button"
                onClick={() => setTravelMode('walking')}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold flex items-center gap-1.5 border transition-all cursor-pointer ${
                  travelMode === 'walking'
                    ? 'bg-emerald-400 text-slate-950 border-emerald-200 shadow-md'
                    : 'bg-slate-800 text-slate-200 border-slate-700 hover:bg-slate-700'
                }`}
              >
                <Footprints className="w-3.5 h-3.5" />
                <span>A pie:</span>
                {isRouting ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : routeMetrics ? (
                  <span className="font-black">
                    {formatDuration(routeMetrics.walking.durationSeconds)} · {formatDistance(routeMetrics.walking.distanceMeters)}
                  </span>
                ) : (
                  <span>—</span>
                )}
              </button>

              <a
                href={buildGoogleMapsDirectionsUrl(
                  { lat: activeStore.lat, lng: activeStore.lng },
                  locationMode === 'default' ? null : userLocation,
                  travelMode
                )}
                target="_blank"
                rel="noopener noreferrer"
                className="px-3 py-1.5 rounded-xl bg-white/10 hover:bg-white/20 text-white border border-white/20 text-xs font-bold flex items-center gap-1 transition-colors"
              >
                Cómo llegar <Navigation className="w-3 h-3 text-cyan-300" />
              </a>
            </div>
          </div>
        )}

        {/* Zone Selector Filter Pills */}
        <div className="px-4 py-2.5 bg-slate-900 border-b border-slate-800 flex items-center gap-2 overflow-x-auto text-xs font-bold scrollbar-none">
          <span className="text-slate-400 flex items-center gap-1.5 mr-1 text-[11px] uppercase tracking-wider shrink-0">
            <Layers className="w-3.5 h-3.5 text-cyan-400" />
            Zona:
          </span>
          <button
            type="button"
            onClick={() => setActiveZone('all')}
            className={`px-3 py-1.5 rounded-xl transition-all shrink-0 cursor-pointer ${
              activeZone === 'all'
                ? 'bg-cyan-500 text-slate-950 shadow-md font-extrabold'
                : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            Todas ({SUPERMARKETS_NEUQUEN.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveZone('ruta_22')}
            className={`px-3 py-1.5 rounded-xl transition-all shrink-0 cursor-pointer ${
              activeZone === 'ruta_22'
                ? 'bg-cyan-500 text-slate-950 shadow-md font-extrabold'
                : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            🛣️ Corredor Ruta 22
          </button>
          <button
            type="button"
            onClick={() => setActiveZone('centro_shopping')}
            className={`px-3 py-1.5 rounded-xl transition-all shrink-0 cursor-pointer ${
              activeZone === 'centro_shopping'
                ? 'bg-cyan-500 text-slate-950 shadow-md font-extrabold'
                : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            🏢 Centro & Shoppings
          </button>
          <button
            type="button"
            onClick={() => setActiveZone('oeste_cercania')}
            className={`px-3 py-1.5 rounded-xl transition-all shrink-0 cursor-pointer ${
              activeZone === 'oeste_cercania'
                ? 'bg-cyan-500 text-slate-950 shadow-md font-extrabold'
                : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}
          >
            🏘️ Oeste & Barrios
          </button>

          {cheapestRecommendation && !isViewingCheapest && (
            <button
              type="button"
              onClick={() => {
                setActiveZone('all');
                setActiveStore(cheapestRecommendation.branch);
              }}
              className="ml-auto px-3 py-1.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-400/40 font-extrabold shrink-0 flex items-center gap-1 cursor-pointer"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Ir al más barato
            </button>
          )}
        </div>

        {/* Map and Sidebar Grid */}
        <div className="flex-1 grid grid-cols-1 md:grid-cols-3 overflow-hidden min-h-[440px] relative">
          {/* Interactive Leaflet Map */}
          <div className={`md:col-span-2 relative h-80 sm:h-96 md:h-full bg-slate-100 ${isPickingOrigin ? 'cursor-crosshair' : ''}`}>
            <MapContainer
              center={[NEUQUEN_DEFAULT_ORIGIN.lat, NEUQUEN_DEFAULT_ORIGIN.lng]}
              zoom={13}
              style={{ width: '100%', height: '100%' }}
              scrollWheelZoom={true}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              <MapController
                selectedStore={activeStore}
                userLocation={userLocation}
                routeGeometry={activeRoute?.geometry}
              />

              <UserOriginPicker
                enabled={isPickingOrigin}
                onPick={coords => {
                  setUserLocation(coords);
                  setLocationMode('manual');
                  setIsPickingOrigin(false);
                  setLocationError(null);
                }}
              />

              {/* Real Street Route Polyline */}
              {activeRoute && activeRoute.geometry.length >= 2 && (
                <Polyline
                  positions={activeRoute.geometry}
                  pathOptions={{
                    color: travelMode === 'driving' ? '#0284c7' : '#059669',
                    weight: 5,
                    opacity: 0.85,
                    dashArray: travelMode === 'walking' || activeRoute.isFallback ? '8 8' : undefined,
                  }}
                />
              )}

              {/* User Origin Marker */}
              <Marker
                position={[userLocation.lat, userLocation.lng]}
                icon={createUserMarkerIcon(locationMode === 'gps')}
                draggable={true}
                eventHandlers={{
                  dragend: e => {
                    const pos = (e.target as L.Marker).getLatLng();
                    setUserLocation({ lat: pos.lat, lng: pos.lng });
                    setLocationMode('manual');
                  },
                }}
              />

              {/* Verified Supermarket Branch Markers */}
              {displayedStores.map(store => {
                const isHovered = hoveredStore?.id === store.id;
                const isSelected = activeStore?.id === store.id;
                const isCheapest = cheapestRecommendation?.branch.id === store.id;

                return (
                  <Marker
                    key={store.id}
                    position={[store.lat, store.lng]}
                    icon={createRadarMarkerIcon(store, isHovered, isSelected, isCheapest)}
                    eventHandlers={{
                      mouseover: () => setHoveredStore(store),
                      mouseout: () => setHoveredStore(null),
                      click: () => {
                        setActiveStore(store);
                        setHoveredStore(store);
                      },
                    }}
                  />
                );
              })}
            </MapContainer>

            {/* GSAP Animated Floating Info Card on Hover */}
            {hoveredStore && (
              <div
                ref={hoverCardRef}
                className="absolute top-4 left-4 z-[400] bg-white/95 backdrop-blur-md rounded-2xl shadow-2xl border border-slate-200/90 p-3.5 max-w-xs pointer-events-none transition-all"
              >
                <div className="flex items-center gap-3">
                  <div
                    className="w-11 h-11 rounded-xl p-1 shrink-0 flex items-center justify-center shadow-xs"
                    style={{
                      backgroundColor: `${hoveredStore.logo_color}15`,
                      border: `1.5px solid ${hoveredStore.logo_color}30`,
                    }}
                    dangerouslySetInnerHTML={{ __html: hoveredStore.logo_svg || '' }}
                  />
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="text-[10px] uppercase font-extrabold tracking-wider px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">
                        {hoveredStore.type === 'mayorista'
                          ? 'Mayorista'
                          : hoveredStore.type === 'cooperativa'
                          ? 'Cooperativa'
                          : 'Minorista'}
                      </span>
                      {cheapestRecommendation?.branch.id === hoveredStore.id && (
                        <span className="text-[10px] uppercase font-black px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800">
                          ★ Más barato
                        </span>
                      )}
                    </div>
                    <h4 className="font-extrabold text-sm text-slate-900 truncate mt-0.5">
                      {hoveredStore.name}
                    </h4>
                  </div>
                </div>

                <div className="mt-2 pt-2 border-t border-slate-100 space-y-1 text-xs text-slate-600">
                  <p className="flex items-start gap-1.5 font-medium">
                    <MapPin className="w-3.5 h-3.5 text-cyan-600 shrink-0 mt-0.5" />
                    <span>{hoveredStore.address}</span>
                  </p>
                  <p className="flex items-center gap-1.5 text-slate-500 text-[11px]">
                    <Clock className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                    <span>{hoveredStore.opening_hours}</span>
                  </p>
                </div>

                <div className="mt-2 text-[10px] font-bold text-cyan-800 bg-cyan-50 px-2 py-1 rounded-lg text-center border border-cyan-200/60">
                  📍 {hoveredStore.osm_precision}
                </div>
              </div>
            )}
          </div>

          {/* Supermarkets Sidebar List */}
          <div className="border-t md:border-t-0 md:border-l border-slate-200 overflow-y-auto max-h-[340px] md:max-h-full p-3.5 space-y-2.5 bg-slate-50/70">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                {displayedStores.length} Sucursales Verificadas
              </span>
              <span className="text-[10px] font-black text-cyan-700 bg-cyan-100 px-2 py-0.5 rounded-full uppercase">
                Ordenadas por cercanía
              </span>
            </div>

            {displayedStores.map(store => {
              const isSelected = activeStore?.id === store.id;
              const isCheapest = cheapestRecommendation?.branch.id === store.id;
              const approxDist = haversineDistanceMeters(userLocation, {
                lat: store.lat,
                lng: store.lng,
              });

              return (
                <div
                  key={store.id}
                  onClick={() => {
                    setActiveStore(store);
                    setHoveredStore(store);
                  }}
                  onMouseEnter={() => setHoveredStore(store)}
                  onMouseLeave={() => setHoveredStore(null)}
                  className={`p-3 rounded-2xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-white border-cyan-500 shadow-md ring-2 ring-cyan-500/20'
                      : isCheapest
                      ? 'bg-emerald-50/50 border-emerald-300 hover:border-emerald-400'
                      : 'bg-white border-slate-200/80 hover:border-slate-300 hover:shadow-xs'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className="w-10 h-10 rounded-xl p-1 shrink-0 flex items-center justify-center border border-slate-100"
                      style={{ backgroundColor: `${store.logo_color}10` }}
                      dangerouslySetInnerHTML={{ __html: store.logo_svg || '' }}
                    />

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-1">
                        <h5 className="font-bold text-xs text-slate-900 truncate">
                          {store.name}
                        </h5>
                        {isCheapest ? (
                          <span className="text-[9px] font-black px-1.5 py-0.5 rounded uppercase bg-emerald-600 text-white shrink-0">
                            Más barato
                          </span>
                        ) : (
                          <span className={`text-[9px] font-extrabold px-1.5 py-0.5 rounded uppercase shrink-0 ${store.badge_bg}`}>
                            {store.type}
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-slate-500 truncate mt-0.5">
                        {store.address}
                      </p>
                    </div>
                  </div>

                  <div className="mt-2 pt-2 border-t border-slate-100 flex items-center justify-between text-[11px] gap-2">
                    <span className="text-slate-600 font-semibold flex items-center gap-1 truncate">
                      <MapPin className="w-3 h-3 text-cyan-600 shrink-0" />
                      {isSelected && routeMetrics
                        ? `${formatDistance(routeMetrics.driving.distanceMeters)} · ${formatDuration(routeMetrics.driving.durationSeconds)} auto / ${formatDuration(routeMetrics.walking.durationSeconds)} pie`
                        : `~${formatDistance(approxDist * 1.25)}`}
                    </span>

                    <a
                      href={buildGoogleMapsDirectionsUrl(
                        { lat: store.lat, lng: store.lng },
                        locationMode === 'default' ? null : userLocation,
                        travelMode
                      )}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={e => e.stopPropagation()}
                      className="font-bold text-cyan-700 hover:text-cyan-800 flex items-center gap-0.5 hover:underline shrink-0"
                    >
                      Ruta <Navigation className="w-3 h-3 text-cyan-600" />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
