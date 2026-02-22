import requests
import pandas as pd
from pathlib import Path
from typing import List, Optional

BASE_URL = "https://api.wikimedia.org/core/v1/wikipedia/en/page"

HEADERS = {
    "User-Agent": "WikiScopeResearchTool/0.1 (student project; https://github.com/DamiaYuhanes)",
    "Accept": "application/json",
}


def fetch_page_history_segment(page_title: str, older_than: Optional[int] = None):
    safe_title = page_title.replace(" ", "_")
    url = f"{BASE_URL}/{safe_title}/history"

    params = {}
    if older_than is not None:
        params["older_than"] = older_than

    response = requests.get(url, headers=HEADERS, params=params, timeout=30)
    response.raise_for_status()
    return response.json(), response.url


def parse_revisions(page_title: str, revisions: list) -> pd.DataFrame:
    rows = []
    for rev in revisions:
        user_info = rev.get("user", {})
        user_text = user_info.get("name") if isinstance(user_info, dict) else str(user_info)

        rows.append(
            {
                "page_title": page_title,
                "revid": rev.get("id"),
                "parentid": rev.get("parent_id"),
                "timestamp": rev.get("timestamp"),
                "user": user_text,
                "comment": rev.get("comment", ""),
                "size": rev.get("size"),
                "minor": bool(rev.get("minor", False)),
            }
        )
    return pd.DataFrame(rows)


def fetch_page_history_paginated(page_title: str, max_segments: int = 5) -> pd.DataFrame:
    """
    Fetch multiple history segments using older_than.
    Each segment typically returns up to 20 revisions.
    max_segments=5 -> target ~100 revisions/page (if available).
    """
    all_frames = []
    older_than = None
    seen_ids = set()

    print(f"\n=== Fetching page: {page_title} ===")

    for segment_idx in range(1, max_segments + 1):
        try:
            data, final_url = fetch_page_history_segment(page_title, older_than=older_than)
            revisions = data.get("revisions", [])
            print(f"Segment {segment_idx}: {len(revisions)} revisions | URL: {final_url}")

            if not revisions:
                break

            df_seg = parse_revisions(page_title, revisions)

            # Remove duplicates across segments
            if not df_seg.empty:
                before = len(df_seg)
                df_seg = df_seg[~df_seg["revid"].isin(seen_ids)].copy()
                after = len(df_seg)

                for rid in df_seg["revid"].dropna().tolist():
                    seen_ids.add(rid)

                print(f"  Added {after} unique revisions (filtered {before - after} duplicates)")
                all_frames.append(df_seg)

            # Prepare next segment: request older revisions than the oldest ID in current segment
            # Use the minimum revision id seen in this segment as a practical cursor.
            valid_ids = [r.get("id") for r in revisions if r.get("id") is not None]
            if not valid_ids:
                break

            older_than = min(valid_ids)

            # If segment is shorter than 20, likely end of available segment chain for current page
            if len(revisions) < 20:
                print("  Fewer than 20 revisions returned, stopping pagination for this page.")
                break

        except requests.HTTPError as e:
            print(f"HTTP error for page '{page_title}': {e}")
            break
        except Exception as e:
            print(f"Unexpected error for page '{page_title}': {e}")
            break

    if not all_frames:
        return pd.DataFrame()

    combined = pd.concat(all_frames, ignore_index=True)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"], errors="coerce", utc=True)
    combined = combined.sort_values("timestamp")
    return combined


def fetch_multiple_pages_paginated(page_titles: List[str], max_segments_per_page: int = 5) -> pd.DataFrame:
    all_pages = []
    for title in page_titles:
        df_page = fetch_page_history_paginated(title, max_segments=max_segments_per_page)
        if not df_page.empty:
            all_pages.append(df_page)
        else:
            print(f"No data collected for page: {title}")

    if not all_pages:
        return pd.DataFrame()

    combined = pd.concat(all_pages, ignore_index=True)
    combined = combined.sort_values(["page_title", "timestamp"])
    return combined


def main():
    print("Starting fetch_wiki.py (paginated multi-page REST API version)...")

    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)

    pages = [
        "Wikipedia",
        "Digital sociology",
        "Social network analysis",
    ]

    # 5 segments x ~20 revisions ~= ~100 revisions per page
    df = fetch_multiple_pages_paginated(pages, max_segments_per_page=5)

    if df.empty:
        print("No revisions found for any page.")
        return

    output_file = output_dir / "wiki_revisions_combined.csv"
    df.to_csv(output_file, index=False, encoding="utf-8")

    print("\n=== Combined Summary ===")
    print("Total rows:", len(df))
    print("Pages:", df["page_title"].nunique())
    print("Unique editors:", df["user"].fillna("Unknown").nunique())
    print("\nRows per page:")
    print(df["page_title"].value_counts())
    print("\nSaved to:", output_file)


if __name__ == "__main__":
    main()