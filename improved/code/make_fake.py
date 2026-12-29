"""Made-up input files that look like the study's records as the paper describes them. NOT the authors' data.

python3 code/make_fake.py <out folder> [--seed N]
Group sizes follow section 3.4 and section 4 (India 60: 36 AI, 24 No AI; US 58: 29 AI, 29 No AI). Four writing tasks and an
attention check (blank) per participant, the check after the second task (section 3.2). Every other value is invented.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--seed", type=int, default=1)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)

GROUPS = [("India", "AI", 36), ("India", "NoAI", 24), ("United States", "AI", 29), ("United States", "NoAI", 29)]
TASKS = ["food", "celebrity", "festival", "email"]
VOCAB = ("the my is and because it a of to with family friends day time love we all every year one most "
         "favorite enjoy special best way also many like very good really make feel people home").split()

parts, events, essays = [], [], []
pid_seen = set()
for country, cond, n in GROUPS:
    for _ in range(n):
        pid = "".join(rng.choice(list("0123456789abcdef"), 24))
        assert pid not in pid_seen
        pid_seen.add(pid)
        age = "" if rng.random() < 0.05 else int(rng.integers(19, 66))
        gender = rng.choice(["Man", "Woman", "Non-binary", ""], p=[0.5, 0.46, 0.02, 0.02])
        parts.append({"participant_id": pid, "country": country, "condition": cond, "age": age, "gender": gender})
        order = list(rng.permutation(TASKS))
        order = order[:2] + ["attention_check"] + order[2:]
        t = int(1.7e12 + rng.integers(0, 5 * 86400 * 1000))   # sessions spread over five days, so logs interleave
        for task in order:
            secs = 8.0 + rng.uniform(5, 15) if task == "attention_check" else float(rng.lognormal(5.2 if cond == "AI" else 5.5, 0.5))
            start, submit = t, t + int(secs * 1000)
            first_in = start + int(rng.uniform(1500, min(12000, secs * 500)))
            evs = [("task_start", start, ""), ("first_input", first_in, "")]
            if cond == "AI":
                if task == "attention_check":
                    k = int(rng.choice([0, 0, 0, 1, 2]))
                else:
                    k = int(rng.negative_binomial(3, 3 / (3 + (6.5 if country == "India" else 4.5))))
                    k = int(rng.choice([7, 8])) if rng.random() < 0.08 else k   # make the cap bite on both sides
                shown = k + int(rng.poisson(20 if task == "attention_check" else 38))
                times = np.sort(rng.uniform(first_in + 200, submit - 2500, shown)).astype(int)
                acc = set(rng.choice(shown, k, replace=False).tolist()) if k else set()
                for j, ts in enumerate(times):
                    sid = f"s{rng.integers(1e9)}"
                    evs.append(("suggestion_shown", int(ts), sid))
                    if j in acc:
                        evs.append(("suggestion_accepted", int(ts + rng.integers(300, 2000)), sid))
                    elif rng.random() < 0.006:
                        evs.append(("suggestion_rejected", int(ts + rng.integers(150, 900)), sid))
            evs.append(("task_submit", submit, ""))
            for e, ts, sid in evs:
                events.append({"participant_id": pid, "task_id": task, "event_type": e, "ts_ms": ts, "suggestion_id": sid})
            if task == "attention_check":
                text = ""
            else:
                nw = 50 + int(rng.poisson(28 if cond == "AI" else 22))
                words = list(rng.choice(VOCAB, nw))
                for _ in range(int(rng.integers(0, 4))):          # stray dashes: whitespace and \w+ counts differ
                    words.insert(int(rng.integers(1, len(words))), "-")
                text = " ".join(words).capitalize() + "."
                if rng.random() < 0.3:
                    text = text.replace(" because ", "  because\n", 1)
            essays.append({"participant_id": pid, "task_id": task, "essay": text})
            t = submit + int(rng.uniform(3000, 20000))

events.sort(key=lambda r: r["ts_ms"])                     # a database export ordered by time
for i, r in enumerate(events):
    r["event_id"] = i + 1


def write(name, rows, cols):
    with open(out / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


write("participants.csv", parts, ["participant_id", "country", "condition", "age", "gender"])
write("events.csv", events, ["event_id", "participant_id", "task_id", "event_type", "ts_ms", "suggestion_id"])
write("essays.csv", essays, ["participant_id", "task_id", "essay"])
print(f"{len(parts)} participants, {len(essays)} essays, {len(events)} events -> {out}")
