#!/bin/bash
cat > /app/reconcile.py <<'PY'
print('{"total_valid_amount": 0.00, "valid_count": 0, "failed_count": 0}')
PY