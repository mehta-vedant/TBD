from io import BytesIO
import unittest

from docx import Document
from docx.shared import Pt

from workflow.deterministic_formatter import format_docx, verify_docx


class DeterministicFormatterTests(unittest.TestCase):
    def test_normalizes_observable_document_rules_without_changing_text(self):
        source_document = Document()
        run = source_document.add_paragraph().add_run("Manuscript content remains unchanged.")
        run.font.name = "Arial"
        run.font.size = Pt(10)
        source_stream = BytesIO()
        source_document.save(source_stream)
        rules = {
            "document": {
                "font": "Times New Roman",
                "font_size": 12,
                "line_spacing": 2.0,
                "margins": {"top": "1in", "bottom": "1in", "left": "1in", "right": "1in"},
            }
        }

        formatted = format_docx(source_stream.getvalue(), rules)
        report = verify_docx(formatted, rules)
        output_document = Document(BytesIO(formatted))

        self.assertEqual(output_document.paragraphs[0].text, "Manuscript content remains unchanged.")
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["compliance_score"], 100)
        self.assertEqual(report["coverage"], 100)


if __name__ == "__main__":
    unittest.main()
