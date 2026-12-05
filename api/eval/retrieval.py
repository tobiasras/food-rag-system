import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from clients.fusiki import close as close_fuseki
from clients.llm import close as close_llm
from clients.qdrant import client as qdrant_client

from pipeline.retrival import retrieve

CASES_PATH = Path(__file__).resolve().parent / "retrieval_cases.json"
REPORT_PATH = Path(__file__).resolve().parent / "reports" / "retrieval.json"


def _contains(expected, actual) -> bool:
    """Compare expected and actual tool values using tolerant matching."""
    if isinstance(expected, list):
        if isinstance(actual, str):
            actual = [actual]
        if not isinstance(actual, list):
            return False
        actual_text = [str(item).casefold() for item in actual]
        return all(
            any(str(item).casefold() in text for text in actual_text)
            for item in expected
        )
    if isinstance(expected, bool) or actual is None:
        return expected == actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float, str)):
        try:
            return float(expected) == float(actual)
        except (TypeError, ValueError):
            return False
    if isinstance(expected, str):
        return expected.casefold() in str(actual).casefold()
    return expected == actual


def _score(case: dict, tools: list[dict]) -> list[str]:
    """Return tool, argument, and result failures for one retrieval case."""
    failures: list[str] = []
    actual = {tool.get("name") for tool in tools}
    expected = set(case.get("tools") or [])
    if actual != expected:
        failures.append(f"tools {sorted(actual)} != {sorted(expected)}")

    for key, value in (case.get("arguments") or {}).items():
        matched = False
        for tool in tools:
            arguments = tool.get("arguments")
            if isinstance(arguments, dict) and key in arguments and _contains(value, arguments[key]):
                matched = True
                break
        if not matched:
            failures.append(f"argument {key}")

    text = "\n\n".join(tool.get("result") or "" for tool in tools)
    for name in case.get("names") or []:
        if name.casefold() not in text.casefold():
            failures.append(f"missing name {name}")

    if case.get("expect_recipes") and not case.get("names"):
        if not text.strip():
            failures.append("empty result")

    return failures


def _write_report(results: list[dict]) -> None:
    """Write aggregate retrieval results to the report file."""
    passed = sum(1 for result in results if result["passed"])
    report = {"passed": passed, "failed": len(results) - passed, "cases": results}
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{passed}/{len(results)} passed")
    print(f"wrote {REPORT_PATH}")


async def main() -> int:
    """Run every retrieval case and return a process exit code."""
    cases = json.loads(CASES_PATH.read_text())
    results: list[dict] = []

    try:
        for case in cases:
            tools, _retrieval = await retrieve(case["question"])
            failures = _score(case, tools)
            results.append(
                {
                    "id": case["id"],
                    "passed": not failures,
                    "failures": failures,
                    "case": case,
                    "tools": [
                        {
                            "name": tool.get("name"),
                            "arguments": tool.get("arguments"),
                            "result": tool.get("result") or "",
                        }
                        for tool in tools
                    ],
                }
            )
            status = "PASS" if not failures else "FAIL"
            detail = "" if not failures else "  " + "; ".join(failures)
            print(f"{status} {case['id']}{detail}")
    finally:
        await qdrant_client.close()
        await close_fuseki()
        await close_llm()

    _write_report(results)
    return 0 if all(result["passed"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
