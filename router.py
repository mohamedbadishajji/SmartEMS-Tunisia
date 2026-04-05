import osmnx as ox
import networkx as nx

def get_nearest_node(G, lat, lon):
    return ox.distance.nearest_nodes(G, lon, lat)

def calculate_route(G, origin_lat, origin_lon, dest_lat, dest_lon):
    """
    Calcule la route la plus rapide entre deux points
    """
    origin_node = get_nearest_node(G, origin_lat, origin_lon)
    dest_node   = get_nearest_node(G, dest_lat, dest_lon)

    try:
        route = nx.astar_path(
            G,
            origin_node,
            dest_node,
            weight="travel_time"
        )

        total_time = sum(
            G[route[i]][route[i+1]][0].get("travel_time", 60)
            for i in range(len(route) - 1)
        )

        return {
            "route": route,
            "travel_time_seconds": total_time,
            "travel_time_minutes": round(total_time / 60, 2)
        }

    except nx.NetworkXNoPath:
        return None


def reroute(G, current_lat, current_lon, dest_lat, dest_lon, blocked_edges=[]):
    """
    Recalcule une nouvelle route en évitant les edges bloqués
    """
    # Crée une copie du graphe pour ne pas modifier l'original
    G_temp = G.copy()

    # Supprime tous les edges bloqués dans les deux sens
    for u, v in blocked_edges:
        if G_temp.has_edge(u, v):
            G_temp.remove_edge(u, v)
        if G_temp.has_edge(v, u):
            G_temp.remove_edge(v, u)

    # Trouve les noeuds les plus proches
    origin_node = get_nearest_node(G_temp, current_lat, current_lon)
    dest_node   = get_nearest_node(G_temp, dest_lat, dest_lon)

    try:
        route = nx.astar_path(
            G_temp,
            origin_node,
            dest_node,
            weight="travel_time"
        )

        total_time = sum(
            G_temp[route[i]][route[i+1]][0].get("travel_time", 60)
            for i in range(len(route) - 1)
        )

        return {
            "route": route,
            "travel_time_seconds": total_time,
            "travel_time_minutes": round(total_time / 60, 2)
        }

    except nx.NetworkXNoPath:
        # Si aucun chemin trouvé, essaie avec Dijkstra
        try:
            route = nx.dijkstra_path(
                G_temp,
                origin_node,
                dest_node,
                weight="travel_time"
            )

            total_time = sum(
                G_temp[route[i]][route[i+1]][0].get("travel_time", 60)
                for i in range(len(route) - 1)
            )

            return {
                "route": route,
                "travel_time_seconds": total_time,
                "travel_time_minutes": round(total_time / 60, 2)
            }
        except:
            return None
            