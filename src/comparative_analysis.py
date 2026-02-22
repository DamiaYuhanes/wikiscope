import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


def main():
    input_file = Path("data/raw/wiki_revisions_combined.csv")
    output_dir = Path("outputs/figures")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)

    # Clean fields
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["user"] = df["user"].fillna("Unknown")
    df["comment"] = df["comment"].fillna("")
    df = df.dropna(subset=["timestamp"])

    print("=== Comparative Dataset Summary ===")
    print("Rows:", len(df))
    print("Pages:", df["page_title"].nunique())
    print("Unique editors (global):", df["user"].nunique())
    print("Time range:", df["timestamp"].min(), "to", df["timestamp"].max())

    # -------------------------------------------------
    # 1) Summary table by page
    # -------------------------------------------------
    summary = (
        df.groupby("page_title")
        .agg(
            revisions=("revid", "count"),
            unique_editors=("user", pd.Series.nunique),
            first_revision=("timestamp", "min"),
            last_revision=("timestamp", "max"),
            avg_page_size=("size", "mean"),
        )
        .reset_index()
        .sort_values("revisions", ascending=False)
    )

    print("\n=== Summary by Page ===")
    print(summary)

    summary_output = Path("data/processed")
    summary_output.mkdir(parents=True, exist_ok=True)
    summary_file = summary_output / "page_summary_metrics.csv"
    summary.to_csv(summary_file, index=False)
    print("\nSaved summary metrics to:", summary_file)

    # -------------------------------------------------
    # 2) Revisions per page (bar chart)
    # -------------------------------------------------
    revisions_by_page = df["page_title"].value_counts()

    plt.figure(figsize=(9, 5))
    revisions_by_page.sort_values().plot(kind="barh")
    plt.title("Revisions by Wikipedia Page")
    plt.xlabel("Number of Revisions")
    plt.ylabel("Page")
    plt.tight_layout()
    plt.savefig(output_dir / "revisions_by_page.png")
    plt.close()

    # -------------------------------------------------
    # 3) Unique editors per page (bar chart)
    # -------------------------------------------------
    editors_by_page = df.groupby("page_title")["user"].nunique().sort_values()

    plt.figure(figsize=(9, 5))
    editors_by_page.plot(kind="barh")
    plt.title("Unique Editors by Wikipedia Page")
    plt.xlabel("Number of Unique Editors")
    plt.ylabel("Page")
    plt.tight_layout()
    plt.savefig(output_dir / "unique_editors_by_page.png")
    plt.close()

    # -------------------------------------------------
    # 4) Timeline by page (line chart)
    # -------------------------------------------------
    df["date"] = df["timestamp"].dt.date
    timeline = (
        df.groupby(["date", "page_title"])
        .size()
        .reset_index(name="revisions")
        .sort_values(["date", "page_title"])
    )

    print("\n=== Timeline sample ===")
    print(timeline.head(15))

    plt.figure(figsize=(11, 6))
    for page in sorted(df["page_title"].unique()):
        page_data = timeline[timeline["page_title"] == page]
        plt.plot(page_data["date"], page_data["revisions"], marker="o", label=page)

    plt.title("Revision Activity Over Time by Page")
    plt.xlabel("Date")
    plt.ylabel("Number of Revisions")
    plt.xticks(rotation=45)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "timeline_by_page.png")
    plt.close()

    # -------------------------------------------------
    # 5) Top editors overall (for quick dashboard metric)
    # -------------------------------------------------
    top_editors = df["user"].value_counts().head(15).reset_index()
    top_editors.columns = ["user", "revisions"]

    top_editors_file = summary_output / "top_editors_overall.csv"
    top_editors.to_csv(top_editors_file, index=False)
    print("Saved top editors table to:", top_editors_file)

    print("\nSaved charts to:", output_dir.resolve())
    print("- revisions_by_page.png")
    print("- unique_editors_by_page.png")
    print("- timeline_by_page.png")


if __name__ == "__main__":
    main()