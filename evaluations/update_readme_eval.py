"""Insert actual supplied-intent results, without inventing missing metrics."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
summary_path = ROOT / "evaluations" / "results" / "sample_intents" / "summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8"))
if summary.get("suite") != "provided intents.json" or summary.get("completed", 0) < 25:
    raise SystemExit("Run at least 25 supplied intents before publishing these results.")
cost = summary.get("estimated_cost_usd")
cost_label = f"${cost:.6f} USD (estimated paid-tier equivalent)" if cost is not None else "Unavailable (incomplete usage/pricing)"
metrics = [
    ("Supplied intents completed", summary["completed"]),
    ("Passed automated checks", summary["passed_automated_checks"]),
    ("Failed automated checks", summary["failed_automated_checks"]),
    ("Success rate", f'{summary["success_rate_percent"]:.2f}%'),
    ("Detected constraint violation cases", summary["detected_constraint_violation_cases"]),
    ("Detected constraint violation rate", f'{summary["constraint_violation_rate_percent"]:.2f}%'),
    ("Execution errors", summary.get("execution_errors", "Not recorded")),
    ("Average visible agent tool requests", summary["average_agent_requested_tool_calls"]),
    ("Mean latency", f'{summary["average_latency_seconds"]:.2f} seconds'),
    ("Total estimated cost", cost_label),
    ("Cases with cost coverage", summary.get("cost_covered_cases", "Not recorded")),
    ("Cases requiring manual review", summary.get("manual_review_cases", "Not recorded")),
]
table = "\n".join(["**Measured supplied-intent results**", "", "| Metric | Result |", "|---|---:|"] +
                  [f"| {k} | {v} |" for k, v in metrics])
file = ROOT / "README.md"
readme = file.read_text(encoding="utf-8")
start, end = "<!-- EVAL_RESULTS_START -->", "<!-- EVAL_RESULTS_END -->"
if readme.count(start) != 1 or readme.count(end) != 1:
    raise SystemExit("README evaluation markers missing or duplicated; update the results manually.")
a, rest = readme.split(start, 1)
_, b = rest.split(end, 1)
file.write_text(a + start + "\n" + table + "\n" + end + b, encoding="utf-8")
print(table)
print("README updated using measured results; review manual cases before submitting.")
