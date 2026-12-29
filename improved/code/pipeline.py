"""Productivity per accepted suggestion, India against the US (section 4.1.3 of the paper).

Our code, written from the paper; never run on the authors' data.
Inputs (one folder): participants.csv, events.csv, essays.csv (column names are ours; see README of the inputs).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

TASK_KEYS = ["participant_id", "task_id"]
WRITING_TASKS = ["food", "celebrity", "festival", "email"]   # Table 2; the attention check is not one of them
REQUIRED = {
    "participants.csv": ["participant_id", "country", "condition"],
    "events.csv": ["event_id", "participant_id", "task_id", "event_type", "ts_ms"],
    "essays.csv": ["participant_id", "task_id", "essay"],
}


def load_settings(path):
    s = json.loads(Path(path).read_text())
    return {k: v for k, v in s.items() if not k.startswith("_")}


def load_inputs(folder):
    folder = Path(folder)
    out = {}
    for name, cols in REQUIRED.items():
        f = folder / name
        if not f.exists():
            sys.exit(f"STOP: input file missing: {name} in {folder}")
        df = pd.read_csv(f, dtype={"participant_id": str, "task_id": str}, keep_default_na=False, na_values=[""])
        miss = [c for c in cols if c not in df.columns]
        if miss:
            sys.exit(f"STOP: {name} lacks columns {miss}")
        out[name.split(".")[0]] = df
    return out


def count_words(text, how):
    text = "" if pd.isna(text) else str(text)
    if how == "whitespace":
        return len(text.split())
    if how == "regex_words":
        return len(re.findall(r"\w+", text))
    raise ValueError(how)


def task_table(d, s):
    """One row per participant and writing task: words, seconds, suggestions shown and accepted."""
    ev = d["events"].sort_values(TASK_KEYS + ["ts_ms"])
    start = ev.loc[ev.event_type == "task_start"].groupby(TASK_KEYS)["ts_ms"].min().rename("start_ms")
    first = ev.loc[ev.event_type == "first_input"].groupby(TASK_KEYS)["ts_ms"].min().rename("first_input_ms")
    submit = ev.loc[ev.event_type == "task_submit"].groupby(TASK_KEYS)["ts_ms"].max().rename("submit_ms")
    shown = ev.loc[ev.event_type == "suggestion_shown"].groupby(TASK_KEYS).size().rename("shown")
    accepted = ev.loc[ev.event_type == "suggestion_accepted"].groupby(TASK_KEYS).size().rename("accepted")
    t = pd.concat([start, first, submit, shown, accepted], axis=1).reset_index()
    t[["shown", "accepted"]] = t[["shown", "accepted"]].fillna(0).astype(int)
    if s["duration"] == "start_to_submit":
        t["seconds"] = (t.submit_ms - t.start_ms) / 1000.0
    elif s["duration"] == "first_input_to_submit":
        t["seconds"] = (t.submit_ms - t.first_input_ms) / 1000.0
    else:
        raise ValueError(s["duration"])
    es = d["essays"][TASK_KEYS + ["essay"]].copy()
    es["words"] = es["essay"].map(lambda x: count_words(x, s["word_count"]))
    t = t.merge(es[TASK_KEYS + ["words"]], on=TASK_KEYS, how="left", validate="one_to_one")
    t = t.merge(d["participants"][["participant_id", "country", "condition"]], on="participant_id",
                how="left", validate="many_to_one")
    if t.country.isna().any():
        sys.exit("STOP: events of a participant not in participants.csv")
    t = t.loc[t.task_id.isin(WRITING_TASKS)]
    return t.reset_index(drop=True)


def per_suggestion(t, s):
    """Productivity (words per second) divided by suggestions accepted; AI condition; up to max_accepted."""
    a = t.loc[t.condition == "AI"].copy()
    a["productivity"] = a.words / a.seconds
    z = s["zero_accepted"]
    if z == "drop":
        a = a.loc[a.accepted > 0]
    elif z not in ("keep_inf", "keep_zero"):
        raise ValueError(z)
    a = a.loc[a.accepted <= s["max_accepted"]].copy()
    with np.errstate(divide="ignore"):
        a["per_suggestion"] = a.productivity / a.accepted
    if z == "keep_zero":
        a.loc[a.accepted == 0, "per_suggestion"] = 0.0
    if s["unit_of_test"] == "participant":
        a = a.groupby(["participant_id", "country"], as_index=False)["per_suggestion"].mean()
    elif s["unit_of_test"] != "task":
        raise ValueError(s["unit_of_test"])
    return a


def compare(a, s):
    first, second = ("India", "United States") if s["group_order"] == "India_first" else ("United States", "India")
    x = a.loc[a.country == first, "per_suggestion"].to_numpy(float)
    y = a.loc[a.country == second, "per_suggestion"].to_numpy(float)
    res = mannwhitneyu(x, y, alternative="two-sided", method=s["p_method"])
    n1, n2 = len(x), len(y)
    U = float(res.statistic)
    return {
        "first_group": first, "second_group": second, "n_first": n1, "n_second": n2,
        "U": U, "p": float(res.pvalue), "cliffs_delta": 2.0 * U / (n1 * n2) - 1.0,
        "mean_first": float(np.mean(x[np.isfinite(x)])) if n1 else None,
        "mean_second": float(np.mean(y[np.isfinite(y)])) if n2 else None,
    }


def run(inputs, settings):
    d = load_inputs(inputs)
    t = task_table(d, settings)
    a = per_suggestion(t, settings)
    return t, a, compare(a, settings)
