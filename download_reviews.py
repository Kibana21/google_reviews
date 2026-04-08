"""
Download all Google Maps reviews for a business using SerpApi.

Usage:
    python download_reviews.py --data_id <data_id> --api_key <key> [options]
    python download_reviews.py --place_id <place_id> --api_key <key> [options]

You can also set SERPAPI_KEY env var instead of passing --api_key.
"""

import argparse
import json
import os
import sys
import time
import csv
from datetime import datetime
import requests


SERPAPI_URL = "https://serpapi.com/search"


def fetch_page(params: dict) -> dict:
    """Fetch a single page of reviews from SerpApi."""
    response = requests.get(SERPAPI_URL, params=params, timeout=30)
    if not response.ok:
        try:
            error_body = response.json()
        except Exception:
            error_body = response.text
        print(f"\nSerpApi error ({response.status_code}): {error_body}", file=sys.stderr)
        response.raise_for_status()
    return response.json()


def download_all_reviews(
    api_key: str,
    data_id: str = None,
    place_id: str = None,
    sort_by: str = "newestFirst",
    hl: str = "en",
    num: int = 20,
    max_reviews: int = None,
    delay: float = 1.0,
) -> tuple[list[dict], dict]:
    """
    Download all reviews for a business, paginating until exhausted.

    Returns (reviews, place_info).
    """
    if not data_id and not place_id:
        raise ValueError("Either data_id or place_id must be provided.")

    base_params = {
        "engine": "google_maps_reviews",
        "api_key": api_key,
        "hl": hl,
        "sort_by": sort_by,
    }
    if data_id:
        base_params["data_id"] = data_id
    else:
        base_params["place_id"] = place_id

    all_reviews = []
    place_info = {}
    page_num = 0
    next_page_token = None

    while True:
        page_num += 1
        params = {**base_params}
        if next_page_token:
            params["next_page_token"] = next_page_token
            params["num"] = num

        print(f"  Fetching page {page_num} ({len(all_reviews)} reviews so far)...", end=" ", flush=True)
        data = fetch_page(params)

        # Capture place info from the first page
        if page_num == 1 and "place_info" in data:
            place_info = data["place_info"]
            total = place_info.get("reviews", "?")
            print(f"\n  Business: {place_info.get('title', 'Unknown')}")
            print(f"  Total reviews on Google: {total}")

        reviews = data.get("reviews", [])
        print(f"got {len(reviews)} reviews.")

        if not reviews:
            break

        all_reviews.extend(reviews)

        if max_reviews and len(all_reviews) >= max_reviews:
            all_reviews = all_reviews[:max_reviews]
            print(f"  Reached max_reviews limit ({max_reviews}).")
            break

        pagination = data.get("serpapi_pagination", {})
        next_page_token = pagination.get("next_page_token")
        if not next_page_token:
            break

        time.sleep(delay)

    return all_reviews, place_info


def save_json(reviews: list[dict], place_info: dict, output_path: str):
    payload = {"place_info": place_info, "total_downloaded": len(reviews), "reviews": reviews}
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"  Saved JSON → {output_path}")


def save_csv(reviews: list[dict], output_path: str):
    if not reviews:
        print("  No reviews to write to CSV.")
        return

    # Flatten the most useful fields
    rows = []
    for r in reviews:
        user = r.get("user", {})
        snippet_obj = r.get("extracted_snippet", {}) or {}
        rows.append({
            "review_id": r.get("review_id", ""),
            "rating": r.get("rating", ""),
            "date": r.get("date", ""),
            "iso_date": r.get("iso_date", ""),
            "snippet": r.get("snippet", ""),
            "snippet_original": snippet_obj.get("original", ""),
            "likes": r.get("likes", 0),
            "user_name": user.get("name", ""),
            "user_link": user.get("link", ""),
            "user_local_guide": user.get("local_guide", False),
            "user_reviews": user.get("reviews", ""),
            "source": r.get("source", ""),
            "link": r.get("link", ""),
        })

    fieldnames = list(rows[0].keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Saved CSV  → {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Download all Google Maps reviews via SerpApi.")
    id_group = parser.add_mutually_exclusive_group(required=True)
    id_group.add_argument("--data_id", help="Google Maps data ID (e.g. 0x...)")
    id_group.add_argument("--place_id", help="Google Maps place ID (e.g. ChIJ...)")

    parser.add_argument("--api_key", default=os.getenv("SERPAPI_KEY"), help="SerpApi API key (or set SERPAPI_KEY env var)")
    parser.add_argument("--sort_by", default="newestFirst", choices=["qualityScore", "newestFirst", "ratingHigh", "ratingLow"])
    parser.add_argument("--hl", default="en", help="Language code (default: en)")
    parser.add_argument("--num", type=int, default=20, help="Reviews per page, max 20 (default: 20)")
    parser.add_argument("--max_reviews", type=int, default=None, help="Stop after downloading this many reviews")
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds to wait between pages (default: 0.5)")
    parser.add_argument("--output", default=None, help="Output file base name (without extension). Defaults to timestamped name.")
    parser.add_argument("--format", default="both", choices=["json", "csv", "both"], help="Output format (default: both)")

    args = parser.parse_args()

    if not args.api_key:
        print("Error: API key required. Pass --api_key or set SERPAPI_KEY env var.", file=sys.stderr)
        sys.exit(1)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    identifier = args.data_id or args.place_id
    base_name = args.output or f"reviews_{identifier[:20]}_{timestamp}"

    print(f"\nDownloading reviews...")
    print(f"  Identifier : {identifier}")
    print(f"  Sort by    : {args.sort_by}")
    print(f"  Language   : {args.hl}")

    reviews, place_info = download_all_reviews(
        api_key=args.api_key,
        data_id=args.data_id,
        place_id=args.place_id,
        sort_by=args.sort_by,
        hl=args.hl,
        num=args.num,
        max_reviews=args.max_reviews,
        delay=args.delay,
    )

    print(f"\nTotal reviews downloaded: {len(reviews)}")

    if args.format in ("json", "both"):
        save_json(reviews, place_info, f"{base_name}.json")
    if args.format in ("csv", "both"):
        save_csv(reviews, f"{base_name}.csv")


if __name__ == "__main__":
    main()
