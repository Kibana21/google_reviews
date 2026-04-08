"""
Compute stats for a downloaded reviews JSON file.

Usage:
    python review_stats.py <reviews.json>
    python review_stats.py <reviews.json> --output stats.txt
"""

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone


def load(path: str) -> tuple[dict, list[dict]]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("place_info", {}), data.get("reviews", [])


def rating_distribution(reviews: list[dict]) -> dict[int, int]:
    counts = Counter()
    for r in reviews:
        rating = r.get("rating")
        if rating is not None:
            counts[int(rating)] += 1
    return dict(sorted(counts.items()))


def reviews_over_time(reviews: list[dict]) -> dict[str, int]:
    """Count reviews per month (YYYY-MM)."""
    counts = Counter()
    for r in reviews:
        iso = r.get("iso_date")
        if iso:
            try:
                month = iso[:7]  # "YYYY-MM"
                counts[month] += 1
            except Exception:
                pass
    return dict(sorted(counts.items()))


def top_reviewers(reviews: list[dict], n: int = 10) -> list[tuple[str, int]]:
    counts = Counter()
    for r in reviews:
        name = r.get("user", {}).get("name", "Unknown")
        counts[name] += 1
    return counts.most_common(n)


def local_guide_split(reviews: list[dict]) -> dict[str, int]:
    guide = sum(1 for r in reviews if r.get("user", {}).get("local_guide"))
    return {"local_guide": guide, "regular": len(reviews) - guide}


def with_text(reviews: list[dict]) -> int:
    return sum(1 for r in reviews if r.get("snippet", "").strip())


def avg_likes(reviews: list[dict]) -> float:
    likes = [r.get("likes", 0) for r in reviews]
    return sum(likes) / len(likes) if likes else 0.0


def most_liked(reviews: list[dict], n: int = 5) -> list[dict]:
    return sorted(reviews, key=lambda r: r.get("likes", 0), reverse=True)[:n]


def print_bar(label: str, value: int, total: int, width: int = 30):
    filled = int(width * value / total) if total else 0
    bar = "█" * filled + "░" * (width - filled)
    pct = 100 * value / total if total else 0
    print(f"  {label}  {bar}  {value:>5} ({pct:.1f}%)")


def main():
    parser = argparse.ArgumentParser(description="Compute stats for a downloaded reviews JSON file.")
    parser.add_argument("input", help="Path to reviews JSON file")
    parser.add_argument("--output", default=None, help="Save stats to this file (default: print to terminal)")
    args = parser.parse_args()

    path = args.input
    place_info, reviews = load(path)

    if args.output:
        out = open(args.output, "w", encoding="utf-8")
        sys.stdout = out
    total = len(reviews)

    print("=" * 60)
    print(f"  {place_info.get('title', 'Unknown Business')}")
    print(f"  {place_info.get('address', '')}")
    print("=" * 60)

    # ── Overview ──────────────────────────────────────────────
    print("\n── Overview ──────────────────────────────────────")
    print(f"  Google rating     : {place_info.get('rating', '?')} ★")
    print(f"  Reviews on Google : {place_info.get('reviews', '?')}")
    print(f"  Reviews downloaded: {total}")
    print(f"  Reviews with text : {with_text(reviews)} ({100*with_text(reviews)/total:.1f}%)" if total else "")
    print(f"  Avg likes/review  : {avg_likes(reviews):.2f}")

    if total == 0:
        print("\nNo reviews to analyse.")
        return

    # ── Rating Distribution ───────────────────────────────────
    print("\n── Rating Distribution ────────────────────────────")
    dist = rating_distribution(reviews)
    for star in range(5, 0, -1):
        count = dist.get(star, 0)
        print_bar(f"{star}★", count, total)

    rated = [r.get("rating") for r in reviews if r.get("rating") is not None]
    avg = sum(rated) / len(rated)
    print(f"\n  Average (downloaded): {avg:.2f} ★")

    # ── Reviewer Type ─────────────────────────────────────────
    print("\n── Reviewer Type ──────────────────────────────────")
    lg = local_guide_split(reviews)
    print_bar("Local Guide", lg["local_guide"], total)
    print_bar("Regular    ", lg["regular"], total)

    # ── Reviews Per Month ─────────────────────────────────────
    print("\n── Reviews Per Month (last 12) ────────────────────")
    monthly = reviews_over_time(reviews)
    recent = list(monthly.items())[-12:]
    max_monthly = max(v for _, v in recent) if recent else 1
    for month, count in recent:
        filled = int(30 * count / max_monthly)
        bar = "█" * filled + "░" * (30 - filled)
        print(f"  {month}  {bar}  {count}")

    # ── Most Liked Reviews ────────────────────────────────────
    print("\n── Most Liked Reviews ─────────────────────────────")
    for i, r in enumerate(most_liked(reviews, 5), 1):
        likes = r.get("likes", 0)
        if likes == 0:
            break
        snippet = (r.get("snippet") or "")[:80].replace("\n", " ")
        user = r.get("user", {}).get("name", "?")
        print(f"  {i}. [{likes} likes] {user}: {snippet}...")

    # ── Top Reviewers (multiple reviews) ─────────────────────
    multi = [(name, n) for name, n in top_reviewers(reviews, 20) if n > 1]
    if multi:
        print("\n── Reviewers with Multiple Reviews ────────────────")
        for name, n in multi[:10]:
            print(f"  {n}x  {name}")

    print("\n" + "=" * 60)

    if args.output:
        sys.stdout.close()
        sys.stdout = sys.__stdout__
        print(f"Stats saved → {args.output}")


if __name__ == "__main__":
    main()
