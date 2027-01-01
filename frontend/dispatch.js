export default screen((root, emit) => {
  const app = root.querySelector(".app"), $ = (s) => app.querySelector(s);
  let data = null, offset = 0, view = null, alive = true, frame, open = null, pin = null, chosen = null, known = null;
  const bar = chrome(app, "dispatch", emit, () => view?.setTheme());
  const now = () => Date.now() / 1000 - offset;
  const elapsed = (m) => Math.max(0, (now() - m.started_at) * data.speedup);
  const moving = (m) => m.status === "to_patient" || m.status === "to_hospital";
  const narrow = matchMedia("(max-width: 860px)");
  const padding = () => narrow.matches ? 40 : { top: 90, bottom: 80, left: 80, right: 80 };  // s’ajoute aux panneaux
  const panels = () => ({ left: app.classList.contains("folded") ? 0 : 330, right: 372, top: 0, bottom: 0 });

  // ---- Carte ----
  cityMap(root, app, $(".map"), {}).then((v) => {
    if (!alive) return v.destroy();
    view = v;
    view.map.addControl(new window.maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
    view.map.on("click", (e) => {  // le serveur, qui connaît toutes les rues, répond avec le nom exact
      const { lat, lng: lon } = e.lngLat;
      choose({ lat, lon }, false); emit({ type: "locate", lat, lon });
    });
    if (!narrow.matches) view.map.setPadding(panels());
    if (data) paint();
  }).catch(() => { $(".map-info").textContent = "Carte indisponible : vérifiez la connexion internet."; });

  // ---- Adresses ----
  const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  let streets = [];
  fetch(asset("streets.json")).then((r) => r.json()).then((rows) => {
    streets = rows.map(([name, local, lat, lon, zone, km]) => ({ name, local, lat, lon, zone, km, key: plain([name, local, zone].join(" ")) }));
  }).catch(() => { help.textContent = "Recherche indisponible. Cliquez sur la carte."; });
  const near = (s) => !s.zone ? "Quartier ou ville" : s.km < 1.5 ? s.zone : `à ${String(s.km).replace(".", ",")}\u00a0km de ${s.zone}`;
  const input = $("#where"), list = $("#places"), help = $("#where-help");
  let found = [], active = -1;
  function search() {
    const words = plain(input.value.trim()).split(/\s+/).filter(Boolean);
    found = [];
    if (words.length) {
      const starts = [], rest = [];
      for (const s of streets) if (words.every((w) => s.key.includes(w))) (s.key.startsWith(words[0]) || s.key.includes(" " + words[0]) ? starts : rest).push(s);
      found = [...starts, ...rest].slice(0, 7);
    }
    active = found.length ? 0 : -1;
    list.replaceChildren(...found.map((s, i) => h("li", { id: "place-" + i, role: "option", onpointerdown: (e) => { e.preventDefault(); pick(i); } },
      h("span", { dir: "auto" }, s.name), h("small", {}, near(s)))));
    if (words.length && !found.length) list.replaceChildren(h("li", { role: "option", "aria-disabled": "true" }, "Aucune rue à ce nom. Cliquez plutôt sur la carte."));
    highlight(words.length > 0);
  }
  function highlight(shown) {
    list.hidden = !shown; input.setAttribute("aria-expanded", shown);
    [...list.children].forEach((li, i) => { li.setAttribute("aria-selected", i === active); if (i === active) li.scrollIntoView({ block: "nearest" }); });
    if (shown && active >= 0) input.setAttribute("aria-activedescendant", "place-" + active); else input.removeAttribute("aria-activedescendant");
  }
  function pick(i) {
    const s = found[i]; if (!s) return;
    choose({ lat: s.lat, lon: s.lon, place: s.name, local_place: s.local }, true);
    say("Cliquez sur la carte pour préciser l’endroit.", false);
  }
  input.addEventListener("input", search);
  input.addEventListener("blur", () => highlight(false));
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (found.length) { active = (active + (e.key === "ArrowDown" ? 1 : found.length - 1)) % found.length; highlight(true); } }
    else if (e.key === "Enter" && !list.hidden && found.length) { e.preventDefault(); pick(active); }
    else if (e.key === "Escape") highlight(false);
  });
  function choose(spot, fly) {
    chosen = spot; input.value = ""; highlight(false);
    help.hidden = true; $(".chosen").hidden = false;
    $(".chosen").replaceChildren(spot.place ? plate(spot.place, spot.local_place) : "Recherche de la rue…");
    if (narrow.matches) tab("side");
    if (view) {
      view.keep("pin", new Set());
      pin = view.marker("pin", [spot.lon, spot.lat], () => h("div", {}, h("div", { class: "pin" }, icon("patient", 22))), { anchor: "bottom" });
      if (fly) view.map.flyTo({ center: [spot.lon, spot.lat], zoom: 14.6, duration: calm.matches ? 0 : 1300 });
    }
  }
  function forget() { chosen = null; help.hidden = false; say("Cherchez une rue ou cliquez sur la carte.", false); $(".chosen").hidden = true; view?.keep("pin", new Set()); }
  function say(text, error) { help.textContent = text; help.classList.toggle("error", error); help.hidden = false; }

  // ---- Formulaires ----
  const waiting = { button: null, label: "", timer: 0 };
  function busy(button, label) {
    idle(); Object.assign(waiting, { button, label: button.textContent, timer: setTimeout(idle, 12000) });
    button.disabled = true; button.textContent = label;
  }
  function idle() { if (!waiting.button) return; clearTimeout(waiting.timer); waiting.button.disabled = false; waiting.button.textContent = waiting.label; waiting.button = null; }
  $(".alert").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!chosen) { say("Indiquez d’abord où est le patient.", true); input.focus(); return; }
    busy($(".alert .btn"), "Calcul des trajets…");
    emit({ type: "alert", kind: new FormData(e.target).get("kind"), ...chosen });
  });
  const count = $(".stepper output");
  for (const b of app.querySelectorAll("[data-step]")) b.addEventListener("click", () => { count.textContent = clamp(+count.textContent + +b.dataset.step, 2, 8); });
  $(".simulate").addEventListener("submit", (e) => { e.preventDefault(); busy($(".simulate .btn"), "Calcul…"); emit({ type: "simulate", count: +count.textContent }); });
  const reset = $(".reset"); let sure;
  reset.addEventListener("click", () => {
    if (reset.classList.contains("sure")) { clearTimeout(sure); calmReset(); forget(); emit({ type: "reset" }); return; }
    reset.classList.add("sure"); reset.textContent = "Effacer toutes les missions ? Cliquez pour confirmer";
    sure = setTimeout(calmReset, 4000);
  });
  function calmReset() { reset.classList.remove("sure"); reset.textContent = "Réinitialiser la démonstration"; }

  // ---- Panneaux ----
  const fold = $(".fold"); fold.append(icon("panel"));
  fold.addEventListener("click", () => {
    const folded = app.classList.toggle("folded");
    fold.setAttribute("aria-expanded", !folded); fold.setAttribute("aria-label", (folded ? "Afficher" : "Masquer") + " le panneau des alertes");
    view?.map.easeTo({ padding: panels(), duration: calm.matches ? 0 : 320 });
  });
  function tab(name) {
    app.classList.toggle("show-side", name === "side");
    for (const b of app.querySelectorAll("[data-tab]")) b.setAttribute("aria-selected", b.dataset.tab === name);
  }
  for (const b of app.querySelectorAll("[data-tab]")) b.addEventListener("click", () => tab(b.dataset.tab));

  // ---- Missions ----
  const rows = new Map(), board = $(".missions"), past = h("li", { class: "past" }, "Terminées ou sans ambulance");
  const label = (m) => m.status === "waiting" ? "En attente d’une ambulance libre"
    : m.status === "to_patient" ? `${m.ambulance_id} en route vers le patient`
    : m.status === "to_hospital" ? `${m.ambulance_id} en route vers ${m.hospital}` : m.events.at(-1).text;
  const hour = (t) => new Date(t * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  function select(id, fly) {
    open = open === id && !fly ? null : id;
    for (const r of rows.values()) fill(r);
    const m = data.missions.find((x) => x.id === open);
    if (m && view) moving(m) ? view.fit(m.route.points, padding()) : view.map.flyTo({ center: [m.lon, m.lat], zoom: 14, duration: calm.matches ? 0 : 1200 });
  }
  function fill(r) {
    const m = r.m, shown = open === m.id, slowest = Math.max(...m.candidates.map((c) => c.seconds), 1);
    r.el.className = `mission ${m.status}${shown ? " open" : ""}`;
    r.eta = h("span", { class: "eta" }); r.gauge = h("i"); r.state = h("span", { class: "state" }, label(m));
    r.next = h("button", { class: "btn blue", type: "button", hidden: true, onclick: () => emit({ type: m.status === "to_patient" ? "pick_up" : "close", mission: m.id }) },
      m.status === "to_patient" ? "Patient à bord" : "Terminer la mission");
    r.el.replaceChildren(
      h("button", { type: "button", "aria-expanded": shown, onclick: () => select(m.id) },
        h("span", { class: `level n${m.score}` }, String(m.score)), h("span", { class: "kind" }, TYPES[m.type]), r.eta,
        h("span", { class: "spot", dir: "auto" }, m.place), r.state, moving(m) && h("span", { class: "gauge" }, r.gauge)),
      shown ? h("div", { class: "details" }, r.next,
        m.candidates.length > 1 && h("ol", { class: "bars", "aria-label": "Temps de trajet de chaque ambulance disponible" },
          m.candidates.map((c) => h("li", {}, c.id, h("i", { style: `--share:${c.seconds / slowest}` }), minutes(c.seconds)))),
        h("ol", { class: "log" }, m.events.map((e) => h("li", {}, h("time", {}, hour(e.at)), h("span", { dir: "auto" }, e.text)))),
        m.status !== "closed" && h("button", { class: "btn quiet", type: "button", onclick: () => emit({ type: "close", mission: m.id }) }, "Annuler la mission"))
        : "");
    if (!shown && moving(m)) r.el.append(h("div", { class: "details", hidden: true }, r.next));
  }
  function paint() {
    const order = { waiting: 0, to_patient: 1, to_hospital: 1, closed: 2 };
    const closed = data.missions.filter((m) => m.status === "closed").slice(-6).reverse();
    const live = data.missions.filter((m) => m.status !== "closed").sort((a, b) => order[a.status] - order[b.status] || b.score - a.score || a.id - b.id);
    const shown = [...live, ...closed], ids = new Set(shown.map((m) => m.id));
    for (const [id, r] of rows) if (!ids.has(id)) { r.el.remove(); rows.delete(id); }
    for (const m of shown) {
      let r = rows.get(m.id);
      const sign = JSON.stringify([m.status, m.ambulance_id, m.events.length]);
      if (!r) { r = { el: h("li") }; rows.set(m.id, r); }
      r.m = m;
      if (r.sign !== sign) { r.sign = sign; fill(r); }
    }
    const wanted = [...live.map((m) => rows.get(m.id).el), ...(closed.length ? [past] : []), ...closed.map((m) => rows.get(m.id).el)];
    wanted.forEach((el, i) => { if (board.children[i] !== el) board.insertBefore(el, board.children[i] || null); });
    while (board.children.length > wanted.length) board.lastChild.remove();
    $(".empty").hidden = shown.length > 0;

    $(".units").replaceChildren(...data.ambulances.map((a) => {
      const m = live.find((x) => x.ambulance_id === a.id);
      return h("li", {}, a.id, h("small", {}, h("span", { class: "dot" + (m ? " busy" : "") }), !m ? "Libre" : elapsed(m) >= m.route.seconds ? "Sur place" : m.status === "to_patient" ? "Vers patient" : "Vers hôpital"));
    }));
    $(".map-info").textContent = `Temps simulé × ${data.speedup}` + (data.traffic > 1 ? `. Heure de pointe : trajets × ${String(data.traffic).replace(".", ",")}` : "");

    if (!view) return;
    for (const x of data.hospitals) view.marker("hospital-" + x.name, [x.lon, x.lat], () => hospitalMarker(x, data.hospitals));
    view.keep("patient-", new Set(live.filter((m) => m.status !== "to_hospital").map((m) => "patient-" + m.id)));
    for (const m of live) if (m.status !== "to_hospital") view.marker("patient-" + m.id, [m.lon, m.lat], () => patientMarker(m.score));
    const shapes = live.flatMap((m) => (m.blocked || []).map((s, i) => ({ id: `barrier-${m.id}-${i}`, s })));
    view.setBlocked(shapes.map((x) => x.s)); view.keep("barrier-", new Set(shapes.map((x) => x.id)));
    for (const x of shapes) view.marker(x.id, middle(x.s), barrierMarker);
  }

  let last = 0;
  function tick(t) {
    if (!alive) return;
    frame = requestAnimationFrame(tick);
    if (!data || document.hidden) return;
    const live = data.missions.filter(moving), slow = t - last > 110;
    if (slow) last = t;
    for (const m of live) {
      const r = rows.get(m.id), left = m.route.seconds - elapsed(m), here = left <= 0;
      if (r && slow) {
        const text = here ? "Sur place" : clock(left); if (r.eta.textContent !== text) r.eta.textContent = text;
        r.gauge.style.transform = `scaleX(${clamp(1 - left / m.route.seconds)})`;
        if (here && r.next.hidden) { r.next.hidden = false; r.next.parentElement.hidden = false; r.state.textContent = `${m.ambulance_id} arrivée ${m.status === "to_patient" ? "auprès du patient" : "à " + m.hospital}`; }
      }
    }
    if (!view) return;
    const bearing = view.map.getBearing();
    for (const a of data.ambulances) {
      const m = live.find((x) => x.ambulance_id === a.id), w = m ? along(m.route.points, elapsed(m)) : { x: a.lon, y: a.lat, dx: 0, dy: 1 };
      const el = view.marker("amb-" + a.id, [w.x, w.y], () => ambulanceMarker(a.id)).getElement();
      el.classList.toggle("idle", !m); el.style.setProperty("--turn", (m ? heading(w) : 0) - bearing + "deg"); el.style.zIndex = 3;
    }
    if (slow) view.setRoutes(live.map((m) => ({ points: remaining(m.route.points, elapsed(m)), color: m.status === "to_hospital" ? view.color("--volet") : m.score === 5 ? "#e70013" : "#b3261e", opacity: open && open !== m.id ? 0.3 : 1 })));
  }
  frame = requestAnimationFrame(tick);

  return {
    update(next) {
      if (!data) {
        $(".types").append(...next.types.map((t, i) => h("label", {}, h("span", { class: `level n${t.score}` }, String(t.score)),
          h("span", {}, h("input", { type: "radio", name: "kind", value: t.id, checked: i === 0 }), TYPES[t.id]))));
      }
      offset = Date.now() / 1000 - next.now;
      data = next; bar.update(data);
      const ids = data.missions.map((m) => m.id), fresh = known ? data.missions.filter((m) => !known.has(m.id)) : [];
      if (fresh.length || (known && known.size > ids.length) || (data.notice && data.notice.id !== this.notice)) { idle(); this.notice = data.notice?.id; }
      const spot = data.spot;
      if (spot && chosen && !chosen.place && spot.lat === chosen.lat && spot.lon === chosen.lon) { if (spot.place) choose({ ...chosen, ...spot }, false); else forget(); }
      known = new Set(ids);
      if (!ids.includes(open)) open = null;
      paint();
      if (fresh.length) {
        forget(); if (narrow.matches) tab("board");
        if (fresh.length === 1) select(fresh[0].id, true);
        else { open = null; for (const r of rows.values()) fill(r); view?.fit(fresh.flatMap((m) => m.route ? m.route.points : [[m.lon, m.lat]]), padding()); }
      }
    },
    destroy() { alive = false; cancelAnimationFrame(frame); clearTimeout(waiting.timer); view?.destroy(); },
  };
});
