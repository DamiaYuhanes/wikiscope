from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="WikiScope Dashboard",
    page_icon="📊",
    layout="wide",
)

RAW_FILE = Path("data/raw/wiki_revisions_combined.csv")
SUMMARY_FILE = Path("data/processed/page_summary_metrics.csv")
TOP_EDITORS_FILE = Path("data/processed/top_editors_overall.csv")
NETWORK_METRICS_FILE = Path("data/processed/network_metrics_by_page.csv")
COMMENT_KEYWORDS_BY_PAGE_FILE = Path("data/processed/comment_keyword_counts_by_page.csv")
COMMENT_KEYWORDS_OVERALL_FILE = Path("data/processed/comment_keyword_counts_overall.csv")
FIG_DIR = Path("outputs/figures")


@st.cache_data
def load_data():
    if not RAW_FILE.exists():
        return None, None, None, None, None, None

    df = pd.read_csv(RAW_FILE)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["user"] = df["user"].fillna("Unknown")
    df["comment"] = df["comment"].fillna("")
    df = df.dropna(subset=["timestamp"]).copy()

    summary = pd.read_csv(SUMMARY_FILE) if SUMMARY_FILE.exists() else None
    top_editors = pd.read_csv(TOP_EDITORS_FILE) if TOP_EDITORS_FILE.exists() else None
    network_metrics = pd.read_csv(NETWORK_METRICS_FILE) if NETWORK_METRICS_FILE.exists() else None

    comment_keywords_by_page = (
        pd.read_csv(COMMENT_KEYWORDS_BY_PAGE_FILE)
        if COMMENT_KEYWORDS_BY_PAGE_FILE.exists()
        else None
    )

    comment_keywords_overall = (
        pd.read_csv(COMMENT_KEYWORDS_OVERALL_FILE)
        if COMMENT_KEYWORDS_OVERALL_FILE.exists()
        else None
    )

    return (
        df,
        summary,
        top_editors,
        network_metrics,
        comment_keywords_by_page,
        comment_keywords_overall,
    )


def kpi_block(df: pd.DataFrame):
    total_revisions = len(df)
    total_pages = df["page_title"].nunique()
    total_editors = df["user"].nunique()

    if len(df) > 0:
        min_ts = df["timestamp"].min()
        max_ts = df["timestamp"].max()
        time_span_text = f"{min_ts.date()} to {max_ts.date()}"
    else:
        time_span_text = "No data"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revisions", f"{total_revisions}")
    c2.metric("Pages", f"{total_pages}")
    c3.metric("Unique Editors", f"{total_editors}")
    c4.metric("Time Span", time_span_text)


def page_specific_metrics(df_filtered: pd.DataFrame):
    if df_filtered.empty:
        st.warning("No data for selected filter.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Filtered Revisions", len(df_filtered))
    c2.metric("Filtered Editors", df_filtered["user"].nunique())
    c3.metric("Minor Edits", int(df_filtered["minor"].fillna(False).astype(bool).sum()))

    st.write("### Top editors in selected scope")
    top_local = df_filtered["user"].value_counts().head(15).reset_index()
    top_local.columns = ["user", "revisions"]
    st.dataframe(top_local, width="stretch")


def show_chart_if_exists(path: Path, caption: str):
    if path.exists():
        st.image(str(path), caption=caption, width="stretch")
    else:
        st.info(f"Chart not found yet: {path}")


def main():
    st.title("WikiScope")
    st.caption("Comparative analysis of Wikipedia revision activity and editor participation")

    (
        df,
        summary,
        top_editors,
        network_metrics,
        comment_keywords_by_page,
        comment_keywords_overall,
    ) = load_data()

    if df is None:
        st.error("Data file not found. Run fetch and analysis scripts first.")
        st.code(
            "python src/fetch_wiki.py\npython src/preprocess.py\npython src/comparative_analysis.py",
            language="bash",
        )
        return

    st.sidebar.header("Filters")

    page_options = ["All pages"] + sorted(df["page_title"].dropna().unique().tolist())
    selected_page = st.sidebar.selectbox("Select page", page_options, index=0)

    min_date = df["timestamp"].min().date()
    max_date = df["timestamp"].max().date()

    date_range = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = min_date, max_date

    df_filtered = df.copy()

    if selected_page != "All pages":
        df_filtered = df_filtered[df_filtered["page_title"] == selected_page]

    df_filtered = df_filtered[
        (df_filtered["timestamp"].dt.date >= start_date)
        & (df_filtered["timestamp"].dt.date <= end_date)
    ]

    st.subheader("Overview")
    kpi_block(df_filtered)

    col_a, col_b = st.columns([1.2, 1])

    with col_a:
        st.write("### Revision records (filtered)")
        display_cols = ["page_title", "timestamp", "user", "comment", "size", "minor", "revid"]
        st.dataframe(
            df_filtered.sort_values("timestamp", ascending=False)[display_cols],
            width="stretch",
            height=350,
        )

    with col_b:
        st.write("### Page summary metrics")
        if summary is not None:
            st.dataframe(summary, width="stretch", height=350)
        else:
            st.info("Run comparative_analysis.py to generate summary metrics.")

    st.subheader("Selected Scope Statistics")
    page_specific_metrics(df_filtered)

    st.subheader("Top Editors (Overall)")
    if top_editors is not None:
        st.dataframe(top_editors, width="stretch")
    else:
        st.info("Run comparative_analysis.py to generate top editors table.")

    st.subheader("Network Metrics by Page")
    if network_metrics is not None:
        st.dataframe(network_metrics, width="stretch")

        if selected_page != "All pages":
            page_row = network_metrics[network_metrics["page_title"] == selected_page]
            if not page_row.empty:
                st.write(f"### Network snapshot for: {selected_page}")
                row = page_row.iloc[0]

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Editors (nodes)", int(row["nodes_editors"]))
                c2.metric("Transitions (edges)", int(row["edges_transitions"]))
                c3.metric("Density", f"{row['density']}")
                c4.metric("Avg Degree", f"{row['avg_degree']}")

                st.caption(
                    f"Top editor by degree centrality: {row['top_editor_by_degree_centrality']} "
                    f"(score={row['top_degree_centrality']})"
                )
    else:
        st.info("Run network_by_page.py to generate network metrics.")

    st.subheader("Edit Comment Keyword Signals")

    col_kw1, col_kw2 = st.columns(2)

    with col_kw1:
        st.write("### Overall keyword counts")
        if comment_keywords_overall is not None and not comment_keywords_overall.empty:
            st.dataframe(comment_keywords_overall, width="stretch")
        else:
            st.info("Run comment_analysis.py to generate keyword counts.")

    with col_kw2:
        st.write("### Keyword counts by page")
        if comment_keywords_by_page is not None and not comment_keywords_by_page.empty:
            if selected_page != "All pages":
                page_kw = comment_keywords_by_page[
                    comment_keywords_by_page["page_title"] == selected_page
                ].sort_values("hits", ascending=False)
                st.dataframe(page_kw, width="stretch")
            else:
                st.dataframe(comment_keywords_by_page, width="stretch")
        else:
            st.info("Run comment_analysis.py to generate keyword counts.")

    st.subheader("Generated Comparative Charts")
    ch1, ch2 = st.columns(2)

    with ch1:
        show_chart_if_exists(FIG_DIR / "revisions_by_page.png", "Revisions by page")
        show_chart_if_exists(FIG_DIR / "timeline_by_page.png", "Timeline by page")

    with ch2:
        show_chart_if_exists(FIG_DIR / "unique_editors_by_page.png", "Unique editors by page")
        show_chart_if_exists(FIG_DIR / "top_editors.png", "Top editors (single page analysis)")

    st.subheader("Research Notes")
    st.markdown(
        """
        • This dashboard is an exploratory prototype for computational social analysis of Wikipedia revision histories.
        • The current dataset includes a fixed number of recent and older revision segments per selected page.
        • Sequential editor transitions are used as a proxy interaction structure, not a direct social tie.
        • Findings should be interpreted as descriptive indicators and validated with larger samples and stronger network definitions.
        """
    )

    st.subheader("Methods Snapshot")
    st.markdown(
        """
        **Stack:** Python, pandas, requests, NetworkX, matplotlib, Streamlit  
        **Data source:** Wikimedia Core REST API page history endpoint  
        **Analyses:** Temporal activity, participation distribution, comparative page metrics, exploratory editor transition networks, keyword based edit comment signals
        """
    )


if __name__ == "__main__":
    main()