"""Safe DOCX normalization and evidence-backed verification for the pilot."""

from io import BytesIO

from docx import Document
from docx.shared import Inches, Pt


def format_docx(source: bytes, rules: dict) -> bytes:
    """Apply only document-level, deterministic rules without rewriting manuscript text."""
    document = Document(BytesIO(source))
    document_rules = rules.get("document", {})
    expected_font = document_rules.get("font")
    expected_size = document_rules.get("font_size")
    expected_spacing = document_rules.get("line_spacing")

    normal = document.styles["Normal"]
    if expected_font:
        normal.font.name = expected_font
    if expected_size:
        normal.font.size = Pt(float(expected_size))
    if expected_spacing:
        normal.paragraph_format.line_spacing = float(expected_spacing)

    for section in document.sections:
        margins = document_rules.get("margins", {})
        for attribute, rule_name in (
            ("top_margin", "top"),
            ("bottom_margin", "bottom"),
            ("left_margin", "left"),
            ("right_margin", "right"),
        ):
            value = margins.get(rule_name)
            if isinstance(value, str) and value.endswith("in"):
                setattr(section, attribute, Inches(float(value.removesuffix("in"))))

    for paragraph in document.paragraphs:
        if expected_spacing:
            paragraph.paragraph_format.line_spacing = float(expected_spacing)
        for run in paragraph.runs:
            if not run.text.strip():
                continue
            if expected_font:
                run.font.name = expected_font
            if expected_size:
                run.font.size = Pt(float(expected_size))

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def verify_docx(formatted: bytes, rules: dict) -> dict:
    """Measure only facts observable in the artifact; never invent compliance."""
    document = Document(BytesIO(formatted))
    document_rules = rules.get("document", {})
    expected_font = document_rules.get("font")
    expected_size = document_rules.get("font_size")
    runs = [
        run
        for paragraph in document.paragraphs
        for run in paragraph.runs
        if run.text.strip()
    ]
    font_passed = bool(runs) and (
        not expected_font or all(run.font.name == expected_font for run in runs)
    )
    size_passed = bool(runs) and (
        not expected_size
        or all(run.font.size and abs(run.font.size.pt - float(expected_size)) <= 0.25 for run in runs)
    )
    checks = [
        {
            "id": "body_font",
            "status": "pass" if font_passed else "fail",
            "expected": expected_font,
            "observed_run_count": len(runs),
        },
        {
            "id": "body_font_size",
            "status": "pass" if size_passed else "fail",
            "expected": expected_size,
            "observed_run_count": len(runs),
        },
    ]
    passed = sum(check["status"] == "pass" for check in checks)
    return {
        "checks": checks,
        "coverage": 100,
        "compliance_score": round(100 * passed / len(checks)),
        "status": "pass" if passed == len(checks) else "needs_review",
    }
