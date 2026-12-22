import argparse
import json
from pathlib import Path

from train import compute_skill_gap, load_records, train_model


def score_baseline_overlap(row: dict) -> float:
    emp = set((row.get("employee_skills") or {}).keys())
    target = set((row.get("target_skills") or {}).keys())
    if not target:
        return 0.0
    return len(emp & target) / len(target)


def score_baseline_popularity(row: dict, pop_map: dict[str, float]) -> float:
    group = str(row.get("skill_group") or "general")
    return pop_map.get(group, 0.0)


def evaluate_rows(rows: list[dict], weights: dict[str, float], threshold: float, check_prereq: bool) -> dict:
    total = len(rows)
    if total == 0:
        return {"count": 0, "abstain_rate": 0.0, "precision_at_1": 0.0}

    abstained = 0
    hits = 0
    evaluated = 0

    for row in rows:
        if check_prereq and row.get("missing_prereq"):
            continue
        cid = str(row["course_id"])
        gap = compute_skill_gap(row.get("employee_skills") or {}, row.get("target_skills") or {})
        base_w = weights.get(cid, 0.25)
        conf = min(1.0, max(0.0, 0.5 * base_w + 0.5 * min(1.0, gap / 3.0)))

        if conf < threshold:
            abstained += 1
            continue

        evaluated += 1
        pred = 1 if conf >= threshold else 0
        truth = 1 if row.get("completed_within_horizon") else 0
        if pred == truth:
            hits += 1

    return {
        "count": total,
        "evaluated": evaluated,
        "abstained": abstained,
        "abstain_rate": round(abstained / total, 4),
        "accuracy_on_answered": round(hits / evaluated, 4) if evaluated else 0.0,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-data", required=True)
    parser.add_argument("--eval-data", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--threshold", type=float, default=0.55)
    args = parser.parse_args()

    train_rows = load_records(Path(args.train_data))
    eval_rows = load_records(Path(args.eval_data))
    ckpt = json.loads(Path(args.checkpoint).read_text(encoding="utf-8"))
    weights = ckpt.get("course_weights") or {}

    pop_counts: dict[str, int] = {}
    for r in train_rows:
        g = str(r.get("skill_group") or "general")
        pop_counts[g] = pop_counts.get(g, 0) + 1
    max_pop = max(pop_counts.values()) if pop_counts else 1
    pop_map = {k: v / max_pop for k, v in pop_counts.items()}

    base_overlap = sum(1 for r in eval_rows if (score_baseline_overlap(r) >= 0.5) == bool(r.get("completed_within_horizon")))
    base_pop = sum(1 for r in eval_rows if (score_baseline_popularity(r, pop_map) >= 0.5) == bool(r.get("completed_within_horizon")))

    ablation_no_prereq = evaluate_rows(eval_rows, weights, args.threshold, check_prereq=False)
    ablation_no_tenure_ckpt = train_model(train_rows, seed=ckpt.get("seed", 42), use_tenure=False)
    ablation_no_tenure = evaluate_rows(eval_rows, ablation_no_tenure_ckpt["course_weights"], args.threshold, check_prereq=True)
    full_eval = evaluate_rows(eval_rows, weights, args.threshold, check_prereq=True)

    report = {
        "baselines": {
            "content_skill_overlap_acc": round(base_overlap / len(eval_rows), 4) if eval_rows else 0.0,
            "skill_group_popularity_acc": round(base_pop / len(eval_rows), 4) if eval_rows else 0.0,
        },
        "ablations": {
            "without_prereq_filter": ablation_no_prereq,
            "without_tenure_feature": ablation_no_tenure,
        },
        "full_model": full_eval,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
