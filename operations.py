"""
État partagé des opérations. Le dispatcher et les chauffeurs lisent et modifient
la même base SQLite : un envoi décidé sur un écran apparaît aussitôt sur l’autre.
"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

import config
from dispatcher import by_priority, rank_ambulances
from router import (detour, nearest_node, next_segment, position_at, route_between, segment_shape, street_at,
                    traffic_factor)
from triage_scorer import ACTIONS, calculate_triage_score, needs_ambulance

MOVING = ("to_patient", "to_hospital")


def minutes(seconds):
    return f"{seconds / 60:.1f}".replace(".", ",") + "\u00a0min"


def elapsed(mission, now):
    """Secondes simulées depuis le début du trajet en cours."""
    return max(0.0, (now - mission["started_at"]) * config.SPEEDUP)


def arrived(mission, now):
    return mission["status"] in MOVING and elapsed(mission, now) >= mission["route"]["seconds"]


class Operations:
    def __init__(self, G, path, traffic=None):
        self.G, self.path = G, path
        self.traffic = traffic or (lambda: traffic_factor(datetime.now().hour))
        with self._transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS ambulances (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
            # AUTOINCREMENT : un numéro effacé ne resservira jamais à une autre mission.
            db.execute("CREATE TABLE IF NOT EXISTS missions (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)")
            if not db.execute("SELECT 1 FROM ambulances").fetchone():
                self._seed(db)

    # ---- Lecture ----
    def ambulances(self):
        with self._transaction(write=False) as db:
            return self._ambulances(db)

    def missions(self):
        with self._transaction(write=False) as db:
            return self._missions(db)

    def mission(self, mission_id):
        with self._transaction(write=False) as db:
            return self._mission(db, mission_id)

    def mission_of(self, ambulance_id):
        """Mission en cours de cette ambulance, s’il y en a une."""
        return next((m for m in self.missions()
                     if m["ambulance_id"] == ambulance_id and m["status"] in MOVING), None)

    def segment_shape(self, a, b):
        return segment_shape(self.G, a, b)

    # ---- Actions ----
    def create(self, alerts, now):
        """Enregistre des alertes, puis envoie les ambulances aux cas les plus graves d’abord."""
        prepared = []
        for alert in alerts:  # on vérifie toutes les positions avant d’enregistrer quoi que ce soit
            node, _ = nearest_node(self.G, alert["lat"], alert["lon"])
            score = calculate_triage_score(alert["type"])["score"]
            place = (alert["place"], alert.get("local_place")) if alert.get("place") else street_at(self.G, node)
            prepared.append({
                "created_at": now, "type": alert["type"], "score": score, "lat": alert["lat"], "lon": alert["lon"],
                "place": place[0], "local_place": place[1], "node": node,
                "status": "waiting" if needs_ambulance(score) else "closed",
                "ambulance_id": None, "hospital": None, "route": None, "started_at": None,
                "blocked": [], "candidates": [], "outcome": None,
                "events": [{"at": now, "text": f"Alerte reçue, niveau {score}. {ACTIONS[score]}."}],
            })
        with self._transaction() as db:
            ids = []
            for m in prepared:
                ids.append(db.execute("INSERT INTO missions (data) VALUES (?)", (json.dumps(m),)).lastrowid)
            self._assign_waiting(db, now)
            return [self._mission(db, i) for i in ids]

    def report_obstacle(self, mission_id, kind, now):
        """Ferme le tronçon devant l’ambulance et cherche une autre solution."""
        with self._transaction() as db:
            m = self._mission(db, mission_id)
            ahead = next_segment(self.G, m["route"], elapsed(m, now)) if m["status"] in MOVING else None
            if ahead is None:
                m["outcome"] = "arrived"
                return self._save(db, m)
            crossing, segment = ahead
            m["blocked"].append(segment)
            street = self.G.edges[segment].get("name") or "rue sans nom"
            self._log(m, now, f"{kind} : {street}.")

            before = m["route"]["seconds"] - elapsed(m, now)
            best = self._best_detour(m, crossing, now)
            if best:
                m.update(best, started_at=now, outcome="rerouted")
                delta = m["route"]["seconds"] - before
                change = "même durée" if abs(delta) < 3 else f"{'+' if delta > 0 else '−'}{minutes(abs(delta))}"
                self._log(m, now, f"Nouvel itinéraire, {change}.")
            elif m["status"] == "to_hospital":
                m["outcome"] = "stuck"  # le patient est à bord : jamais d’abandon
                self._log(m, now, "Aucun autre itinéraire vers un hôpital.")
            else:
                self._replace_ambulance(db, m, now)
            return self._save(db, m)

    def pick_up(self, mission_id, now):
        """Le patient est à bord : départ vers l’hôpital le plus rapide à rejoindre."""
        with self._transaction() as db:
            m = self._mission(db, mission_id)
            if m["status"] != "to_patient" or not arrived(m, now):
                return m
            best = self._fastest_hospital(m["node"], m["blocked"]) or self._fastest_hospital(m["node"], [])
            m.update(best, status="to_hospital", started_at=now, outcome=None)
            self._log(m, now, f"Patient à bord. Direction {m['hospital']}, {minutes(m['route']['seconds'])}.")
            return self._save(db, m)

    def close(self, mission_id, now):
        """Termine la mission et libère l’ambulance pour l’alerte en attente la plus grave."""
        with self._transaction() as db:
            m = self._mission(db, mission_id)
            if m["status"] == "closed":
                return m
            finished = m["status"] == "to_hospital" and arrived(m, now)
            if m["ambulance_id"]:
                self._release(db, m, elapsed(m, now))
            self._log(m, now, "Mission terminée." if finished else "Mission annulée.")
            m["status"] = "closed"
            self._save(db, m)
            self._assign_waiting(db, now)
            return m

    def set_status(self, ambulance_id, status):
        with self._transaction() as db:
            self._update_ambulance(db, ambulance_id, status=status)

    def reset(self):
        with self._transaction() as db:
            self._seed(db)

    # ---- Règles ----
    def _assign_waiting(self, db, now):
        for m in by_priority([m for m in self._missions(db) if m["status"] == "waiting"]):
            if self._send_best(db, m, now):
                self._save(db, m)

    def _send_best(self, db, m, now):
        ranked = rank_ambulances(self.G, self._ambulances(db), m["lat"], m["lon"], m["blocked"], self.traffic())
        if not ranked:
            return False
        best = ranked[0]
        m.update(status="to_patient", ambulance_id=best["id"], route=best["route"], started_at=now,
                 candidates=[{k: r[k] for k in ("id", "km", "seconds")} for r in ranked])
        self._update_ambulance(db, best["id"], status="busy")
        self._log(m, now, f"{best['id']} envoyée, arrivée dans {minutes(best['seconds'])}.")
        return True

    def _replace_ambulance(self, db, m, now):
        blocked = {"ambulance_id": m["ambulance_id"], "route": m["route"]}
        done = elapsed(m, now)
        if self._send_best(db, m, now):  # l’ambulance bloquée est encore occupée, donc écartée
            m["outcome"] = "replaced"
        else:
            m.update(status="waiting", outcome="waiting", ambulance_id=None, route=None, started_at=None)
            self._log(m, now, "Aucune autre ambulance disponible. Alerte remise en attente.")
        self._release(db, blocked, done)

    def _best_detour(self, m, crossing, now):
        goals = ([(h["name"], nearest_node(self.G, h["lat"], h["lon"])[0]) for h in config.HOSPITALS]
                 if m["status"] == "to_hospital" else [(None, m["node"])])
        found = []
        for name, node in goals:
            route = detour(self.G, m["route"], elapsed(m, now), crossing, node, m["blocked"], self.traffic())
            if route:
                found.append({"hospital": name, "route": route})
        return min(found, key=lambda f: f["route"]["seconds"], default=None)

    def _fastest_hospital(self, node, blocked):
        found = []
        for h in config.HOSPITALS:
            route = route_between(self.G, node, nearest_node(self.G, h["lat"], h["lon"])[0], blocked, self.traffic())
            if route:
                found.append({"hospital": h["name"], "route": route})
        return min(found, key=lambda f: f["route"]["seconds"], default=None)

    def _release(self, db, m, done):
        """Rend l’ambulance disponible là où elle se trouve."""
        lon, lat = position_at(m["route"], done)
        self._update_ambulance(db, m["ambulance_id"], status="available", lat=lat, lon=lon)

    @staticmethod
    def _log(m, now, text):
        m["events"].append({"at": now, "text": text})

    # ---- Base de données ----
    @contextmanager
    def _transaction(self, write=True):
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def _seed(self, db):
        db.execute("DELETE FROM missions")
        db.execute("DELETE FROM ambulances")
        for a in config.AMBULANCES:
            db.execute("INSERT INTO ambulances VALUES (?, ?)", (a["id"], json.dumps({**a, "status": "available"})))

    def _ambulances(self, db):
        return [json.loads(d) for d, in db.execute("SELECT data FROM ambulances ORDER BY id")]

    def _update_ambulance(self, db, ambulance_id, **changes):
        data, = db.execute("SELECT data FROM ambulances WHERE id = ?", (ambulance_id,)).fetchone()
        db.execute("UPDATE ambulances SET data = ? WHERE id = ?",
                   (json.dumps({**json.loads(data), **changes}), ambulance_id))

    def _missions(self, db):
        return [{"id": i, **json.loads(d)} for i, d in db.execute("SELECT id, data FROM missions ORDER BY id")]

    def _mission(self, db, mission_id):
        i, d = db.execute("SELECT id, data FROM missions WHERE id = ?", (mission_id,)).fetchone()
        return {"id": i, **json.loads(d)}

    def _save(self, db, m):
        data = {k: v for k, v in m.items() if k != "id"}
        db.execute("UPDATE missions SET data = ? WHERE id = ?", (json.dumps(data), m["id"]))
        return m
