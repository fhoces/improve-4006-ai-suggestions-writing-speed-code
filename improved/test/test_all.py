"""All tests: python3 test/test_all.py   (writes out/checks.txt). Made-up files only; never the authors' data."""
import importlib.util
import itertools
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "test"))
from reference import reference  # noqa: E402

BASE = {k: v for k, v in json.loads((ROOT / "code/settings.json").read_text()).items() if not k.startswith("_")}
GRID = [dict(BASE, unit_of_test=u, zero_accepted=z, word_count=w, duration=d)
        for u, z, w, d in itertools.product(["task", "participant"], ["drop", "keep_inf", "keep_zero"],
                                            ["whitespace", "regex_words"], ["start_to_submit", "first_input_to_submit"])]
FAKES = [ROOT / "test/fake", ROOT / "test/fake2"]
lines, failures = [], 0


def check(name, ok, detail):
    global failures
    failures += (not ok)
    lines.append(f"{'PASS' if ok else 'FAIL'}\t{name}\t{detail}")


def load_pipeline(src_text=None):
    path = ROOT / "code/pipeline.py"
    if src_text is not None:
        tmp = Path(tempfile.mkdtemp()) / "pipeline_mut.py"
        tmp.write_text(src_text)
        path = tmp
    spec = importlib.util.spec_from_file_location(f"pl{id(src_text)}", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def same(r, ref):
    return (r["n_first"], r["n_second"]) == (ref["n_first"], ref["n_second"]) and \
        math.isclose(r["U"], ref["U"], abs_tol=1e-9) and math.isclose(r["cliffs_delta"], ref["cliffs_delta"], abs_tol=1e-12)


pl = load_pipeline()

# 1. Hand-computed tiny case (expected values worked out by hand in test/tiny/README.txt)
HAND = [({}, (1, 2, 1.5, 0.5)), ({"duration": "first_input_to_submit"}, (1, 2, 1.0, 0.0)),
        ({"zero_accepted": "keep_zero"}, (1, 3, 2.5, 2 / 3)), ({"zero_accepted": "keep_inf"}, (1, 3, 1.5, 0.0))]
for extra, (n1, n2, U, D) in HAND:
    r = pl.run(ROOT / "test/tiny", dict(BASE, **extra))[2]
    got = (r["n_first"], r["n_second"], r["U"], round(r["cliffs_delta"], 12))
    check(f"hand case {extra or 'default'}", got == (n1, n2, U, round(D, 12)), f"ours {got} by hand {(n1, n2, U, round(D, 12))}")

# 1b. Added by the second check: U, p and D depend on ranks only, so a wrong unit of time (milliseconds for seconds)
#     passed every test. The group means (the bar heights of Figure 5(c)) do not: India [1.0], US [0.5, 1.0] by hand.
r = pl.run(ROOT / "test/tiny", BASE)[2]
got = (round(r["mean_first"], 12), round(r["mean_second"], 12))
check("hand case means in words per second per suggestion", got == (1.0, 0.75), f"ours {got} by hand (1.0, 0.75)")

# 2. Printed numbers of section 4.1.1 (two other U tests of the paper): with all AI tasks, n1*n2 = 144*116, and our
#    convention D = 2U/(n1*n2) - 1 for the India sample gives the printed D. Supports switches S1 (task unit) and S6.
for U, D in [(10614.0, 0.27), (10748.0, 0.29)]:
    ours = 2 * U / (144 * 116) - 1
    check(f"printed 4.1.1 identity U={U}", round(ours, 2) == D, f"ours {ours:.4f} printed {D}")

# 3. Our pipeline against the independent reference, every combination of switches, two made-up sets
for f in FAKES:
    bad = [g for g in GRID if not same(pl.run(f, g)[2], reference(f, g))]
    check(f"pipeline = reference on {f.name}, {len(GRID)} switch settings", not bad, f"{len(GRID) - len(bad)} of {len(GRID)} agree")

# 4. Planted errors: each mutant of code/pipeline.py must disagree with the reference
SRC = (ROOT / "code/pipeline.py").read_text()
MUTANTS = {
    "M1 attention check kept": ('t.task_id.isin(WRITING_TASKS)', 't.task_id.isin(WRITING_TASKS + ["attention_check"])'),
    "M2 cap < 7 not <= 7": ('a.accepted <= s["max_accepted"]', 'a.accepted < s["max_accepted"]'),
    "M3 No AI condition kept": ('a = t.loc[t.condition == "AI"].copy()', 'a = t.copy()'),
    "M4 essays merged on participant only": (
        't = t.merge(es[TASK_KEYS + ["words"]], on=TASK_KEYS, how="left", validate="one_to_one")',
        't = t.merge(es[TASK_KEYS + ["words"]].drop_duplicates("participant_id").drop(columns="task_id"), on="participant_id", how="left")'),
    "M5 country groups swapped": ('first, second = ("India", "United States") if', 'second, first = ("India", "United States") if'),
    "M6 participant means always": ('if s["unit_of_test"] == "participant":', 'if True:'),
    "M7 divided by shown, not accepted": ('a.productivity / a.accepted', 'a.productivity / a.shown'),
    "M8 submit of the participant's last task": ('["ts_ms"].max().rename("submit_ms")',
                                                 '["ts_ms"].max().groupby(level=0).transform("max").rename("submit_ms")'),
    "M9 zero-accepted essays not dropped": ('a = a.loc[a.accepted > 0]', 'a = a'),
}
for name, (old, new) in MUTANTS.items():
    assert SRC.count(old) == 1, f"mutant text not unique: {name}"
    m = load_pipeline(SRC.replace(old, new))
    caught_default, caught_any = False, 0
    for g in GRID:
        try:
            diff = not same(m.run(FAKES[0], g)[2], reference(FAKES[0], g))
        except Exception:
            diff = True
        caught_any += diff
        if g == BASE:
            caught_default = diff
    check(f"planted error {name} is caught", caught_any > 0,
          f"caught under {caught_any} of {len(GRID)} settings; under the defaults: {'yes' if caught_default else 'no'}")

(ROOT / "out").mkdir(exist_ok=True)
(ROOT / "out/checks.txt").write_text("\n".join(lines) + f"\n{failures} failed of {len(lines)}\n")
print("\n".join(lines))
print(f"{failures} failed of {len(lines)}")
sys.exit(1 if failures else 0)
