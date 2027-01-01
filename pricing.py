"""Reviewed pricing metadata: no network or automatic classification."""
import csv
from urllib.parse import urlsplit

PRICES = {"free_access", "free_tier", "noncommercial", "development_only"}

def pricing_reviews(directory):
    result = {}
    path = directory / "pricing_reviews.tsv"
    if not path.exists():
        return result
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            source = urlsplit(row["source"])
            if source.scheme != "https" or not source.hostname or source.username or source.password:
                raise ValueError("Invalid pricing evidence source")
            if row["pricing"] not in PRICES:
                raise ValueError("Invalid pricing classification")
            key = (int(row["category"]), row["name"], row["documentation"])
            if key in result:
                raise ValueError("Duplicate pricing review")
            result[key] = {k: row[k] for k in ("pricing", "source", "reviewed", "notes")}
    return result

def compact_reviews(directory):
    return {"|".join(map(str, k)): v for k, v in pricing_reviews(directory).items()}
