export default screen((root, emit) => {
  const app = root.querySelector(".app"), $ = (s) => app.querySelector(s), $$ = (s) => [...app.querySelectorAll(s)];
  let city, story, paint, alive = true, frame;
  const bar = chrome(app, "home", emit, () => paint?.());

  for (const a of $$("[data-open]")) a.addEventListener("click", (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); emit({ type: "open", page: a.dataset.open });
  });
  $(".device.wide img").src = asset("apercu-regulation.webp");
  $(".device.phone img").src = asset("apercu-chauffeur.webp");
  // Les écrans s’inclinent vers le pointeur.
  for (const d of $$(".device")) {
    d.addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse" || calm.matches) return;
      const r = d.getBoundingClientRect();
      d.style.setProperty("--ry", ((e.clientX - r.left) / r.width - 0.5) * 9 + "deg");
      d.style.setProperty("--rx", -((e.clientY - r.top) / r.height - 0.5) * 7 + "deg");
    });
    d.addEventListener("pointerleave", () => { d.style.removeProperty("--rx"); d.style.removeProperty("--ry"); });
  }

  // ---- Histoire ----
  const text = (name, value) => { app.querySelector(`[data-text="${name}"]`).textContent = value; };
  function write() {
    const list = [...story.ambulances].sort((a, b) => a.seconds - b.seconds), first = list[0];
    const nearest = [...list].sort((a, b) => a.km - b.km)[0], slowest = list.at(-1).seconds;
    const km = (x) => x.toFixed(1).replace(".", ",") + "\u00a0km";
    $(".where").replaceChildren(plate(story.street, story.local_street));
    text("compare", `À vol d’oiseau, ${nearest.id} est la plus proche (${km(nearest.km)}), mais elle doit contourner le lac. ${first.id} part de plus loin et arrive ${minutes(nearest.seconds - first.seconds)} plus tôt.`);
    $(".race").replaceChildren(...list.map((a) => h("li", { class: a === first && "first" },
      h("span", {}, a.id, h("small", {}, km(a.km))),
      h("span", { class: "track" }, h("i", { style: `--share:${a.seconds / slowest}` })), h("b", {}, minutes(a.seconds)))));
    text("departTitle", `${first.id} part`);
    text("blockedTitle", `${story.obstacle.street} est fermée`);
    text("detour", `Le détour coûte ${minutes(story.obstacle.extra)}. Même ainsi, ${first.id} atteint La Goulette ${minutes(nearest.seconds - first.seconds - story.obstacle.extra)} avant ${nearest.id}.`);
    text("hospitalTitle", `Patient à bord, direction ${story.hospital}`);
    text("hospital", `C’est l’hôpital le plus rapide à rejoindre depuis la rue Hannibal : ${minutes(story.to_hospital.at(-1)[2])}. À l’arrivée, l’ambulance redevient disponible sur place pour l’alerte suivante.`);
  }

  async function start() {
    story = await fetch(asset("story.json")).then((r) => r.json());
    write();
    try { city = await buildCity($("canvas"), app, story); } catch (error) { console.warn("Maquette 3D indisponible :", error); return; }
    if (!alive) return city.destroy();
    const { pose, common, toKm } = city;
    const at = ([x, y]) => [x / 1000, -y / 1000], patient = at(story.patient), hospital = story.hospitals.find((x) => x.name === story.hospital);
    const cars = story.ambulances.map((a) => ({ ...a, points: toKm(a.route), model: city.ambulance(), line: city.ribbon(toKm(a.route), a.id === story.sent ? { order: 4 } : { min: 3.5 }), sent: a.id === story.sent }));
    const hero = cars.find((c) => c.sent);
    const detour = city.ribbon(toKm(story.detour)), last = city.ribbon(toKm(story.to_hospital));
    const closed = city.ribbon(toKm(story.obstacle.shape), { min: 9, world: 0.013, order: 5 });
    common.uWaveAt.value.set(...patient);

    const tag = (content) => { const el = h("div", { class: "tag" }, h("span", {}, content)); $(".tags").append(el); return el; };
    const chip = (label, cls = "") => h("span", { class: "chip " + cls }, label);
    for (const c of cars) { c.label = chip(c.id, c.sent ? "win" : ""); c.tag = tag(c.label); }
    const patientTag = tag(chip(story.street, "win")), closedTag = tag(chip([icon("barrier", 18), "Fermée"], "warn"));
    const hospitalTag = tag(plate(story.hospital));
    const lake = tag(h("span", { class: "water" }, "Lac de Tunis"));
    const mid = at(story.obstacle.shape[Math.floor(story.obstacle.shape.length / 2)]);

    paint = () => {
      const color = city.recolor();
      for (const c of cars) c.line.u.uColor.value.set(color(c.sent ? "--urgence" : "--encre"));
      detour.u.uColor.value.set(color("--urgence")); last.u.uColor.value.set(color("--urgence")); closed.u.uColor.value.set("#ffb938");
    };
    paint();

    const steps = $$(".step"), timer = $(".timer"), digits = $(".timer-value"), race = $(".race"), stage = $(".stage-view");
    const goal = { ...pose };
    let visible = true, wave = 0, heading = null, began = performance.now(), before = began, step = -1;
    const watch = new IntersectionObserver(([e]) => { visible = e.isIntersecting; }); watch.observe(stage);

    function read() {  // étape sous le milieu de l’écran, et avancement dans cette étape
      const middle = innerHeight / 2;
      let i = steps.findIndex((s) => s.getBoundingClientRect().bottom > middle);
      if (i < 0) i = steps.length - 1;
      const r = steps[i].getBoundingClientRect();
      return [i, clamp((middle - r.top) / r.height)];
    }
    const view = (x, z, dist, pitch, turn) => Object.assign(goal, { x, z, dist, pitch, heading: turn });
    function follow(car, where, dist, pitch) {  // caméra derrière l’ambulance
      const angle = (Math.atan2(where.dx, -where.dy) * 180) / Math.PI - 42;  // de trois quarts, pour voir le flanc
      heading = heading ?? angle;
      heading += (((angle - heading + 540) % 360) - 180) * 0.04;
      view(where.x, where.y, dist, pitch, heading);
    }

    function draw(nowMs) {
      if (!alive) return;
      frame = requestAnimationFrame(draw);
      if (!visible || document.hidden) { before = nowMs; return; }
      const dt = Math.min(0.05, (nowMs - before) / 1000), s = (nowMs - began) / 1000; before = nowMs;
      const [i, p] = read(), cut = i !== step; step = i;
      if (cut && i !== 3 && i !== 5) heading = null;
      common.uReveal.value = calm.matches ? 99 : 26 * ease(clamp(s / 2.6));

      for (const c of cars) c.line.visible = false;
      detour.visible = last.visible = closed.visible = false;
      let running = hero.points, elapsed = 0, heroT = 0;
      wave = 0;
      if (i === 0) {
        view(2.6, -0.2, 17, 46, calm.matches ? 14 : 14 + Math.sin(s / 9) * 9);
      } else if (i === 1) {
        wave = ease(clamp(p * 1.6)) * 12;
        view(patient[0] - 0.6, patient[1], mix(5.5, 9, ease(p)), 48, mix(-24, 6, p));
      } else if (i === 2) {
        view(3.6, -0.6, 21, 62, 4);
        for (const c of cars) { c.line.visible = true; c.line.u.uTo.value = ease(clamp(p * 1.9)) * c.seconds; c.line.u.uAlpha.value = c.sent ? 1 : 0.55; }
      } else if (i === 3) {
        heroT = mix(0, story.obstacle.at, ease(p)); elapsed = heroT;
        hero.line.visible = true; hero.line.u.uTo.value = 1e9; hero.line.u.uAlpha.value = 1;
        follow(hero, along(hero.points, heroT), 0.3, 24);
      } else if (i === 4) {
        heroT = story.obstacle.at; elapsed = heroT;
        hero.line.visible = true; hero.line.u.uTo.value = 1e9; hero.line.u.uAlpha.value = 0.35; closed.visible = true;
        view(mid[0], mid[1], 0.62, 42, mix(70, 125, ease(p)));
      } else if (i === 5) {
        const go = ease(clamp((p - 0.1) / 0.85));
        running = detour.points; heroT = go * detour.total; elapsed = story.obstacle.at + heroT;
        detour.visible = closed.visible = true; detour.u.uTo.value = mix(0, detour.total, clamp(p * 7));
        follow(hero, along(running, heroT), mix(0.4, 6.5, Math.sin(go * Math.PI) ** 2), mix(26, 46, Math.sin(go * Math.PI) ** 2));
      } else {
        const go = ease(clamp((p - 0.12) / 0.75));
        running = last.points; heroT = go * last.total; elapsed = story.obstacle.at + detour.total + heroT;
        last.visible = true; last.u.uTo.value = mix(0, last.total, clamp(p * 5));
        view(mix(patient[0], last.points.at(-1)[0], 0.5), mix(patient[1], last.points.at(-1)[1], 0.5), 9.5, 52, mix(-20, 8, p));
      }
      common.uWave.value = i === 1 ? 1 - ease(clamp((p - 0.75) * 4)) * 0.6 : 0; common.uWaveR.value = wave;

      // La caméra rejoint sa cible en douceur, quelle que soit la vitesse de défilement.
      const k = calm.matches ? 1 : 1 - Math.exp(-dt * (i === 3 || i === 5 ? 5 : 3.2));
      for (const key of ["x", "z", "pitch"]) pose[key] = mix(pose[key], goal[key], k);
      pose.dist = Math.exp(mix(Math.log(pose.dist), Math.log(goal.dist), k));
      pose.heading += (((goal.heading - pose.heading + 540) % 360) - 180) * k;

      const size = Math.max(5.6, pose.dist * 58) / 5.6 / 1000;  // agrandie pour rester lisible vue de haut
      for (const c of cars) {
        const line = c.sent ? running : c.points, where = along(line, c.sent ? heroT : 0);
        c.model.visible = c.sent || i < 3;
        c.model.position.set(where.x, 0, where.y); c.model.scale.setScalar(size);
        c.model.rotation.y = Math.atan2(-where.dy, where.dx); c.model.blink(s + (c.sent ? 0 : 0.3));
        c.tag.classList.toggle("off", !(i === 2 || (c.sent && i === 6)));
      }
      patientTag.classList.toggle("off", !(i === 1 || i === 2));
      closedTag.classList.toggle("off", !(i === 4 || (i === 5 && p < 0.15)));
      hospitalTag.classList.toggle("off", i !== 6); lake.classList.toggle("off", !(i === 1 || i === 2 || (i === 5 && p > 0.25 && p < 0.8)));
      if (i === 2) race.style.setProperty("--t", ease(clamp(p * 1.9)));
      timer.classList.toggle("on", i > 0);
      const value = clock(elapsed); if (digits.textContent !== value) digits.textContent = value;

      city.render();
      for (const c of cars) city.place(c.tag, c.model.position.x, c.model.position.z, size * 3);
      city.place(patientTag, ...patient); city.place(closedTag, ...mid); city.place(lake, 4.6, 0.1); city.place(hospitalTag, ...at(hospital.at));
      if (!stage.classList.contains("ready")) stage.classList.add("ready");
    }
    frame = requestAnimationFrame(draw);
  }
  start();

  let drawn = "";
  return {
    update(data) {
      bar.update(data);
      const active = data.missions.filter((m) => m.status.startsWith("to_")).length, waiting = data.missions.filter((m) => m.status === "waiting").length;
      $('[data-now="dispatch"]').textContent = `${plural(active, "mission en cours", "missions en cours")}, ${waiting} en attente`;
      $('[data-now="driver"]').textContent = plural(data.ambulances.length, "ambulance", "ambulances");
      const key = JSON.stringify(data.levels);
      if (key === drawn) return;
      drawn = key;
      $(".levels ol").replaceChildren(...data.levels.map((l, i) => h("li", { class: l.score >= 4 && "hot", style: `--i:${i}` },
        h("span", { class: "n" }, String(l.score)), h("span", { class: "what" }, l.types.map((t) => TYPES[t]).join(", ")), h("span", { class: "do" }, l.action))));
    },
    destroy() { alive = false; cancelAnimationFrame(frame); city?.destroy(); },
  };
});
