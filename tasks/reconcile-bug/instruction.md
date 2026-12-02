# Fix the payment reconciler

`/app/reconcile.py` is supposed to summarise a payment log, but it gives wrong
numbers. Find out why and fix it.

Run it like this:

    python3 /app/reconcile.py <path_to_csv>

## The input

A UTF-8 CSV with the header `tx_id,timestamp,amount,status`.

- `tx_id`: the payment's ID (a string)
- `timestamp`: ISO 8601, with either `Z` or an offset, e.g.
  `2024-03-01T10:00:00Z` or `2024-03-01T15:30:00+05:30`
- `amount`: the transaction value
- `status`: `VALID`, `FAILED`, or `PENDING`

## What the script should do

1. **Skip junk rows.** If `tx_id` is empty or only spaces, or `amount` isn't a
   real number, ignore the row.
2. **One row per payment.** The same `tx_id` can show up several times as its
   status changes. Keep only the row that happened last in real time. Compare
   actual moments, not the timestamp text, because the same instant can be
    written with different offsets. If two records for the same `tx_id` represent
    the exact same instant, keep the one that appears later in the CSV file.
3. **Count by status** (after step 2):
   - `VALID`: add the amount to the total and count it
   - `FAILED`: count it
   - `PENDING`: ignore it completely
4. **Nothing usable?** A file with only a header, or only skipped rows, gives
   zeros.

## What it should print

One JSON object on stdout, nothing else:

    {"total_valid_amount": 300.00, "valid_count": 2, "failed_count": 1}

`total_valid_amount` is a float with 2 decimals. The two counts are integers.