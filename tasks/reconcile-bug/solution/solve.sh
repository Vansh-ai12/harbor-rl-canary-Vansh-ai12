#!/bin/bash
cat > /app/reconcile.py <<'PY'
import csv
import sys
from datetime import datetime


def main(path):
    with open(path, newline="", encoding="utf-8") as source:
        latest = {}
        for row in csv.DictReader(source):
            tx_id = (row.get("tx_id") or "").strip()
            try:
                amount = float(row.get("amount", ""))
            except (TypeError, ValueError):
                continue
            if not tx_id:
                continue
            stamp = (row.get("timestamp") or "").strip()
            moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if tx_id not in latest or moment > latest[tx_id][0]:
                latest[tx_id] = (moment, amount, (row.get("status") or "").strip().upper())
    valid_amount = 0.0
    valid_count = 0
    failed_count = 0
    for moment, amount, status in latest.values():
        if status == "VALID":
            valid_amount += amount
            valid_count += 1
        elif status == "FAILED":
            failed_count += 1
    print("{\"total_valid_amount\": %.2f, \"valid_count\": %d, \"failed_count\": %d}" % (valid_amount, valid_count, failed_count))


if __name__ == "__main__":
    main(sys.argv[1])
PY
