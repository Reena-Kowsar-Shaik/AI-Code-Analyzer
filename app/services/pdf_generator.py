import io
import re
from datetime import datetime


def _escape_pdf_text(text: str) -> str:
    """Escape special characters in PDF string literals."""
    if text is None:
        return ""
    text = str(text)
    # Replace non-ascii with latin-1 approximations or ?
    text = text.encode("latin-1", "replace").decode("latin-1")
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class SimplePDFReport:
    """
    Pure Python zero-dependency standard PDF 1.4 document generator.
    Creates valid, portable PDF files compatible with all PDF viewers.
    """

    def __init__(self, title: str):
        self.title = title
        self.pages = []
        self.current_page_commands = []
        self.y = 780
        self.page_width = 595.28  # A4 width in points
        self.page_height = 841.89  # A4 height in points
        self.margin_left = 50
        self.line_height = 14

    def _start_new_page(self):
        if self.current_page_commands:
            self.pages.append("\n".join(self.current_page_commands))
        self.current_page_commands = ["BT"]
        self.y = 780

    def add_title(self, text: str):
        if not self.current_page_commands:
            self._start_new_page()
        safe_text = _escape_pdf_text(text)
        self.current_page_commands.append(f"/F1 18 Tf {self.margin_left} {self.y} Td ({safe_text}) Tj")
        self.y -= 25

    def add_subtitle(self, text: str):
        safe_text = _escape_pdf_text(text)
        self.current_page_commands.append(f"0 -18 Td /F2 10 Tf ({safe_text}) Tj")
        self.y -= 18

    def add_section_header(self, text: str):
        self.check_page_break(40)
        safe_text = _escape_pdf_text(text)
        self.current_page_commands.append(f"0 -24 Td /F1 13 Tf ({safe_text}) Tj")
        self.y -= 24

    def add_key_value(self, key: str, value: str):
        self.check_page_break(18)
        safe_k = _escape_pdf_text(key)
        safe_v = _escape_pdf_text(value)
        self.current_page_commands.append(f"0 -16 Td /F1 10 Tf ({safe_k}: ) Tj /F2 10 Tf ({safe_v}) Tj")
        self.y -= 16

    def add_bullet(self, text: str):
        self.check_page_break(16)
        safe_text = _escape_pdf_text(text)
        # Truncate overly long text for single line
        if len(safe_text) > 85:
            safe_text = safe_text[:82] + "..."
        self.current_page_commands.append(f"0 -14 Td /F2 9 Tf (- {safe_text}) Tj")
        self.y -= 14

    def check_page_break(self, required_space: int = 20):
        if self.y - required_space < 60:
            self.current_page_commands.append("ET")
            self._start_new_page()

    def build_pdf(self) -> bytes:
        if self.current_page_commands:
            self.current_page_commands.append("ET")
            self.pages.append("\n".join(self.current_page_commands))

        total_pages = len(self.pages)
        if total_pages == 0:
            self._start_new_page()
            self.current_page_commands.append("ET")
            self.pages.append("\n".join(self.current_page_commands))
            total_pages = 1

        body_objects = []
        # obj 1: Catalog
        body_objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

        # obj 2: Pages container
        kids_refs = " ".join([f"{3 + i} 0 R" for i in range(total_pages)])
        body_objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_refs}] /Count {total_pages} >>\nendobj\n".encode("ascii"))

        # Objects 3 to (3 + total_pages - 1): Page objects
        # Next objects will be content streams, then fonts
        font_bold_id = 3 + (total_pages * 2)
        font_regular_id = font_bold_id + 1

        for i in range(total_pages):
            content_id = 3 + total_pages + i
            page_dict = (
                f"{3 + i} 0 obj\n"
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.page_width} {self.page_height}] "
                f"/Contents {content_id} 0 R /Resources << /Font << /F1 {font_bold_id} 0 R /F2 {font_regular_id} 0 R >> >> >>\n"
                f"endobj\n"
            )
            body_objects.append(page_dict.encode("ascii"))

        # Content stream objects
        for i, page_cmds in enumerate(self.pages):
            stream_bytes = page_cmds.encode("latin-1", "replace")
            content_obj = (
                f"{3 + total_pages + i} 0 obj\n"
                f"<< /Length {len(stream_bytes)} >>\n"
                f"stream\n"
            ).encode("ascii") + stream_bytes + b"\nendstream\nendobj\n"
            body_objects.append(content_obj)

        # Font F1 (Helvetica-Bold)
        body_objects.append(f"{font_bold_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n".encode("ascii"))
        # Font F2 (Helvetica)
        body_objects.append(f"{font_regular_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode("ascii"))

        # Assembly
        header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
        output = bytearray(header)
        offsets = []

        for obj in body_objects:
            offsets.append(len(output))
            output.extend(obj)

        xref_offset = len(output)
        total_objects = len(body_objects) + 1
        xref_entries = [f"xref\n0 {total_objects}\n0000000000 65535 f \n".encode("ascii")]
        for off in offsets:
            xref_entries.append(f"{off:010d} 00000 n \n".encode("ascii"))
        output.extend(b"".join(xref_entries))

        trailer = (
            f"trailer\n<< /Size {total_objects} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
        output.extend(trailer)

        return bytes(output)


def generate_analysis_pdf(analysis_record) -> bytes:
    """
    Generates a professional audit PDF report for an Analysis database record.
    """
    quality = analysis_record.quality_result or {}
    security = analysis_record.security_result or {}
    debt = quality.get("technical_debt", {})
    duplicate = quality.get("duplicate_detection", {})
    ai_review = quality.get("ai_review", {})

    pdf = SimplePDFReport("AI Code Quality & Security Audit Report")
    pdf.add_title("AI Code Quality & Security Audit Report")
    pdf.add_subtitle(f"Report ID: #{analysis_record.id} | Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    pdf.add_subtitle("Platform: AI Code Intelligence & Technical Debt Analyzer")

    # 1. Executive Summary
    pdf.add_section_header("1. Executive Quality & Debt Summary")
    pdf.add_key_value("Technical Debt Score", f"{debt.get('technical_debt_score', 'N/A')}/100")
    pdf.add_key_value("Quality Rating", str(debt.get("quality_rating", "N/A")))
    pdf.add_key_value("Maintainability Index", f"{quality.get('maintainability_index', 'N/A')}/100")
    pdf.add_key_value("Lines of Code", str(quality.get("total_lines", 0)))
    pdf.add_key_value("Functions / Classes", f"{quality.get('total_functions', 0)} / {quality.get('total_classes', 0)}")

    # 2. Security Findings
    pdf.add_section_header("2. Security Vulnerability Assessment (Bandit SAST)")
    sec_issues = security.get("security_issues", [])
    pdf.add_key_value("Total Security Issues", str(len(sec_issues)))
    if sec_issues:
        for issue in sec_issues[:8]:
            sev = issue.get("severity", "MEDIUM")
            desc = issue.get("issue_text") or issue.get("details", "Potential vulnerability")
            line = issue.get("line_number", "N/A")
            pdf.add_bullet(f"[{sev}] Line {line}: {desc}")
    else:
        pdf.add_bullet("Clean scan: Zero potential security vulnerabilities detected.")

    # 3. Duplicate Function Detection
    pdf.add_section_header("3. Code Duplication Analysis (AST)")
    total_dup_groups = duplicate.get("total_duplicate_groups", 0)
    pdf.add_key_value("Total Duplicate Groups", str(total_dup_groups))
    pdf.add_key_value("Duplicate Functions Count", str(duplicate.get("duplicate_functions_count", 0)))
    if total_dup_groups > 0:
        for idx, group in enumerate(duplicate.get("duplicate_groups", [])[:4]):
            funcs = ", ".join([f["function_name"] for f in group.get("functions", [])])
            pdf.add_bullet(f"Group {idx+1}: {funcs}")
    else:
        pdf.add_bullet("No structurally duplicate function implementations found.")

    # 4. AI Code Review & Optimization Summary
    if ai_review and ai_review.get("status") == "success":
        pdf.add_section_header("4. AI-Powered Code Review & Architecture Guidance")
        pdf.add_key_value("AI Engine", str(ai_review.get("engine", "AI Code Engine")))
        complexity = ai_review.get("complexity_analysis", {})
        if complexity:
            pdf.add_key_value("Estimated Time Complexity", str(complexity.get("time_complexity", "N/A")))
            pdf.add_key_value("Estimated Space Complexity", str(complexity.get("space_complexity", "N/A")))

        suggestions = ai_review.get("suggestions", [])
        pdf.add_key_value("Actionable Optimizations", str(len(suggestions)))
        for s in suggestions[:6]:
            pdf.add_bullet(f"[{s.get('severity', 'LOW')}] Line {s.get('line', '?')}: {s.get('issue')} -> {s.get('recommendation')}")

    # 5. Technical Debt Recommendations
    recommendations = debt.get("recommendations", [])
    if recommendations:
        pdf.add_section_header("5. Remediation Recommendations")
        for rec in recommendations[:5]:
            pdf.add_bullet(str(rec))

    return pdf.build_pdf()

