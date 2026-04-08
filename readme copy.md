# Google Maps Reviews Downloader

A pair of Python scripts to download all Google Maps reviews for any business via [SerpApi](https://serpapi.com), and compute statistics on the downloaded data.

---

## Scripts

| Script | Purpose |
|--------|---------|
| `download_reviews.py` | Fetch and save all reviews for a business |
| `review_stats.py` | Analyse a downloaded reviews JSON file |

---

## Requirements

- Python 3.12+
- A [SerpApi](https://serpapi.com) account and API key

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Setup

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # macOS/Linux
.venv\Scripts\activate      # Windows

pip install -r requirements.txt
```

---

## Finding your Place ID

1. Open [Google Maps](https://maps.google.com) and search for the business
2. Copy the URL — the place ID appears in the query string
   - Place ID: starts with `ChIJ...`
   - Data ID: starts with `0x...` (found after `!1s` in the URL)

---

## download_reviews.py

Downloads all reviews for a business, paginating through all available pages.

### Usage

```bash
# Using place_id
python download_reviews.py --place_id <place_id> --api_key <your_serpapi_key>

# Using data_id
python download_reviews.py --data_id <data_id> --api_key <your_serpapi_key>

# Set API key as env variable to avoid passing it each time
export SERPAPI_KEY=<your_serpapi_key>
python download_reviews.py --place_id <place_id>
```

### All Options

| Flag | Default | Description |
|------|---------|-------------|
| `--place_id` | — | Google Maps place ID (e.g. `ChIJ...`) — mutually exclusive with `--data_id` |
| `--data_id` | — | Google Maps data ID (e.g. `0x...`) — mutually exclusive with `--place_id` |
| `--api_key` | `$SERPAPI_KEY` | SerpApi API key |
| `--sort_by` | `newestFirst` | Sort order: `newestFirst`, `qualityScore`, `ratingHigh`, `ratingLow` |
| `--hl` | `en` | Language code for reviews |
| `--num` | `20` | Reviews per page (max 20, applies from page 2 onwards) |
| `--max_reviews` | unlimited | Stop after downloading this many reviews |
| `--delay` | `0.5` | Seconds to wait between page requests |
| `--output` | auto | Output file base name (without extension). Defaults to `reviews_<id>_<timestamp>` |
| `--format` | `both` | Output format: `json`, `csv`, or `both` |

### Output Files

Two files are created by default:

**`reviews_<identifier>_<timestamp>.json`** — full raw data:
```json
{
  "place_info": { "title": "...", "address": "...", "rating": 4.4, "reviews": 1348 },
  "total_downloaded": 1347,
  "reviews": [ ... ]
}
```

**`reviews_<identifier>_<timestamp>.csv`** — flattened table with columns:

| Column | Description |
|--------|-------------|
| `review_id` | Unique review identifier |
| `rating` | Star rating (1–5) |
| `date` | Human-readable date (e.g. "2 hours ago") |
| `iso_date` | ISO 8601 timestamp |
| `snippet` | Review text |
| `snippet_original` | Original language text (if translated) |
| `likes` | Number of likes on the review |
| `user_name` | Reviewer's name |
| `user_link` | Link to reviewer's Google profile |
| `user_local_guide` | Whether reviewer is a Local Guide |
| `user_reviews` | Total reviews by this user |
| `source` | Review source (e.g. Google) |
| `link` | Direct link to the review |

### Example

```bash
python download_reviews.py \
    --place_id ChIJ1xqEhw4Z2jER5IINOv6Vs_A \
    --sort_by newestFirst \
    --max_reviews 500 \
    --format csv \
    --output aia_reviews
```

python download_reviews.py --place_id ChIJ-0Mj2csb2jER2 --api_key ABCD
python review_stats.py aia.json --output aia_summary.txt

---

## review_stats.py

Analyses a downloaded reviews JSON file and prints summary statistics.

### Usage

```bash
# Print stats to terminal
python review_stats.py <reviews.json>

# Save stats to a text file
python review_stats.py <reviews.json> --output stats.txt
```

### What it reports

- **Overview** — Google rating, total reviews on Google vs downloaded, % with text, avg likes
- **Rating distribution** — bar chart for each star rating (1–5)
- **Reviewer type** — Local Guide vs regular reviewer split
- **Reviews per month** — bar chart of the last 12 months
- **Most liked reviews** — top 5 reviews by like count
- **Repeat reviewers** — users who have left more than one review

### Example

```bash
python review_stats.py reviews_ChIJ1xqEhw4Z2jER5IIN_20260408_221802.json --output stats.txt
```

Sample output:

```
============================================================
  AIA Singapore
  1 Robinson Rd, AIA Tower, Singapore 048542
============================================================

── Overview ──────────────────────────────────────────────
  Google rating     : 4.4 ★
  Reviews on Google : 1348
  Reviews downloaded: 1347
  Reviews with text : 1201 (89.2%)
  Avg likes/review  : 0.43

── Rating Distribution ───────────────────────────────────
  5★  ████████████████████░░░░░░░░░░    892 (66.2%)
  4★  ████░░░░░░░░░░░░░░░░░░░░░░░░░░    198 (14.7%)
  3★  ██░░░░░░░░░░░░░░░░░░░░░░░░░░░░     89 ( 6.6%)
  2★  █░░░░░░░░░░░░░░░░░░░░░░░░░░░░░     51 ( 3.8%)
  1★  ███░░░░░░░░░░░░░░░░░░░░░░░░░░░    117 ( 8.7%)
```

---

## Notes

- SerpApi's Google Maps Reviews engine **always returns 8 reviews on the first page**; the `--num` parameter only applies from page 2 onwards.
- Free SerpApi accounts have a monthly search credit limit. Each page of reviews costs 1 credit.
- Set `--delay` higher (e.g. `1.0`) if you encounter rate limiting.
- Reviews are sorted `newestFirst` by default. Change with `--sort_by` if you need highest-rated first.
