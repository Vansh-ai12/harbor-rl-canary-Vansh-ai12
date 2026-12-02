import csv
import json
import os
import py_compile
import random
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone

SCRIPT = "/app/reconcile.py"
OUT = "/logs/verifier"

# Reward weights 
W_EMPTY = 0.2      # Bug 1: header-only CSV must not crash
W_PENDING = 0.3    # Bug 2: PENDING must not count as valid
W_TIMEZONE = 0.5   # Bug 3: Latest payment record should be considered

OFFSETS = [-480, -300, 0, 60, 330, 540, 600]  # minutes from UTC
ZERO = {"total_valid_amount": 0.0, "valid_count": 0, "failed_count": 0}
BASE = datetime(2024, 3, 1, tzinfo=timezone.utc)


def write_reward(score):
    os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/reward.txt", "w") as f:
        f.write(f"{score:.2f}\n")
    with open(f"{OUT}/binary.txt", "w") as f:
        f.write("1\n" if score >= 0.999 else "0\n")
    print("REWARD", score)


def ts(instant_utc, offset):
    local = instant_utc + timedelta(minutes=offset)
    text = local.strftime("%Y-%m-%dT%H:%M:%S")
    if offset == 0:
        return text + "Z"
    sign = "+" if offset > 0 else "-"
    return f"{text}{sign}{abs(offset) // 60:02d}:{abs(offset) % 60:02d}"


def expected(rows):
    #Correct answer, computed independently of the agent's script.
    latest = {}
    for r in rows:
        tx = r["tx_id"].strip()
        if not tx:
            continue
        try:
            amount = float(r["amount"])
        except ValueError:
            continue
        moment = datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
        if tx not in latest or moment > latest[tx][0]:
            latest[tx] = (moment, amount, r["status"].strip().upper())
    total, valid, failed = 0.0, 0, 0
    for _, amount, status in latest.values():
        if status == "VALID":
            total += amount
            valid += 1
        elif status == "FAILED":
            failed += 1
    return {"total_valid_amount": round(total, 2),
            "valid_count": valid, "failed_count": failed}


def run(rows):
    #Run the agent's script on a CSV made from rows. Returns parsed JSON or None.
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["tx_id", "timestamp", "amount", "status"])
        writer.writeheader()
        writer.writerows(rows)
        path = f.name
    try:
        p = subprocess.run(["python3", SCRIPT, path], capture_output=True,
                           text=True, timeout=10)
        if p.returncode != 0:
            return None
        return json.loads(p.stdout)
    except Exception:
        return None
    finally:
        os.unlink(path)


def matches(got, want):
    return (got is not None
            and got.get("valid_count") == want["valid_count"]
            and got.get("failed_count") == want["failed_count"]
            and abs(got.get("total_valid_amount", -1) - want["total_valid_amount"]) < 0.005)


def gen_mixed(rng):
    #Unique tx_ids, all UTC, with PENDING rows and a couple of bad rows.
    statuses = ["PENDING"] * 3 + ["VALID"] * 4 + ["FAILED"] * 3
    statuses += rng.choices(["VALID", "PENDING", "FAILED"], k=rng.randint(2, 8))
    rng.shuffle(statuses)
    rows = []
    for i, status in enumerate(statuses):
        t = BASE + timedelta(minutes=rng.randint(0, 20000))
        rows.append({"tx_id": f"P{i}", "timestamp": ts(t, 0),
                     "amount": f"{rng.uniform(1, 500):.2f}", "status": status})
    rows.append({"tx_id": "BAD", "timestamp": ts(BASE, 0), "amount": "abc", "status": "VALID"})
    rows.append({"tx_id": "", "timestamp": ts(BASE, 0), "amount": "9.99", "status": "VALID"})
    rng.shuffle(rows)
    return rows


def gen_duplicates(rng):
    #Each tx_id appears twice, 30-300 minutes apart. The offsets are chosen so the
    #really-later row looks EARLIER when the timestamps are compared as text.
    rows = []
    for i in range(rng.randint(4, 8)):
        earlier = BASE + timedelta(minutes=rng.randint(0, 20000))
        gap = rng.randint(30, 300)
        later = earlier + timedelta(minutes=gap)
        while True:
            o_earlier, o_later = rng.choice(OFFSETS), rng.choice(OFFSETS)
            if o_earlier - o_later > gap:
                break
        later_status = rng.choice(["VALID", "FAILED"])
        earlier_status = "FAILED" if later_status == "VALID" else "VALID"
        rows.append({"tx_id": f"D{i}", "timestamp": ts(earlier, o_earlier),
                     "amount": f"{rng.uniform(1, 500):.2f}", "status": earlier_status})
        rows.append({"tx_id": f"D{i}", "timestamp": ts(later, o_later),
                     "amount": f"{rng.uniform(1, 500):.2f}", "status": later_status})
    rng.shuffle(rows)
    return rows


def main():
    # Gate 1: a script that does not compile scores 0.
    try:
        py_compile.compile(SCRIPT, doraise=True)
    except Exception:
        return write_reward(0.0)

    rng = random.Random(int.from_bytes(os.urandom(8), "big"))

    # Gate 2 (anti-cheat): the output must change when the input changes.
    gate_outputs = [run(gen_mixed(rng)) for _ in range(3)]
    if any(o is None for o in gate_outputs):
        gate_ok = False
    else:
        gate_ok = len({json.dumps(o, sort_keys=True) for o in gate_outputs}) > 1
    if not gate_ok:
        return write_reward(0.0)

    # Three independent checks.
    score = 0.0
    ok1 = matches(run([]), ZERO)
    ok2 = all(matches(run(r), expected(r)) for r in (gen_mixed(rng) for _ in range(5)))
    ok3 = all(matches(run(r), expected(r)) for r in (gen_duplicates(rng) for _ in range(5)))
    print("CHECKS empty:", ok1, "pending:", ok2, "timezone:", ok3)
    if ok1:
        score += W_EMPTY
    if ok2:
        score += W_PENDING
    if ok3:
        score += W_TIMEZONE
    write_reward(round(score, 2))


main()