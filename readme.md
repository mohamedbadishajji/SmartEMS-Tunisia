# SmartEMS Tunisia

**L'ambulance la plus proche n'est pas toujours la plus rapide.** SmartEMS calcule le vrai temps de trajet de chaque ambulance du Grand Tunis, envoie la plus rapide et change d'itinéraire dès qu'une rue se ferme.

Humanovators 2.0, Challenge 1 : Dynamic Vehicle Routing for EMS. Équipe ENSIT IEEE Student Branch.

![Écran de régulation : carte 3D, alertes à gauche, missions à droite](static/apercu-regulation.webp)

> Ceci est une démonstration. Pour une urgence réelle en Tunisie, appelez le SAMU au **190**.

## Lancer l'application

Il faut Python 3.11 et une connexion internet (fond de carte, polices, bibliothèques 3D).

```bash
py -3.11 -m pip install -r requirements.txt
py -3.11 -m streamlit run app.py
```

Une seule commande ouvre les trois écrans :

| Écran | Adresse | Rôle |
|---|---|---|
| Accueil | `/` | Un envoi réel raconté en 3D, au fil du défilement |
| Régulation | `/regulation` | Lancer une alerte, simuler une vague, suivre les missions |
| Chauffeur | `/chauffeur` | Itinéraire, temps restant, signaler un obstacle |

### Démonstration en deux minutes

1. Ouvrez la régulation dans un onglet et le chauffeur dans un autre, ou sur un téléphone du même réseau avec l'adresse « Network URL » affichée au lancement.
2. Côté chauffeur, choisissez une ambulance. Les codes de démonstration sont affichés à l'écran (`1111`, `2222`, `3333`).
3. Côté régulation, lancez une alerte : la mission arrive aussitôt chez le chauffeur concerné.
4. Le chauffeur signale un obstacle : le nouvel itinéraire apparaît sur les deux écrans.

Le temps est simulé dix fois plus vite que la réalité (`SPEEDUP` dans `config.py`).

## Comment ça marche

1. **Triage.** Chaque type d'urgence a un niveau de 1 à 5. Une ambulance part à partir du niveau 4.
2. **Envoi.** Les cas les plus graves sont servis en premier. Pour chacun, on calcule l'itinéraire de toutes les ambulances libres et on envoie la plus rapide. S'il n'en reste aucune, l'alerte attend la prochaine ambulance libérée.
3. **Obstacle.** Le tronçon situé après le prochain carrefour où l'ambulance peut tourner, à 30 secondes au plus, est fermé et un détour est calculé. Sans détour possible, une autre ambulance prend le relais. Si le patient est déjà à bord, la mission n'est jamais abandonnée.
4. **Hôpital.** Une fois le patient à bord, l'ambulance part vers l'hôpital le plus rapide à rejoindre. À la fin, elle redevient disponible là où elle se trouve.

L'itinéraire est calculé par un Dijkstra bidirectionnel sur 57 606 carrefours : environ 70 ms par trajet, contre 120 ms pour A* sur la même carte, avec le même résultat.

## Organisation du code

```
app.py                  Point d'entrée, les trois pages
home.py dashboard.py driver.py   Une page chacun, quelques lignes
ui.py                   Lien entre Python et les écrans
actions.py              Ce que chaque écran a le droit de demander
operations.py           Missions et ambulances, partagées dans data/live.db (SQLite)
dispatcher.py           Classement des ambulances et priorité des alertes
router.py               Itinéraires, obstacles, détours
triage_scorer.py        Niveaux d'urgence
emergency_generator.py  Urgences au hasard pour la simulation
map_loader.py           Carte du Grand Tunis
config.py               Ambulances, hôpitaux, quartiers, réglages
main.py                 Démonstration en ligne de commande
frontend/               HTML, CSS et JavaScript des écrans
static/                 Fichiers chargés par le navigateur
scripts/build_assets.py Recrée static/ après un changement de carte
tests/                  Tests automatiques
```

## Tests

```bash
py -3.11 -m pip install -r requirements-dev.txt
py -3.11 -m pytest
```

## Réglages

**Vrais codes des chauffeurs.** Créez `.streamlit/secrets.toml`, qui n'est jamais envoyé sur GitHub. Les codes de démonstration disparaissent alors de l'écran.

```toml
[driver_codes]
AMB-01 = "votre-code"
AMB-02 = "votre-code"
AMB-03 = "votre-code"
```

**Nouvelle carte.** Supprimez `data/tunis_graph.pkl.gz`, puis lancez `py -3.11 scripts/build_assets.py` : la carte est téléchargée à nouveau et `static/` est recréé. Comptez plusieurs minutes.

## Limites à connaître

- **Le triage doit être validé par des médecins.** Les niveaux viennent du prototype du hackathon.
- **Les positions des ambulances sont fictives.** OpenStreetMap ne recense aucune station à ces endroits.
- **Le trafic est une hypothèse** : trajets 1,5 fois plus longs de 7 h à 9 h et de 17 h à 19 h. Il faudrait de vrais temps de trajet du SAMU pour la calibrer.
- **Seuls les chauffeurs ont un code.** L'écran de régulation est ouvert à toute personne qui a l'adresse.
- Les distances entre ambulance et patient sont données à vol d'oiseau. Les temps suivent les rues.

## Sources

Routes, hôpitaux et noms de quartiers : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright), licence ODbL. Fond de carte : [OpenFreeMap](https://openfreemap.org). Affichage : [Streamlit](https://streamlit.io), [MapLibre GL](https://maplibre.org), [Three.js](https://threejs.org). Calcul : [NetworkX](https://networkx.org), [OSMnx](https://osmnx.readthedocs.io).
