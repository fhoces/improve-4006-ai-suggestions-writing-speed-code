"""Independent second version of the main step, plain Python (csv module, loops). Written from log/frozen.txt, not from code/."""
import csv
import math
import re
from collections import defaultdict


def reference(folder, s):
    parts = {r["participant_id"]: r for r in csv.DictReader(open(f"{folder}/participants.csv"))}
    info = defaultdict(lambda: {"start": None, "first": None, "submit": None, "acc": 0})
    for r in csv.DictReader(open(f"{folder}/events.csv")):
        k = (r["participant_id"], r["task_id"])
        ts = int(r["ts_ms"])
        e = r["event_type"]
        if e == "task_start":
            info[k]["start"] = ts if info[k]["start"] is None else min(ts, info[k]["start"])
        elif e == "first_input":
            info[k]["first"] = ts if info[k]["first"] is None else min(ts, info[k]["first"])
        elif e == "task_submit":
            info[k]["submit"] = ts if info[k]["submit"] is None else max(ts, info[k]["submit"])
        elif e == "suggestion_accepted":
            info[k]["acc"] += 1
    words = {}
    for r in csv.DictReader(open(f"{folder}/essays.csv")):
        txt = r["essay"] or ""
        words[(r["participant_id"], r["task_id"])] = len(txt.split()) if s["word_count"] == "whitespace" else len(re.findall(r"\w+", txt))
    vals = defaultdict(list)          # (country, participant) -> list of per-suggestion values
    for (pid, task), v in info.items():
        p = parts[pid]
        if p["condition"] != "AI" or task == "attention_check":
            continue
        if v["acc"] > s["max_accepted"]:
            continue
        if v["acc"] == 0 and s["zero_accepted"] == "drop":
            continue
        begin = v["start"] if s["duration"] == "start_to_submit" else v["first"]
        prod = words[(pid, task)] / ((v["submit"] - begin) / 1000.0)
        if v["acc"] == 0:
            val = math.inf if s["zero_accepted"] == "keep_inf" else 0.0
        else:
            val = prod / v["acc"]
        vals[(p["country"], pid)].append(val)
    groups = {"India": [], "United States": []}
    for (c, pid), L in vals.items():
        if s["unit_of_test"] == "task":
            groups[c] += L
        else:
            groups[c].append(sum(L) / len(L))
    first, second = ("India", "United States") if s["group_order"] == "India_first" else ("United States", "India")
    x, y = groups[first], groups[second]
    gt = sum(1 for a in x for b in y if a > b)
    lt = sum(1 for a in x for b in y if a < b)
    eq = len(x) * len(y) - gt - lt
    return {"n_first": len(x), "n_second": len(y), "U": gt + 0.5 * eq, "cliffs_delta": (gt - lt) / (len(x) * len(y))}
