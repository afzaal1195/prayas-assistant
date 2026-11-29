import json
import sys
from pathlib import Path

BASELINE = "BAAI/bge-small-en-v1.5"
NOISE_QUESTIONS = 2

path = Path("logs/runs.jsonl")
if not path.exists():
    sys.exit("No log yet. Run scripts.evaluate or scripts.demo_search first.")

rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def compare():
    latest = {}
    for r in rows:
        if r["kind"] == "evaluate":
            latest[(r["model"], r["doc"], r["strategy"])] = r
    if not latest:
        sys.exit("No evaluate entries yet.")
    print(f"{'model':<42}{'strategy':<22}{'hit@1':>6}{'hit@3':>7}{'MRR':>6}{'dims':>6}{'sec':>7}")
    for (model, doc, strat), r in sorted(latest.items()):
        print(f"{model:<42}{strat:<22}{r['hit1']:>6.0%}{r['hit3']:>7.0%}{r['mrr']:>6.2f}"
              f"{str(r.get('dims', '-')):>6}{str(r.get('seconds', '-')):>7}")
    print(f"\nGain over {BASELINE}, in questions (1 question = one {1 / next(iter(latest.values()))['questions']:.0%} step):")
    for model in sorted({k[0] for k in latest} - {BASELINE}):
        g1 = g3 = 0
        for (m, doc, strat), r in latest.items():
            base = latest.get((BASELINE, doc, strat))
            if m != model or not base:
                continue
            q = r["questions"]
            g1 += round((r["hit1"] - base["hit1"]) * q)
            g3 += round((r["hit3"] - base["hit3"]) * q)
        verdict = "worth considering" if g3 >= NOISE_QUESTIONS * 2 or g1 >= NOISE_QUESTIONS * 2 else "not clearly better"
        print(f"  {model:<42} hit@1 {g1:+d}  hit@3 {g3:+d}  (summed over 4 strategies) -> {verdict}")
    print(f"\nRule: a model is worth considering only if it gains {NOISE_QUESTIONS * 2}+ questions in total across the 4 strategies (about {NOISE_QUESTIONS} per strategy).")
    print("Also check the dims and sec columns: bigger models use more memory and run slower.")


if "--compare" in sys.argv:
    compare()
else:
    nums = [a for a in sys.argv[1:] if a.isdigit()]
    limit = int(nums[0]) if nums else 30
    print(f"{len(rows)} entries in {path}; showing the last {min(limit, len(rows))}\n")
    for r in rows[-limit:]:
        r = dict(r)
        kind = r.pop("kind")
        when = r.pop("time")
        if kind == "evaluate":
            print(f"{when} evaluate  {r['model']:<42} {r['strategy']:<22} hit@1 {r['hit1']:.0%}  hit@3 {r['hit3']:.0%}  MRR {r['mrr']:.2f}")
        else:
            details = ", ".join(f"{k}={v}" for k, v in r.items())
            print(f"{when} {kind:<9} {details}")
