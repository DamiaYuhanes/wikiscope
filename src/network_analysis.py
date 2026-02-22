import pandas as pd
import networkx as nx
from pathlib import Path


def build_sequential_editor_network(df: pd.DataFrame) -> nx.DiGraph:
    """
    Builds a directed graph where an edge A -> B means editor B edited
    immediately after editor A in the revision sequence.
    """
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["user"] = df["user"].fillna("Unknown")
    df = df.sort_values("timestamp")

    G = nx.DiGraph()

    prev_user = None
    for _, row in df.iterrows():
        current_user = str(row["user"]).strip() or "Unknown"

        if not G.has_node(current_user):
            G.add_node(current_user)

        if prev_user and prev_user != current_user:
            if G.has_edge(prev_user, current_user):
                G[prev_user][current_user]["weight"] += 1
            else:
                G.add_edge(prev_user, current_user, weight=1)

        prev_user = current_user

    return G


def main():
    input_file = Path("data/raw/wikipedia_revisions.csv")
    df = pd.read_csv(input_file)

    G = build_sequential_editor_network(df)

    print("=== Editor Interaction Network Summary ===")
    print("Nodes (editors):", G.number_of_nodes())
    print("Edges (sequential edit transitions):", G.number_of_edges())

    if G.number_of_nodes() == 0:
        print("No nodes found. Check input data.")
        return

    # Degree centrality
    degree_centrality = nx.degree_centrality(G)
    top_degree = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:10]

    # In-degree / out-degree
    in_degrees = sorted(G.in_degree(), key=lambda x: x[1], reverse=True)[:10]
    out_degrees = sorted(G.out_degree(), key=lambda x: x[1], reverse=True)[:10]

    print("\nTop editors by degree centrality:")
    for user, score in top_degree:
        print(f"  {user}: {score:.4f}")

    print("\nTop editors by in-degree:")
    for user, deg in in_degrees:
        print(f"  {user}: {deg}")

    print("\nTop editors by out-degree:")
    for user, deg in out_degrees:
        print(f"  {user}: {deg}")

    # Optional: weighted edge preview
    edges_sorted = sorted(G.edges(data=True), key=lambda x: x[2].get("weight", 1), reverse=True)[:10]
    print("\nTop sequential transitions (weighted edges):")
    for src, dst, attrs in edges_sorted:
        print(f"  {src} -> {dst} (weight={attrs.get('weight', 1)})")


if __name__ == "__main__":
    main()