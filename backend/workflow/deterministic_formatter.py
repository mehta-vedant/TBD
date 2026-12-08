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


def _requirement_paths(value: object, prefix: str = "") -> list[str]:
    """List rule leaves that represent manuscript requirements, not rule metadata."""
    if isinstance(value, dict):
        paths: list[str] = []
        for key, child in value.items():
            if key in {"style_name", "apa_ref"}:
                continue
            child_prefix = f"{prefix}.{key}" if prefix else key
            paths.extend(_requirement_paths(child, child_prefix))
        return paths
    return [prefix]


def _check(check_id: str, expected: object, passed: bool, **observations: object) -> dict:
    return {
        "id": check_id,
        "status": "pass" if passed else "fail",
        "expected": expected,
        **observations,
    }


def verify_docx(formatted: bytes, rules: dict) -> dict:
    """Measure observable artifact facts and explicitly report unmeasured rules.

    A perfect score reflects only the rules actually measured. Coverage expresses
    how much of the approved rule snapshot was measured, so a partial pilot can
    never be mistaken for full journal compliance.
    """
    document = Document(BytesIO(formatted))
    document_rules = rules.get("document", {})
    runs = [
        run
        for paragraph in document.paragraphs
        for run in paragraph.runs
        if run.text.strip()
    ]
    paragraphs = [paragraph for paragraph in document.paragraphs if paragraph.text.strip()]
    checks: list[dict] = []
    measured_paths: set[str] = set()

    expected_font = document_rules.get("font")
    if expected_font is not None:
        measured_paths.add("document.font")
        checks.append(
            _check(
                "body_font",
                expected_font,
                bool(runs) and all(run.font.name == expected_font for run in runs),
                observed_run_count=len(runs),
            )
        )

    expected_size = document_rules.get("font_size")
    if expected_size is not None:
        measured_paths.add("document.font_size")
        checks.append(
            _check(
                "body_font_size",
                expected_size,
                bool(runs)
                and all(
                    run.font.size and abs(run.font.size.pt - float(expected_size)) <= 0.25
                    for run in runs
                ),
                observed_run_count=len(runs),
            )
        )

    expected_spacing = document_rules.get("line_spacing")
    if expected_spacing is not None:
        measured_paths.add("document.line_spacing")
        checks.append(
            _check(
                "body_line_spacing",
                expected_spacing,
                bool(paragraphs)
                and all(
                    paragraph.paragraph_format.line_spacing is not None
                    and abs(float(paragraph.paragraph_format.line_spacing) - float(expected_spacing)) <= 0.01
                    for paragraph in paragraphs
                ),
                observed_paragraph_count=len(paragraphs),
            )
        )

    margins = document_rules.get("margins", {})
    for attribute, rule_name in (
        ("top_margin", "top"),
        ("bottom_margin", "bottom"),
        ("left_margin", "left"),
        ("right_margin", "right"),
    ):
        expected_margin = margins.get(rule_name)
        path = f"document.margins.{rule_name}"
        if not (isinstance(expected_margin, str) and expected_margin.endswith("in")):
            continue
        expected_inches = float(expected_margin.removesuffix("in"))
        measured_paths.add(path)
        checks.append(
            _check(
                f"margin_{rule_name}",
                expected_margin,
                bool(document.sections)
                and all(abs(getattr(section, attribute).inches - expected_inches) <= 0.01 for section in document.sections),
                observed_section_count=len(document.sections),
            )
        )

    required_paths = set(_requirement_paths(rules))
    unmeasured_paths = sorted(required_paths - measured_paths)
    passed = sum(check["status"] == "pass" for check in checks)
    measured_count = len(checks)
    coverage = round(100 * measured_count / len(required_paths)) if required_paths else 0
    score = round(100 * passed / measured_count) if measured_count else 0
    if not checks:
        verification_status = "unmeasured"
    elif passed != measured_count:
        verification_status = "needs_review"
    elif unmeasured_paths:
        verification_status = "partial"
    else:
        verification_status = "pass"
    return {
        "checks": checks,
        "coverage": coverage,
        "compliance_score": score,
        "status": verification_status,
        "rule_count": len(required_paths),
        "measured_rule_count": measured_count,
        "unmeasured_rule_paths": unmeasured_paths,
    }
