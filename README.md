# WikiScope

WikiScope is an exploratory computational social analysis dashboard for comparing Wikipedia revision activity across pages.

It collects revision history data from the Wikimedia Core REST API, processes the data with Python, and presents comparative metrics and visualizations in a Streamlit dashboard.

## Features

- Multi page Wikipedia revision history collection via Wikimedia REST API
- Paginated fetching of revision history segments
- Data preprocessing with pandas
- Comparative page analysis
  - revisions by page
  - unique editors by page
  - timeline of revision activity
- Sequential editor transition network analysis (proxy interaction network)
- Keyword based edit comment signal analysis
- Interactive Streamlit dashboard with filters

## Tech Stack

- Python
- pandas
- requests
- NetworkX
- matplotlib
- Streamlit

## Project Structure

```text
wikiscope/
├─ app.py
├─ requirements.txt
├─ README.md
├─ data/
│  ├─ raw/
│  │  └─ wiki_revisions_combined.csv
│  └─ processed/
│     ├─ page_summary_metrics.csv
│     ├─ top_editors_overall.csv
│     ├─ network_metrics_by_page.csv
│     ├─ comment_keyword_hits_long.csv
│     ├─ comment_keyword_counts_by_page.csv
│     └─ comment_keyword_counts_overall.csv
├─ outputs/
│  └─ figures/
│     ├─ revisions_by_page.png
│     ├─ unique_editors_by_page.png
│     ├─ timeline_by_page.png
│     └─ top_editors.png
└─ src/
   ├─ fetch_wiki.py
   ├─ preprocess.py
   ├─ basic_analysis.py
   ├─ comparative_analysis.py
   ├─ network_analysis.py
   ├─ network_by_page.py
   └─ comment_analysis.py