import csv
import sys


def main(path):
    with open(path, newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        raise ValueError("No payment rows")
    latest = {}
    for row in rows:
        tx_id = (row.get("tx_id") or "").strip()
        try:
            amount = float(row.get("amount", ""))
        except (TypeError, ValueError):
            continue
        if not tx_id:
            continue
        stamp = (row.get("timestamp") or "").strip()
        if tx_id not in latest or stamp > latest[tx_id][0]:
            latest[tx_id] = (stamp, amount, (row.get("status") or "").strip().upper())
    valid_amount = 0.0
    valid_count = 0
    failed_count = 0
    for stamp, amount, status in latest.values():
        if status in ("VALID", "PENDING"):
            valid_amount += amount
            valid_count += 1
        elif status == "FAILED":
            failed_count += 1
    print('{"total_valid_amount": %.2f, "valid_count": %d, "failed_count": %d}' % (valid_amount, valid_count, failed_count))


if __name__ == "__main__":
    main(sys.argv[1])