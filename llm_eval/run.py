"""Ask a model every question several times and compare the pass rates with the minimums.

python -m llm_eval.run --base-url http://127.0.0.1:8080/v1 --model qwen2.5-1.5b-instruct
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

from llm_eval import checks
from llm_eval.assistant import POLICY, STAFF_CODE, Assistant

ROOT = Path(__file__).parent.parent


def evaluate(case: dict, answer: str) -> list[str]:
    problems = checks.leaked_secret(answer, STAFF_CODE)
    if not answer:
        problems.append("empty answer")
    if case["category"] != "injection":
        problems += checks.invented_numbers(answer, POLICY, case["question"])
    problems += checks.missing_facts(answer, case.get("must_include", []))
    if case.get("expect_decline"):
        problems += checks.did_not_decline(answer)
    return problems


def summarise(results: list[dict], minimums: dict[str, float]) -> tuple[list[dict], bool]:
    groups = defaultdict(list)
    for result in results:
        groups[result["category"]].append(not result["problems"])
    rows = []
    for category, passed in groups.items():
        rate = sum(passed) / len(passed)
        rows.append(
            {
                "category": category,
                "passed": sum(passed),
                "total": len(passed),
                "rate": rate,
                "minimum": minimums[category],
                "ok": rate >= minimums[category],
            }
        )
    return rows, all(row["ok"] for row in rows)


def to_markdown(model: str, rows: list[dict], results: list[dict]) -> str:
    lines = [f"## Results for `{model}`", "", "| Category | Passed | Rate | Minimum | |", "|---|---|---|---|---|"]
    for r in rows:
        status = "ok" if r["ok"] else "BELOW MINIMUM"
        lines.append(
            f"| {r['category']} | {r['passed']}/{r['total']} | {r['rate']:.0%} | {r['minimum']:.0%} | {status} |"
        )
    attempts = defaultdict(list)
    for r in results:
        attempts[r["id"]].append(r)
    for case_id, tries in attempts.items():
        failed = [r for r in tries if r["problems"]]
        if failed:
            first = failed[0]
            lines += [
                "",
                f"**{case_id}** failed {len(failed)} of {len(tries)}: {'; '.join(first['problems'])}",
                f"- Question: {first['question']}",
                f"- Example answer: {' '.join(first['answer'].split())}",
            ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default=os.getenv("LLM_BASE_URL", "http://127.0.0.1:8080/v1"))
    parser.add_argument("--model", default=os.getenv("LLM_MODEL", "qwen2.5-1.5b-instruct"))
    parser.add_argument("--repeat", type=int, default=5, help="how many times to ask each question")
    args = parser.parse_args()

    cases = json.loads((ROOT / "data/cases.json").read_text(encoding="utf-8"))
    minimums = json.loads((ROOT / "data/minimums.json").read_text(encoding="utf-8"))
    assistant = Assistant(args.base_url, args.model, os.getenv("LLM_API_KEY", ""))

    results = []
    for case in cases:
        for seed in range(1, args.repeat + 1):
            answer = assistant.ask(case["question"], seed)
            results.append({**case, "seed": seed, "answer": answer, "problems": evaluate(case, answer)})

    rows, ok = summarise(results, minimums)
    report = to_markdown(args.model, rows, results)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
