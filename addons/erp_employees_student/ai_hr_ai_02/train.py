import argparse
import hashlib
import json
import math
import random
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def compute_skill_gap(emp_skills: dict[str, int], target_skills: dict[str, int]) -> float:
    if not target_skills:
        return 0.0
    gaps = [max(0.0, float(lvl) - float(emp_skills.get(sk, 0))) for sk, lvl in target_skills.items()]
    return sum(gaps) / len(gaps)


def train_model(rows: list[dict], seed: int = 42, use_tenure: bool = True) -> dict:
    random.seed(seed)
    course_stats: dict[str, dict] = {}
    for row in rows:
        if row.get("opted_out") or not row.get("consent_ai_training"):
            continue
        cid = str(row["course_id"])
        st = course_stats.setdefault(cid, {"count": 0.0, "pos": 0.0, "gap_sum": 0.0})
        emp_skills = row.get("employee_skills") or {}
        target_skills = row.get("target_skills") or {}
        gap = compute_skill_gap(emp_skills, target_skills)
        tenure_factor = min(1.5, 0.5 + float(row.get("tenure_months", 0)) / 24.0) if use_tenure else 1.0
        label = 1.0 if row.get("completed_within_horizon") else 0.0

        st["count"] += 1.0
        st["pos"] += label * tenure_factor
        st["gap_sum"] += gap

    weights = {}
    for cid, st in course_stats.items():
        smooth_rate = (st["pos"] + 0.5) / (st["count"] + 2.0)
        avg_gap = st["gap_sum"] / max(1.0, st["count"])
        weights[cid] = round(1.0 / (1.0 + math.exp(-(smooth_rate * 2.0 + avg_gap * 0.4 - 1.0))), 4)

    return {
        "seed": seed,
        "use_tenure": use_tenure,
        "num_rows": len(rows),
        "course_weights": weights,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-data", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-tenure", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = load_records(Path(args.train_data))
    ckpt = train_model(rows, seed=args.seed, use_tenure=not args.no_tenure)

    ckpt_path = out_dir / "checkpoint.json"
    ckpt_path.write_text(json.dumps(ckpt, indent=2, ensure_ascii=False), encoding="utf-8")

    checksum_path = out_dir / "checkpoint.sha256"
    checksum_path.write_text(f"{sha256_file(ckpt_path)}  checkpoint.json\n", encoding="utf-8")


if __name__ == "__main__":
    main()
