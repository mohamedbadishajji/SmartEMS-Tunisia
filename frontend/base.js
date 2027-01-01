// Outils communs à tous les écrans.
const CDN = "https://cdn.jsdelivr.net/npm/";
const FONTS = "https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&family=Noto+Kufi+Arabic:wght@600&display=swap";
const calm = matchMedia("(prefers-reduced-motion: reduce)");

const ICONS = {
  siren: "M7 18v-6a5 5 0 0 1 10 0v6M5 21a1 1 0 0 1-1-1v-1a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v1a1 1 0 0 1-1 1zM21 12h1M18.5 4.5 18 5M2 12h1M12 2v1M5.5 4.5 6 5M12 12v6",
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z",
  map: "M9 4 3 6.5v13L9 17l6 3 6-2.5v-13L15 7zM9 4v13M15 7v13",
  wheel: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM3.5 10.5 10 12M20.5 10.5 14 12M12 14v7",
  sun: "M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4",
  moon: "M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z",
  panel: "M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM9 4v16",
  chevron: "m6 9 6 6 6-6",
  barrier: "M3 8h18v6H3zM6 14v6M18 14v6M7 8l-4 6M13 8l-4 6M19 8l-4 6",
  patient: "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM5 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2",
  hospital: "M7 4v16M17 4v16M7 12h10",
  check: "m5 12.5 4.5 4.5L19 7.5",
  exit: "M14 4h5a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-5M10 16l4-4-4-4M14 12H4",
  arrow: "M12 20V5M6 11l6-6 6 6",
};

function icon(name, size = 22) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor",
    "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" })) svg.setAttribute(k, v);
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", ICONS[name]);
  svg.append(path);
  return svg;
}

// Crée un élément. Les textes passent toujours par des nœuds texte, jamais par innerHTML.
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "style") el.style.cssText = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...children.flat().filter((c) => c != null && c !== false));
  return el;
}

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);
const minutes = (s) => (s / 60).toFixed(1).replace(".", ",") + "\u00a0min";
const clock = (s) => { s = Math.max(0, Math.ceil(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
const plural = (n, one, many) => `${n} ${n > 1 ? many : one}`;

const TYPES = {
  cardiac_arrest: "Arrêt cardiaque", stroke: "AVC", severe_accident: "Accident grave", respiratory: "Détresse respiratoire",
  minor_accident: "Accident léger", fall: "Chute", general: "Malaise général",
};

function plate(name, local) {
  return h("span", { class: "plate" }, local && local !== name && h("span", { class: "ar", lang: "ar", dir: "rtl" }, local),
    h("span", { class: "fr", dir: "auto" }, name));
}

// Position et cap à l’instant t sur une suite de points [x, y, t].
function along(points, t) {
  let lo = 0, hi = points.length - 1;
  if (hi < 1 || t <= 0) { const [a, b] = [points[0], points[1] || points[0]]; return { x: a[0], y: a[1], dx: b[0] - a[0], dy: b[1] - a[1], i: 0 }; }
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (points[m][2] <= t) lo = m; else hi = m; }
  const a = points[lo], b = points[hi], k = clamp((t - a[2]) / (b[2] - a[2] || 1));
  return { x: mix(a[0], b[0], k), y: mix(a[1], b[1], k), dx: b[0] - a[0], dy: b[1] - a[1], i: lo };
}

function loadFonts() {
  if (document.getElementById("smartems-fonts")) return;
  document.head.append(h("link", { id: "smartems-fonts", rel: "stylesheet", href: FONTS }));
}

const asset = (name) => new URL(`app/static/${name}?v=${VERSION}`, document.baseURI).href;

const PAGES = [["home", "Accueil", "./"], ["dispatch", "Régulation", "regulation"], ["driver", "Chauffeur", "chauffeur"]];
const PAGE_ICONS = { home: "home", dispatch: "map", driver: "wheel" };

function chrome(app, page, emit, onTheme) {
  const count = h("span", {}), fleet = h("span", {}, count, h("span", { class: "wide" }, " ambulances"), " libres"), dot = h("span", { class: "dot" });
  const go = (to) => (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;  // laisse ouvrir dans un nouvel onglet
    e.preventDefault();
    if (to !== page) emit({ type: "open", page: to });
  };
  const themeBtn = h("button", { class: "icon-btn", type: "button", onclick: () => setTheme(app.dataset.theme === "nuit" ? "jour" : "nuit", true) });
  function setTheme(name, save) {
    app.dataset.theme = name;
    if (save) try { localStorage.setItem("smartems-theme", name); } catch { /* stockage indisponible */ }
    const night = name === "nuit";
    themeBtn.replaceChildren(icon(night ? "sun" : "moon"));
    themeBtn.setAttribute("aria-label", night ? "Passer en mode jour" : "Passer en mode nuit");
    document.documentElement.style.setProperty("--smartems-fond", night ? "#0a1833" : "#f3f7fc");
    onTheme?.(name);
  }
  const bar = h("header", { class: "menubar", role: "banner" },
    h("a", { class: "brand", href: "./", onclick: go("home") }, icon("siren", 26), "SmartEMS"),
    h("nav", { class: "menu", "aria-label": "Écrans" }, PAGES.map(([id, label, href]) =>
      h("a", { href, "aria-current": id === page && "page", onclick: go(id) }, icon(PAGE_ICONS[id], 20), label))),
    h("span", { class: "fleet", role: "status" }, dot, fleet), themeBtn);
  const toast = h("div", { class: "toast", role: "alert" });
  app.prepend(bar);
  app.append(toast);
  let saved; try { saved = localStorage.getItem("smartems-theme"); } catch { /* idem */ }
  setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "nuit" : "jour"));
  let seen, timer;
  return {
    update(data) {
      const free = data.ambulances.filter((a) => a.status === "available").length;
      const text = `${free} sur ${data.ambulances.length}`;
      if (count.textContent !== text) count.textContent = text;
      dot.classList.toggle("busy", free === 0);
      if (data.notice && data.notice.id !== seen) { seen = data.notice.id; this.say(data.notice.text); }
    },
    say(text) {
      toast.textContent = text; toast.classList.add("on");
      clearTimeout(timer); timer = setTimeout(() => toast.classList.remove("on"), 6000);
    },
  };
}

// Streamlit rappelle le composant à chaque mise à jour : on ne construit l’écran qu’une fois.
function screen(build) {
  const live = new WeakMap();
  return (component) => {
    const root = component.parentElement;
    let s = live.get(root);
    if (!s) {
      loadFonts();
      s = { component };
      live.set(root, s);
      Object.assign(s, build(root, (event) => s.component.setTriggerValue("event", { ...event, id: Date.now() })));
    }
    s.component = component;
    s.update(component.data);
    return () => { s.destroy?.(); live.delete(root); };
  };
}
