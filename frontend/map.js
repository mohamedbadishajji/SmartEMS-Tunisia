// Carte 3D commune à la régulation et aux chauffeurs (MapLibre, fond OpenFreeMap sans clé).
const MAPLIBRE = CDN + "maplibre-gl@5.24.2/dist/maplibre-gl";
const STYLES = { jour: "https://tiles.openfreemap.org/styles/positron", nuit: "https://tiles.openfreemap.org/styles/dark" };

const LOCALE = { "Map.Title": "Carte", "Marker.Title": "Repère", "NavigationControl.ZoomIn": "Zoomer", "NavigationControl.ZoomOut": "Dézoomer",
  "NavigationControl.ResetBearing": "Remettre le nord en haut", "AttributionControl.ToggleAttribution": "Afficher les sources de la carte" };

function loadMapLibre(root) {
  root.append(h("link", { rel: "stylesheet", href: MAPLIBRE + ".css" }));
  return window.__maplibre ??= new Promise((resolve, reject) => {
    document.head.append(h("script", { src: MAPLIBRE + ".js", onload: () => resolve(window.maplibregl), onerror: reject }));
  });
}

async function cityMap(root, app, box, options) {
  const lib = await loadMapLibre(root);
  const map = new lib.Map({ container: box, style: STYLES[app.dataset.theme], center: [10.19, 36.825], zoom: 11.6, pitch: 52, bearing: -12,
    maxBounds: [[9.85, 36.55], [10.6, 37.1]], attributionControl: { compact: true }, locale: LOCALE, ...options });
  map.touchZoomRotate.enableRotation();
  const color = (name) => getComputedStyle(app).getPropertyValue(name).trim();
  const empty = { type: "FeatureCollection", features: [] };
  let routes = empty, blocked = empty;

  map.on("style.load", () => {
    const night = app.dataset.theme === "nuit";
    map.setPaintProperty("background", "background-color", night ? "#0e1d3b" : "#f6f9fd");
    map.setPaintProperty("water", "fill-color", night ? "#0a2a5e" : "#c3dbf5");
    // La nuit, le fond d’origine dessine les routes en noir : on les éclaircit.
    if (night) for (const l of map.getStyle().layers) {
      if (l.type === "line" && /^(transportation|aeroway)$/.test(l["source-layer"]))
        map.setPaintProperty(l.id, "line-color", /casing/.test(l.id) ? "#0e1d3b" : /motorway|major|trunk|primary/.test(l.id) ? "#4a69a6" : "#2c4677");
      if (l.type === "fill" && /^(building|landuse|landcover|aeroway|transportation)$/.test(l["source-layer"]))
        map.setPaintProperty(l.id, "fill-color", l["source-layer"] === "building" ? "#1a2f5c" : "#13254b");
      if (l.type === "symbol" && l.layout?.["text-field"] && !/shield/.test(l.id)) {
        map.setPaintProperty(l.id, "text-color", "#b4c6e6"); map.setPaintProperty(l.id, "text-halo-color", "#0e1d3b");
      }
    }
    // Noms en français quand ils existent, sinon le nom local.
    for (const l of map.getStyle().layers) if (l.type === "symbol" && l.layout?.["text-field"] && !/shield|oneway/.test(l.id))
      map.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:fr"], ["get", "name:latin"], ["get", "name"]]);
    const label = map.getStyle().layers.find((l) => l.type === "symbol" && l.layout?.["text-field"])?.id;
    map.addLayer({ id: "buildings-3d", type: "fill-extrusion", source: "openmaptiles", "source-layer": "building", minzoom: 13.5,
      paint: { "fill-extrusion-color": night ? "#27437a" : "#dfe9f6", "fill-extrusion-opacity": 0.85,
        "fill-extrusion-height": ["interpolate", ["linear"], ["zoom"], 13.5, 0, 14.5, ["coalesce", ["get", "render_height"], 6]],
        "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0] } }, label);
    map.addSource("routes", { type: "geojson", data: routes });
    map.addSource("blocked", { type: "geojson", data: blocked });
    const round = { "line-cap": "round", "line-join": "round" }, width = (k) => ["interpolate", ["linear"], ["zoom"], 11, 3 * k, 16, 9 * k];
    map.addLayer({ id: "routes-edge", type: "line", source: "routes", layout: round, paint: { "line-color": night ? "#0a1833" : "#ffffff", "line-width": width(1.7), "line-opacity": ["get", "opacity"] } });
    map.addLayer({ id: "routes", type: "line", source: "routes", layout: round, paint: { "line-color": ["get", "color"], "line-width": width(1), "line-opacity": ["get", "opacity"] } });
    map.addLayer({ id: "blocked", type: "line", source: "blocked", paint: { "line-color": "#ffb938", "line-width": width(1.4), "line-dasharray": [1, 0.7] } });
  });

  const markers = new Map();
  const api = {
    map, color,
    setTheme: () => map.setStyle(STYLES[app.dataset.theme]),
    setRoutes(list) {  // [{points, color, opacity}]
      routes = { type: "FeatureCollection", features: list.filter((r) => r.points.length > 1).map((r) => ({ type: "Feature",
        properties: { color: r.color, opacity: r.opacity ?? 1 }, geometry: { type: "LineString", coordinates: r.points.map((p) => [p[0], p[1]]) } })) };
      map.getSource("routes")?.setData(routes);
    },
    setBlocked(shapes) {
      blocked = { type: "FeatureCollection", features: shapes.map((s) => ({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: s } })) };
      map.getSource("blocked")?.setData(blocked);
    },
    // Crée, déplace ou retire un repère. `make` n’est appelé qu’une fois par identifiant.
    marker(id, at, make, more) {
      let m = markers.get(id);
      if (!m) { m = new lib.Marker({ element: make(), ...more }).setLngLat(at).addTo(map); markers.set(id, m); }
      return m.setLngLat(at);
    },
    keep(prefix, ids) { for (const [id, m] of markers) if (id.startsWith(prefix) && !ids.has(id)) { m.remove(); markers.delete(id); } },
    fit(points, padding, more) {
      const b = new lib.LngLatBounds(); points.forEach((p) => b.extend([p[0], p[1]]));
      map.fitBounds(b, { padding, maxZoom: 15, pitch: 50, duration: calm.matches ? 0 : 1400, ...more });
    },
    destroy: () => map.remove(),
  };
  return api;
}

const heading = (w) => (Math.atan2(w.dx * Math.cos((w.y * Math.PI) / 180), w.dy) * 180) / Math.PI;
const remaining = (points, t) => { const w = along(points, t); return [[w.x, w.y], ...points.slice(w.i + 1)]; };

// Ambulance vue de dessus, l’avant vers le haut.
function ambulanceMarker(id) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 40 76"); svg.setAttribute("width", "26"); svg.setAttribute("height", "50"); svg.setAttribute("aria-hidden", "true");
  const part = (tag, attrs) => { const e = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); svg.append(e); };
  part("rect", { x: 3, y: 2, width: 34, height: 72, rx: 8, fill: "#fff", stroke: "#0b1e3f", "stroke-width": 2.5 });
  part("path", { d: "M8 20 Q20 11 32 20 L30 27 Q20 22 10 27 Z", fill: "#152a4d" });
  part("rect", { x: 3.5, y: 58, width: 33, height: 7, fill: "#0b4db8" });
  part("rect", { x: 8, y: 31, width: 12, height: 6, rx: 2, fill: "#2f7bff", class: "flash" });
  part("rect", { x: 20, y: 31, width: 12, height: 6, rx: 2, fill: "#ff2238", class: "flash late" });
  return h("div", { class: "amb" }, svg, h("span", { class: "amb-id" }, id));
}
// Deux hôpitaux voisins (La Rabta et Charles Nicolle) portent leur nom de chaque côté, sans se chevaucher.
function hospitalMarker(x, all) {
  const twin = all.find((o) => o !== x && Math.hypot(o.lat - x.lat, o.lon - x.lon) < 0.012);
  return h("div", { class: "hospital" + (twin ? (twin.lon > x.lon ? " name-west" : " name-east") : ""), title: "Hôpital " + x.name }, h("span", {}, "H"), h("em", {}, x.name));
}
const patientMarker = (score) => h("div", { class: "patient" }, h("span", {}, String(score)));
const barrierMarker = () => h("div", { class: "barrier", title: "Tronçon fermé" }, icon("barrier", 18));
const middle = (shape) => shape[Math.floor(shape.length / 2)];
