const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

const cache = new Map();
function load(file) {
  file = path.resolve(file);
  if (cache.has(file)) return cache.get(file);
  if (file.endsWith('.json')) return JSON.parse(fs.readFileSync(file, 'utf8'));
  const code = ts.transpileModule(fs.readFileSync(file, 'utf8'), {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      esModuleInterop: true,
      target: ts.ScriptTarget.ES2020,
    },
  }).outputText;
  const exports = {};
  cache.set(file, exports);
  vm.runInNewContext(code, {
    exports,
    console,
    URL,
    URLSearchParams,
    Date,
    Map,
    Set,
    Math,
    Number,
    Array,
    Promise,
    require(name) {
      let target = path.resolve(path.dirname(file), name);
      if (!path.extname(target)) target += '.ts';
      return load(target);
    },
  });
  return exports;
}

const { SUPERMARKETS_NEUQUEN, getSupermarketById } = load('src/data/supermarkets.ts');
const routing = load('src/utils/routing.ts');

test('all active Neuquen supermarkets have unique IDs, valid coordinates, and no retired chains', () => {
  const ids = new Set();
  assert.ok(SUPERMARKETS_NEUQUEN.length >= 15, 'expected at least 15 active branches');

  for (const branch of SUPERMARKETS_NEUQUEN) {
    assert.ok(!ids.has(branch.id), `duplicate branch id: ${branch.id}`);
    ids.add(branch.id);
    assert.notEqual(branch.supermarket_id, 'vea');
    assert.notEqual(branch.supermarket_id, 'diarco');
    assert.ok(
      branch.lat <= -38.9 && branch.lat >= -39.0,
      `lat out of Neuquen Capital bounds for ${branch.id}: ${branch.lat}`
    );
    assert.ok(
      branch.lng <= -68.0 && branch.lng >= -68.16,
      `lng out of Neuquen Capital bounds for ${branch.id}: ${branch.lng}`
    );
  }

  assert.equal(ids.has('coope_dr_ramon'), false, 'duplicate coope_dr_ramon must be removed');
  assert.equal(ids.has('cooperativa_124'), true, 'canonical cooperativa_124 must exist');

  const changomasPerticone = SUPERMARKETS_NEUQUEN.find(b => b.id === 'changomas_3608');
  assert.ok(changomasPerticone, 'changomas_3608 must exist');
  assert.equal(changomasPerticone.corridor_zone, 'ruta_22');
});

test('getSupermarketById resolves legacy aliases without breaking callers', () => {
  assert.equal(getSupermarketById('changomas_perticone')?.id, 'changomas_3608');
  assert.equal(getSupermarketById('coope_dr_ramon')?.id, 'cooperativa_124');
});

test('distance, duration formatting, fallback routing, and Google Maps URL work accurately', () => {
  const center = { lat: -38.9516, lng: -68.0591 };
  const coto = { lat: -38.941158, lng: -68.063193 };

  const straight = routing.haversineDistanceMeters(center, coto);
  assert.ok(straight > 1100 && straight < 1400, `unexpected straight distance: ${straight}`);

  const car = routing.estimateFallbackRoute(center, coto, 'driving');
  const foot = routing.estimateFallbackRoute(center, coto, 'walking');
  assert.equal(car.isFallback, true);
  assert.equal(foot.isFallback, true);
  assert.ok(foot.durationSeconds > car.durationSeconds, 'walking must take longer than driving');

  assert.equal(routing.formatDistance(643), '640 m');
  assert.equal(routing.formatDistance(2450), '2,5 km');
  assert.equal(routing.formatDuration(180), '3 min');
  assert.equal(routing.formatDuration(4500), '1 h 15 min');

  const url = routing.buildGoogleMapsDirectionsUrl(coto, center, 'walking');
  assert.ok(url.includes('destination=-38.941158%2C-68.063193'));
  assert.ok(url.includes('origin=-38.9516%2C-68.0591'));
  assert.ok(url.includes('travelmode=walking'));
});

test('findCheapestSupermarketBranch picks cheapest store for basket and for catalog fallback', () => {
  const prodA = {
    id: 'prod-a',
    name: 'Leche 1L',
    brand: 'Marca',
    category: 'Lácteos',
    unit_measure: 'l',
    net_content_number: 1,
    net_content_str: '1 L',
    image_url: '',
  };
  const now = new Date().toISOString();
  const makeObs = (id, chain, branchId, price, sourceUrl = 'https://tienda.example/item') => ({
    id,
    product_id: prodA.id,
    supermarket_id: chain,
    branch_id: branchId,
    branch_name: chain,
    branch_address: 'Neuquén',
    regular_price: price,
    current_price: price,
    price_per_unit: price,
    unit_label: '$ / l',
    query_date: now,
    is_verified: true,
    is_demo: false,
    source_url: sourceUrl,
    channel: 'store',
    min_quantity: 1,
  });

  const observations = [
    makeObs('o1', 'coto', 'coto_185', 1800, 'https://www.cotodigital.com.ar/item'),
    makeObs('o2', 'carrefour', 'carrefour_centro', 1450, 'https://www.carrefour.com.ar/item'),
  ];

  // With basket
  const fromBasket = routing.findCheapestSupermarketBranch(
    SUPERMARKETS_NEUQUEN,
    [{ product: prodA, quantity: 2 }],
    observations
  );
  assert.ok(fromBasket);
  assert.equal(fromBasket.source, 'basket');
  assert.equal(fromBasket.branch.id, 'carrefour_centro');
  assert.equal(fromBasket.total, 2900);

  // Without basket (catalog comparison)
  const fromCatalog = routing.findCheapestSupermarketBranch(
    SUPERMARKETS_NEUQUEN,
    [],
    observations
  );
  assert.ok(fromCatalog);
  assert.equal(fromCatalog.source, 'catalog');
  assert.equal(fromCatalog.branch.id, 'carrefour_centro');
  assert.equal(fromCatalog.winsCount, 1);
});
