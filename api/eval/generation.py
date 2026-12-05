import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from clients.llm import close as close_llm
from pipeline.generation import generate

CASES_PATH = Path(__file__).resolve().parent / "generation_cases.json"
REPORT_PATH = Path(__file__).resolve().parent / "reports" / "generation.json"


def _score(case: dict, answer: str) -> list[str]:
    """Return unmet phrase expectations for one generated answer."""
    failures: list[str] = []
    text = answer.casefold()
    if not answer.strip():
        failures.append("empty answer")

    for phrase in case.get("must_mention") or []:
        if phrase.casefold() not in text:
            failures.append(f"missing {phrase}")

    for phrase in case.get("must_not_mention") or []:
        if phrase.casefold() in text:
            failures.append(f"mentioned {phrase}")

    return failures


def _write_report(results: list[dict]) -> None:
    """Write aggregate generation results to the report file."""
    passed = sum(1 for result in results if result["passed"])
    report = {"passed": passed, "failed": len(results) - passed, "cases": results}
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{passed}/{len(results)} passed")
    print(f"wrote {REPORT_PATH}")


async def main() -> int:
    """Run every generation case and return a process exit code."""
    cases = json.loads(CASES_PATH.read_text())
    results: list[dict] = []
    try:
        for case in cases:
            answer, _usage = await generate(case["question"], case.get("context") or "")
            failures = _score(case, answer)
            results.append(
                {
                    "id": case["id"],
                    "passed": not failures,
                    "failures": failures,
                    "case": case,
                    "answer": answer,
                }
            )
            status = "PASS" if not failures else "FAIL"
            detail = "" if not failures else "  " + "; ".join(failures)
            print(f"{status} {case['id']}{detail}")
    finally:
        await close_llm()

    _write_report(results)
    return 0 if all(result["passed"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
