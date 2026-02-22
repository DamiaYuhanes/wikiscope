from pathlib import Path
import pandas as pd
import networkx as nx


def build_sequential_editor_network(df: pd.DataFrame) -> nx.DiGraph:
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["user"] = df["user"].fillna("Unknown")
    df = df.dropna(subset=["timestamp"]).sort_values("timestamp")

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


def summarize_network_for_page(df_page: pd.DataFrame, page_title: str) -> dict:
    G = build_sequential_editor_network(df_page)

    nodes = G.number_of_nodes()
    edges = G.number_of_edges()
    density = nx.density(G) if nodes > 1 else 0.0

    avg_degree = 0.0
    if nodes > 0:
        total_degree = sum(dict(G.degree()).values())
        avg_degree = total_degree / nodes

    if nodes > 0:
        weak_components = list(nx.weakly_connected_components(G))
        largest_component_size = max((len(c) for c in weak_components), default=0)
        largest_component_ratio = largest_component_size / nodes if nodes else 0.0
    else:
        largest_component_size = 0
        largest_component_ratio = 0.0

    top_editor = None
    top_degree_centrality = 0.0
    if nodes > 0:
        dc = nx.degree_centrality(G)
        if dc:
            top_editor, top_degree_centrality = max(dc.items(), key=lambda x: x[1])

    return {
        "page_title": page_title,
        "nodes_editors": nodes,
        "edges_transitions": edges,
        "density": round(density, 6),
        "avg_degree": round(avg_degree, 4),
        "largest_component_size": largest_component_size,
        "largest_component_ratio": round(largest_component_ratio, 4),
        "top_editor_by_degree_centrality": top_editor if top_editor else "N/A",
        "top_degree_centrality": round(top_degree_centrality, 4),
    }


def main():
    input_file = Path("data/raw/wiki_revisions_combined.csv")
    output_dir = Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["user"] = df["user"].fillna("Unknown")
    df = df.dropna(subset=["timestamp"]).copy()

    summaries = []
    for page in sorted(df["page_title"].dropna().unique()):
        df_page = df[df["page_title"] == page].copy()
        summaries.append(summarize_network_for_page(df_page, page))

    network_summary_df = pd.DataFrame(summaries).sort_values("page_title")
    print("=== Network Metrics by Page ===")
    print(network_summary_df)

    output_file = output_dir / "network_metrics_by_page.csv"
    network_summary_df.to_csv(output_file, index=False)
    print(f"\nSaved to: {output_file}")


if __name__ == "__main__":
    main()