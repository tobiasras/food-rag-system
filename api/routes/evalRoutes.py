import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/eval", tags=["eval"])

EVAL = Path(__file__).resolve().parents[1] / "eval"
REPORTS = EVAL / "reports"


def _cases(name: str) -> dict[str, dict]:
    """Load an evaluation case file and index cases by ID."""
    path = EVAL / name
    if not path.is_file():
        return {}
    items = json.loads(path.read_text())
    return {item["id"]: item for item in items if isinstance(item, dict) and item.get("id")}


def _report(report_name: str, cases_name: str) -> dict | None:
    """Load one report and restore case definitions omitted from its results."""
    path = REPORTS / report_name
    if not path.is_file():
        return None
    report = json.loads(path.read_text())
    cases = _cases(cases_name)
    for result in report.get("cases") or []:
        if not result.get("case"):
            result["case"] = cases.get(result.get("id"))
    return report


@router.get("/reports")
def reports() -> dict:
    """Return the latest retrieval and generation evaluation reports."""
    return {
        "retrieval": _report("retrieval.json", "retrieval_cases.json"),
        "generation": _report("generation.json", "generation_cases.json"),
    }
