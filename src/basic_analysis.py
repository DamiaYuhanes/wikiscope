import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


def main():
    input_file = Path("data/raw/wikipedia_revisions.csv")
    output_dir = Path("outputs/figures")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)

    # Clean / parse
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["comment"] = df["comment"].fillna("")
    df["user"] = df["user"].fillna("Unknown")

    # Sort by time
    df = df.sort_values("timestamp")

    print("Rows:", len(df))
    print("Unique editors:", df["user"].nunique())
    print("Time range:", df["timestamp"].min(), "to", df["timestamp"].max())

    # -------------------------------
    # 1) Timeline (edits by date)
    # -------------------------------
    df["date"] = df["timestamp"].dt.date
    timeline = df.groupby("date").size().reset_index(name="edits")

    print("\nTimeline (edits by date):")
    print(timeline)

    plt.figure(figsize=(10, 5))
    plt.plot(timeline["date"], timeline["edits"], marker="o")
    plt.title("Wikipedia Page Revision Activity Over Time")
    plt.xlabel("Date")
    plt.ylabel("Number of Revisions")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(output_dir / "timeline_revisions.png")
    plt.close()

    # -------------------------------
    # 2) Top editors
    # -------------------------------
    top_editors = df["user"].value_counts().head(10)

    print("\nTop editors:")
    print(top_editors)

    plt.figure(figsize=(10, 6))
    top_editors.sort_values().plot(kind="barh")
    plt.title("Top Editors by Number of Revisions")
    plt.xlabel("Revisions")
    plt.ylabel("Editor")
    plt.tight_layout()
    plt.savefig(output_dir / "top_editors.png")
    plt.close()

    print("\nSaved charts to:", output_dir.resolve())
    print("- timeline_revisions.png")
    print("- top_editors.png")


if __name__ == "__main__":
    main()