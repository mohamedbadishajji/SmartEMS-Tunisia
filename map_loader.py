import osmnx as ox
import networkx as nx
import pickle
import os

def load_tunis_map():
    # Charge depuis cache si déjà téléchargé
    if os.path.exists("data/tunis_graph.pkl"):
        with open("data/tunis_graph.pkl", "rb") as f:
            return pickle.load(f)
    
    print("Téléchargement de la carte de Tunis...")
    G = ox.graph_from_point((36.8188, 10.1663), dist=5000, network_type="drive")
    
    # Ajoute le temps de trajet comme poids
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)
    
    # Sauvegarde pour éviter de retélécharger
    os.makedirs("data", exist_ok=True)
    with open("data/tunis_graph.pkl", "wb") as f:
        pickle.dump(G, f)
    
    print("Carte chargée !")
    return G