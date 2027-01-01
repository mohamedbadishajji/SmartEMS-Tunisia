export default screen((root, emit) => {
  const app = root.querySelector(".app"), $ = (s) => app.querySelector(s);
  let data = null, offset = 0, view = null, alive = true, frame, me, mission = null, turned = 0, seen = null, notice, wrong, started = performance.now();
  const bar = chrome(app, "driver", emit, () => view?.setTheme());
  const elapsed = () => Math.max(0, (Date.now() / 1000 - offset - mission.started_at) * data.speedup);
  const mine = () => data.ambulances.find((a) => a.id === me);

  cityMap(root, app, $(".map"), { zoom: 13.2, pitch: 58 }).then((v) => {
    if (!alive) return v.destroy();
    view = v; if (data) paint();
  }).catch(() => news("Carte indisponible : vérifiez la connexion internet.", true));

  // ---- Prise de poste ----
  const form = $(".login form"), code = $("#code"), codeHelp = $("#code-help");
  const picked = () => new FormData(form).get("ambulance");
  function hint() {
    $(".code").classList.remove("wrong");
    codeHelp.textContent = data.demo_codes ? `Démonstration : le code de ${picked()} est ${data.demo_codes[picked()]}.` : "Le code remis par la régulation.";
  }
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!code.value) { fail("Entrez le code de l’ambulance."); return; }
    emit({ type: "login", ambulance: picked(), code: code.value });
  });
  function fail(text) { $(".code").classList.remove("wrong"); void code.offsetWidth; $(".code").classList.add("wrong"); codeHelp.textContent = text; code.select(); code.focus(); }

  // ---- Actions ----
  const dialog = $(".obstacles"), report = $(".report"), done = $(".done");
  report.prepend(icon("barrier"));
  report.addEventListener("click", () => dialog.showModal());
  $("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  done.addEventListener("click", () => { done.disabled = true; emit({ type: mission.status === "to_patient" ? "pick_up" : "close" }); });
  $(".out").addEventListener("click", () => emit({ type: "logout" }));
  let newsTimer;
  function news(text, soft) {
    const el = $(".news"); el.textContent = text; el.classList.toggle("calm", !!soft); el.classList.add("on");
    clearTimeout(newsTimer); newsTimer = setTimeout(() => el.classList.remove("on"), 6000);
  }

  function paint() {
    const logged = !!me;
    $(".login").hidden = logged; $(".cab").hidden = !logged;
    if (view) {
      for (const x of data.hospitals) view.marker("hospital-" + x.name, [x.lon, x.lat], () => hospitalMarker(x, data.hospitals));
      view.keep("patient", new Set(mission?.status === "to_patient" ? ["patient"] : []));
      if (mission?.status === "to_patient") view.marker("patient", [mission.lon, mission.lat], () => patientMarker(mission.score));
      const shapes = mission?.blocked || []; view.setBlocked(shapes);
      view.keep("barrier-", new Set(shapes.map((_, i) => `barrier-${mission.id}-${i}`)));
      shapes.forEach((s, i) => view.marker(`barrier-${mission.id}-${i}`, middle(s), barrierMarker));
      if (!mission) view.setRoutes([]);
    }
    if (!logged) return;
    $(".cab").classList.toggle("free", !mission); $(".turn").hidden = !mission;
    const what = $(".goal-what"), place = $(".goal-place");
    if (!mission) {
      what.textContent = `${me}, vous êtes disponible.`; place.replaceChildren("La prochaine mission s’affichera ici."); return;
    }
    const first = mission.status === "to_patient";
    what.textContent = first ? `${TYPES[mission.type]}, niveau\u00a0${mission.score}` : "Patient à bord";
    place.replaceChildren(first ? plate(mission.place, mission.local_place) : plate("Hôpital " + mission.hospital));
    done.textContent = first ? "Patient à bord" : "Arrivé à l’hôpital";
  }

  // ---- Conduite ----
  const metres = (a, b) => Math.hypot((b[0] - a[0]) * Math.cos((a[1] * Math.PI) / 180), b[1] - a[1]) * 111195;
  const length = (points) => points.reduce((sum, p, i) => (i ? sum + metres(points[i - 1], p) : 0), 0);
  const far = (m) => m >= 950 ? (m / 1000).toFixed(1).replace(".", ",") + "\u00a0km" : Math.max(10, Math.round(m / 10) * 10) + "\u00a0m";
  const arrow = icon("arrow", 44); $(".turn-arrow").append(arrow);
  const sign = (name) => arrow.firstChild.setAttribute("d", ICONS[name]);
  const sheet = $(".sheet"), top = 170;
  let last = 0, under = 190;
  // Garde l’ambulance juste au-dessus du panneau, quelle que soit la taille de l’écran.
  function room() {
    const box = $(".map").getBoundingClientRect(), covered = box.bottom - sheet.getBoundingClientRect().top;
    under = clamp(top + 2 * (covered + 75) - box.height, 0, Math.max(0, box.height - top - 20));
  }
  function tick(t) {
    if (!alive) return;
    frame = requestAnimationFrame(tick);
    if (!data || document.hidden) return;
    const slow = t - last > 200; if (slow) { last = t; if (mission) room(); }
    let here = null;
    if (mission) {
      const { points, seconds, streets } = mission.route, s = elapsed(), left = seconds - s; here = along(points, s);
      if (slow) {
        const path = remaining(points, s);
        $(".eta").textContent = left > 0 ? clock(left) : "Sur place";
        $(".left").textContent = left > 0 ? far(length(path)) : "0\u00a0m";
        done.disabled = left > 0; report.disabled = left <= 0;
        const next = streets.find((x) => x.t > s + 1);
        sign(left > 0 ? "arrow" : "check");
        if (left <= 0) { arrow.style.transform = ""; $(".turn-far").textContent = "Vous êtes arrivé"; $(".turn-street").textContent = mission.status === "to_patient" ? mission.place : "Hôpital " + mission.hospital; }
        else {
          const at = next ? next.t : seconds, turn = next ? ((heading(along(points, at + 3)) - heading(along(points, at - 3)) + 540) % 360) - 180 : 0;
          arrow.style.transform = `rotate(${Math.round(turn / 15) * 15}deg)`;
          const end = along(points, at);
          $(".turn-far").textContent = far(length([[here.x, here.y], ...points.slice(here.i + 1, end.i + 1), [end.x, end.y]]));
          $(".turn-street").textContent = next ? next.name : mission.status === "to_patient" ? "Auprès du patient" : "Hôpital " + mission.hospital;
        }
        view?.setRoutes([{ points: path, color: mission.status === "to_patient" ? "#e70013" : view.color("--volet") }]);
      }
    }
    if (!view) return;
    const map = view.map, side = innerWidth > 760 && !me ? 460 : 0;
    if (here) {
      const aim = heading(here); turned += (((aim - turned + 540) % 360) - 180) * (calm.matches ? 1 : 0.06);
      map.jumpTo({ center: [here.x, here.y], bearing: turned, pitch: 62, zoom: 15.7, padding: { top, bottom: under, left: 0, right: 0 } });
    } else if (!map.isMoving() || !me) {
      const a = me ? mine() : data.ambulances.find((x) => x.id === picked()) || data.ambulances[0], c = map.getCenter(), k = calm.matches ? 1 : 0.045;
      if (!me || t - started < 4000) map.jumpTo({ center: [mix(c.lng, a.lon, k), mix(c.lat, a.lat, k)], bearing: calm.matches ? 0 : ((t / 1000) * 3) % 360, pitch: 58, zoom: mix(map.getZoom(), me ? 15 : 14.6, k), padding: { left: side, right: 0, top: 0, bottom: me ? 160 : 0 } });
    }
    const bearing = map.getBearing();
    for (const a of data.ambulances) {
      const own = a.id === me && here, w = own ? here : { x: a.lon, y: a.lat };
      const el = view.marker("amb-" + a.id, [w.x, w.y], () => ambulanceMarker(a.id)).getElement();
      el.classList.toggle("idle", a.status === "available"); el.style.setProperty("--turn", (own ? heading(here) : 0) - bearing + "deg");
      el.hidden = !own && a.status !== "available";  // les autres ambulances en mission ne sont pas suivies ici
    }
  }
  frame = requestAnimationFrame(tick);

  return {
    update(next) {
      const firstTime = !data;
      offset = Date.now() / 1000 - next.now; data = next; bar.update({ ...next, notice: null });
      if (firstTime) {
        $(".pick").append(...next.ambulances.map((a, i) => h("label", {}, ambulanceMarker(a.id), h("span", {}, h("input", { type: "radio", name: "ambulance", value: a.id, checked: i === 0, onchange: hint }), a.id), h("small", {}))));
        $(".choices").append(...next.obstacles.map((o) => h("button", { class: "btn", type: "button", onclick: () => { dialog.close(); report.disabled = true; emit({ type: "obstacle", kind: o }); } }, o)));
        notice = next.notice?.id;
      }
      next.ambulances.forEach((a, i) => { const free = a.status === "available"; $(".pick").querySelectorAll("small")[i].replaceChildren(h("span", { class: "dot" + (free ? "" : " busy") }), free ? "Libre" : "En mission"); });
      if (me !== next.me) { me = next.me; started = performance.now(); code.value = ""; seen = null; }
      if (firstTime || (!me && !codeHelp.textContent)) hint();
      if (next.error && next.error !== wrong) { wrong = next.error; fail("Code incorrect pour cette ambulance."); }
      mission = (me && next.missions[0]) || null;
      if (!mission && dialog.open) dialog.close();
      paint();
      if (next.notice && next.notice.id !== notice) { notice = next.notice.id; news(next.notice.text, true); }
      else if (mission && mission.id !== seen) news(`Nouvelle mission : ${TYPES[mission.type]}, ${mission.place}`);
      seen = mission?.id ?? null;
    },
    destroy() { alive = false; cancelAnimationFrame(frame); clearTimeout(newsTimer); view?.destroy(); },
  };
});
