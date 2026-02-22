import pandas as pd


def main():
    df = pd.read_csv("data/raw/wiki_revisions_combined.csv")

    print(df.head(10))
    print("\nColumns:", df.columns.tolist())
    print("Rows:", len(df))
    print("Unique pages:", df["page_title"].nunique())
    print("Pages list:", sorted(df["page_title"].dropna().unique().tolist()))

    print("\nRows per page:")
    print(df["page_title"].value_counts())


if __name__ == "__main__":
    main()