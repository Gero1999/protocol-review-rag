"""Measure retrieval and review quality on the bundled synthetic study."""

import argparse
import json
import os
from collections import Counter
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from rag_review.retrieval import retrieve
from rag_review.workflow import Planner, ask, make_langchain_planner

STUDY = Path(__file__).resolve().parents[1] / "demo" / "study"
RETRIEVAL_LIMIT = 6
METRICS = {
    "outcome": "Answered or declined as expected",
    "check_selection": "Exact check selection",
    "citations": "Complete expected citations",
    "findings": "Exact flags and counts",
    "protocol_details": "Expected protocol details",
    "abstention": "Unsupported questions declined",
}


def _findings_match(checks: list[dict], expected: dict) -> bool:
    denominator = expected["denominator"]
    for check in checks:
        expected_flags = {
            (subject, status)
            for status, subjects in expected["checks"][check["check_id"]].items()
            for subject in subjects
        }
        findings = check["findings"]
        flags = {
            (item["USUBJID"], item["status"]) for item in findings if item["status"] != "pass"
        }
        expected_counts = Counter(status for _, status in expected_flags)
        expected_counts["pass"] = denominator - len(expected_flags)
        if (
            flags != expected_flags
            or Counter(check["counts"]) != expected_counts
            or check["denominator"] != denominator
            or len(findings) != denominator
            or len({item["USUBJID"] for item in findings}) != denominator
            or Counter(item["status"] for item in findings) != expected_counts
        ):
            return False
    return True


def _score(case: dict, retrieved: list[str], result: dict, expected_findings: dict) -> dict:
    expected_sources = set(case["sources"])
    cited = {source["id"] for source in result["sources"]}
    retrieved_sources = set(retrieved)
    missing_citations = expected_sources - cited
    actual_checks = sorted(check["check_id"] for check in result["checks"])
    expected_checks = sorted(case["checks"])
    answerable = case["status"] == "answered"
    answered = result["status"] == "answered"
    declined = result["status"] in {"unsupported", "insufficient_sources"} and not actual_checks
    exact_selection = answered and actual_checks == expected_checks
    answer = " ".join(result["answer"].casefold().split())
    phrases = case.get("answer_contains", [])
    missing_details = [phrase for phrase in phrases if phrase.casefold() not in answer]
    return {
        "id": case["id"],
        "question": case["question"],
        "status": result["status"],
        "checks": actual_checks,
        "expected_checks": expected_checks,
        "retrieved_sources": retrieved,
        "missing_retrieval_sources": sorted(expected_sources - retrieved_sources),
        "missing_citations": sorted(missing_citations),
        "missing_protocol_details": missing_details,
        "retrieval_recall": (
            len(expected_sources & retrieved_sources) / len(expected_sources)
            if expected_sources else None
        ),
        "outcome": answered if answerable else declined,
        "check_selection": exact_selection if answerable else None,
        "citations": answered and not missing_citations if expected_sources else None,
        "findings": exact_selection and _findings_match(result["checks"], expected_findings)
        if expected_checks else None,
        "protocol_details": answered and not missing_details if phrases else None,
        "abstention": declined if not answerable else None,
    }


def evaluate(study_dir: Path = STUDY, *, planner: Planner | None = None) -> dict:
    """Run the independent question labels against the same review workflow as the app."""
    cases = json.loads((study_dir / "evaluation_cases.json").read_text(encoding="utf-8"))
    expected_findings = json.loads((study_dir / "expected_findings.json").read_text(encoding="utf-8"))
    planner_calls = 0

    def counted_planner(question, passages):
        nonlocal planner_calls
        planner_calls += 1
        return planner(question, passages)

    results = []
    for case in cases:
        question = case["question"]
        passages = retrieve(study_dir, question, limit=RETRIEVAL_LIMIT)
        start = perf_counter()
        result = ask(study_dir, question, planner=counted_planner if planner is not None else None)
        elapsed_ms = (perf_counter() - start) * 1_000
        scored = _score(case, [passage["id"] for passage in passages], result, expected_findings)
        results.append(scored | {"latency_ms": round(elapsed_ms, 1)})

    recalls = [row["retrieval_recall"] for row in results if row["retrieval_recall"] is not None]
    metrics = {}
    for key in METRICS:
        values = [row[key] for row in results if row[key] is not None]
        metrics[key] = {"passed": sum(values), "total": len(values)}
    return {
        "case_count": len(results),
        "retrieval": {"k": RETRIEVAL_LIMIT, "mean_recall": mean(recalls), "cases": len(recalls)},
        "metrics": metrics,
        "median_latency_ms": median(row["latency_ms"] for row in results),
        "planner_calls": planner_calls,
        "cases": results,
    }


def _print_report(report: dict) -> None:
    retrieval = report["retrieval"]
    mode = report["mode"]
    if report["model"]:
        mode += f" ({report['model']})"
    print(f"{mode} benchmark · {report['case_count']} synthetic questions")
    print(f"Retrieval recall@{retrieval['k']}: {retrieval['mean_recall']:.1%} across {retrieval['cases']} questions")
    for key, label in METRICS.items():
        metric = report["metrics"][key]
        print(f"{label}: {metric['passed']}/{metric['total']}")
    print(f"Median review latency: {report['median_latency_ms']:.1f} ms")
    print(f"Planner calls: {report['planner_calls']}")
    print("\nPer-question misses")
    misses = False
    for case in report["cases"]:
        failed = [label for key, label in METRICS.items() if case[key] is False]
        if case["missing_retrieval_sources"]:
            failed.append("retrieval missed " + ", ".join(case["missing_retrieval_sources"]))
        if failed:
            print(f"- {case['id']}: " + " | ".join(failed))
            if case["check_selection"] is False:
                print(f"  Expected checks {case['expected_checks']}, received {case['checks']}")
            misses = True
    if not misses:
        print("None")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("offline", "openai"), default="offline")
    parser.add_argument("--json", action="store_true", help="Include per-question results as JSON.")
    args = parser.parse_args()

    planner = None
    model_name = None
    if args.mode == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("--mode openai requires OPENAI_API_KEY")
        from langchain_openai import ChatOpenAI

        model_name = os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        planner = make_langchain_planner(ChatOpenAI(model=model_name, max_retries=1, timeout=20))

    report = evaluate(planner=planner) | {"mode": args.mode, "model": model_name}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _print_report(report)


if __name__ == "__main__":
    main()
