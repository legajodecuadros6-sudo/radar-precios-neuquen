import React from 'react';
import { PriceObservation } from '../types';
import { ACTIVE_CHAIN_NAMES, priceIsUsable } from '../utils/dataQuality';
import { formatDateDisplay } from '../utils/formatters';
import defaultSources from '../data/sources.json';

interface CoveragePanelProps {
  observations: PriceObservation[];
  allObservations?: PriceObservation[];
  sources?: Record<string, any>;
}

export function CoveragePanel({ observations, allObservations, sources }: CoveragePanelProps) {
  const active = observations.filter(o => priceIsUsable(o));
  const candidateObservations = allObservations || observations;
  const expired = candidateObservations.filter(o => o.supermarket_id !== 'vea' && o.supermarket_id !== 'diarco' && o.is_verified && !o.is_demo && Date.now() - Date.parse(o.query_date) > (o.supermarket_id === 'makro' ? 7 * 24 : 72) * 3600 * 1000);
  const chains = new Set(active.map(o => o.supermarket_id));
  const activeSources = sources || (defaultSources as Record<string, any>);

  return <details className="mb-4 rounded-2xl border border-slate-200 bg-white p-4" open>
    <summary className="cursor-pointer font-bold text-slate-800">Cobertura real: {chains.size} de {Object.keys(ACTIVE_CHAIN_NAMES).length} cadenas con precios vigentes</summary>
    <p className="my-2 text-xs text-slate-500">Comparamos cotizaciones del canal indicado: online o local. Vigencia máxima: 72 horas; listas publicadas de Makro: 7 días. Un precio online no confirma el precio de góndola. La conexión a una base no garantiza precios actualizados.</p>
    {expired.length > 0 && <p role="status" className="my-3 rounded-xl bg-amber-50 border border-amber-200 p-3 text-sm text-amber-900">Hay {expired.length} cotizaciones vencidas en {new Set(expired.map(o => o.supermarket_id)).size} cadena(s). Se excluyen de los totales hasta que se actualicen. La cobertura puede estar incompleta.</p>}
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2 mt-3">
      {Object.entries(ACTIVE_CHAIN_NAMES).map(([id, name]) => {
        const rows = active.filter(o => o.supermarket_id === id);
        const dates = rows.map(o => o.query_date).sort();
        const source = activeSources[id];
        const staleRows = candidateObservations.filter(o => o.supermarket_id === id && o.is_verified && !o.is_demo && Date.now() - Date.parse(o.query_date) > (id === 'makro' ? 7 * 24 : 72) * 3600 * 1000);
        const hasFresh = rows.length > 0;
        const status = source?.status;
        const tone = hasFresh ? 'border-emerald-200 bg-emerald-50' : (status === 'error' || staleRows.length > 0) ? 'border-amber-200 bg-amber-50' : 'border-slate-200 bg-slate-50';
        return <div key={id} className={`rounded-xl border p-3 ${tone}`}>
          <h3 className="font-bold text-xs text-slate-800">{name}</h3>
          <p className="text-xs mt-1 text-slate-600">{hasFresh ? `${new Set(rows.map(o => o.product_id)).size} productos · ${new Set(rows.map(o => o.branch_id)).size} sucursal(es)` : staleRows.length > 0 ? `Sin precios vigentes · ${staleRows.length} cotizaciones vencidas` : 'Sin precios verificados'}</p>
          {id === 'yaguar' && <p className="text-[11px] mt-1 text-slate-600">Sucursal Neuquén (Félix San Martín 1550). Precios oficiales verificados de la tienda Neuquén.</p>}
          {id === 'carrefour' && <p className="text-[11px] mt-1 text-slate-600">Sucursales Centro (Olascoaga 350) y Antártida (Antártida Arg. 3600). Precios verificados para Neuquén (CP 8300).</p>}
          {dates.length > 0 && <p className="text-[11px] mt-1 text-slate-500">Última consulta: {formatDateDisplay(dates[dates.length - 1])}</p>}
          {!hasFresh && source?.last_success && <p className="text-[11px] mt-1 text-slate-500">Último éxito de la fuente: {formatDateDisplay(source.last_success)}</p>}
          {status === 'error' && <p className="mt-1 text-[11px] font-medium text-amber-800">La última consulta falló: {source?.message || 'sin detalle'}</p>}
          {status === 'partial' && <p className="mt-1 text-[11px] text-amber-700">Actualización incompleta{source?.errors?.length ? ` (${source.errors.length} avisos)` : ''}; revisá la fecha de cada precio.</p>}
          {status === 'ok' && source?.warnings?.length > 0 && <p className="mt-1 text-[11px] text-slate-500">{source.warnings.length} SKU(s) descartado(s) por datos contradictorios de la fuente.</p>}
          {!hasFresh && status === 'ok' && <p className="mt-1 text-[11px] text-amber-700">La fuente respondió, pero sus precios vencieron: falta una lectura nueva.</p>}
        </div>;
      })}
    </div>
  </details>;
}

