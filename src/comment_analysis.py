from pathlib import Path
import pandas as pd
import re


KEYWORDS = [
    "revert",
    "rv",
    "undo",
    "citation",
    "cleanup",
    "typo",
    "bot",
    "vandal",
    "copyedit",
    "wikify",
    "link",
    "format",
    "grammar",
    "source",
]


def contains_keyword(text: str, keyword: str) -> bool:
    if not isinstance(text, str):
        return False

    text_lower = text.lower()

    # safer matching for short keyword like "rv"
    if keyword == "rv":
        return bool(re.search(r"\brv\b", text_lower))

    return keyword.lower() in text_lower


def main():
    input_file = Path("data/raw/wiki_revisions_combined.csv")
    output_dir = Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)
    df["comment"] = df["comment"].fillna("")
    df["page_title"] = df["page_title"].fillna("Unknown Page")

    # -------------------------------------------------
    # 1) Long-format keyword hit table (row per match)
    # -------------------------------------------------
    rows = []
    for _, row in df.iterrows():
        comment = row["comment"]
        for kw in KEYWORDS:
            if contains_keyword(comment, kw):
                rows.append(
                    {
                        "page_title": row["page_title"],
                        "revid": row.get("revid"),
                        "timestamp": row.get("timestamp"),
                        "user": row.get("user"),
                        "keyword": kw,
                        "comment": comment,
                    }
                )

    hits_df = pd.DataFrame(rows)

    if hits_df.empty:
        print("No keyword hits found in comments.")
        # Still write empty outputs for consistency
        pd.DataFrame(columns=["page_title", "keyword", "hits"]).to_csv(
            output_dir / "comment_keyword_counts_by_page.csv", index=False
        )
        pd.DataFrame(columns=["keyword", "hits"]).to_csv(
            output_dir / "comment_keyword_counts_overall.csv", index=False
        )
        return

    # -------------------------------------------------
    # 2) Counts by page and keyword
    # -------------------------------------------------
    by_page = (
        hits_df.groupby(["page_title", "keyword"])
        .size()
        .reset_index(name="hits")
        .sort_values(["page_title", "hits"], ascending=[True, False])
    )

    # -------------------------------------------------
    # 3) Overall keyword counts
    # -------------------------------------------------
    overall = (
        hits_df.groupby("keyword")
        .size()
        .reset_index(name="hits")
        .sort_values("hits", ascending=False)
    )

    # -------------------------------------------------
    # 4) Save outputs
    # -------------------------------------------------
    hits_file = output_dir / "comment_keyword_hits_long.csv"
    by_page_file = output_dir / "comment_keyword_counts_by_page.csv"
    overall_file = output_dir / "comment_keyword_counts_overall.csv"

    hits_df.to_csv(hits_file, index=False)
    by_page.to_csv(by_page_file, index=False)
    overall.to_csv(overall_file, index=False)

    print("=== Comment Keyword Analysis ===")
    print("Total comments analyzed:", len(df))
    print("Total keyword hits:", len(hits_df))
    print("\nOverall keyword counts:")
    print(overall.head(20))

    print("\nSaved files:")
    print("-", hits_file)
    print("-", by_page_file)
    print("-", overall_file)


if __name__ == "__main__":
    main()