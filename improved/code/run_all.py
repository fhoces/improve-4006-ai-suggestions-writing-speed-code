"""One command: python3 code/run_all.py <inputs folder> [--settings code/settings.json] [--out out]"""
import argparse
import json
from pathlib import Path

import pipeline

HERE = Path(__file__).resolve().parent

ap = argparse.ArgumentParser()
ap.add_argument("inputs")
ap.add_argument("--settings", default=str(HERE / "settings.json"))
ap.add_argument("--out", default=str(HERE.parent / "out"))
args = ap.parse_args()

s = pipeline.load_settings(args.settings)
t, a, r = pipeline.run(args.inputs, s)
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
t.to_csv(out / "tasks.csv", index=False)
a.to_csv(out / "per_suggestion.csv", index=False)
r["settings"] = s
(out / "result.json").write_text(json.dumps(r, indent=2))
raw = json.loads(Path(args.settings).read_text())["_places"]
with open(out / "choices.tsv", "w") as f:
    f.write("switch\tvalue\tplace_in_paper\n")
    for k, v in s.items():
        f.write(f"{k}\t{v}\t{raw.get(k, '')}\n")
    f.write("writing_tasks_only\tfood, celebrity, festival, email\tsection 3.2 and section 4 (472 essays); attention check dropped\n")
    f.write("ai_condition_only\tAI\tfootnote 6\n")
    f.write("accepted\tcount of TAB accepts in the task\tsection 3.3.1\n")
    f.write("words_counted\tall words of the final essay\tsection 3.5.1 item 4: formula 'Number of words in the essay'; its prose says 'words written by the user' (alternative, not a switch: words typed by the participant only, without accepted suggestions; added by the second check)\n")
print(f"tasks: {len(t)}  kept for the test: {len(a)} ({r['first_group']} {r['n_first']}, {r['second_group']} {r['n_second']})")
print(f"U = {r['U']:.1f}  p = {r['p']:.3g}  Cliff's D = {r['cliffs_delta']:.3f}  "
      f"means {r['mean_first']:.4f} vs {r['mean_second']:.4f}")
