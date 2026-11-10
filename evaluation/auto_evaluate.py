import json
import re
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(r"D:\Enterprise_Policy_Intelligence")
JSON_FILE = ROOT / "evaluation_60_results.json"
POLICY_DIR = ROOT / "data" / "raw_documents"
OUTPUT = ROOT / "evaluation_60_auto_report.xlsx"

with JSON_FILE.open("r", encoding="utf-8-sig") as f:
    results = json.load(f)

policy_files = {}
for path in POLICY_DIR.rglob("*"):
    if path.is_file() and path.suffix.lower() == ".txt":
        try:
            policy_files[path.name.lower()] = (
                path.read_text(encoding="utf-8", errors="ignore").lower()
            )
        except OSError:
            pass

stopwords = set("""
the and for that with from this have must should may can are was were
into their they them then than when what which who how not only also
employees employee policy information according company provide required
requirements answer answers
""".split())

def words(text):
    return {
        w for w in re.findall(r"[a-zA-Z]{3,}", text.lower())
        if w not in stopwords
    }

def evaluate(item):
    answer = item.get("Answer", "") or ""
    sources = item.get("Sources", "") or ""
    question_id = item.get("TestID", "")
    lower_answer = answer.lower()

    if item.get("Error"):
        return "API error", "Yes", "Request error: " + item["Error"]

    if "information was not found in the provided policies" in lower_answer:
        return (
            "Abstention",
            "Review expected behavior",
            "Check whether the policies truly lack the requested information."
        )

    filenames = re.findall(r"([^;()]+\.txt)", sources, flags=re.I)
    source_texts = []
    matched_names = []

    for filename in filenames:
        filename = filename.strip()
        content = policy_files.get(Path(filename).name.lower())
        if content is not None:
            source_texts.append(content)
            matched_names.append(Path(filename).name)

    if not source_texts:
        return (
            "No source text matched",
            "Yes",
            "Could not match cited source filenames to policy files."
        )

    combined = " ".join(source_texts)
    answer_words = words(answer)
    source_words = words(combined)
    overlap = len(answer_words & source_words) / max(len(answer_words), 1)

    answer_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", answer))
    source_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", combined))
    unsupported_numbers = sorted(answer_numbers - source_numbers)

    if unsupported_numbers:
        status = "Potential numerical contradiction"
        risk = "High - verify"
        note = "Numbers in answer not found in cited policy text: " + ", ".join(unsupported_numbers)
    elif overlap >= 0.60:
        status = "Strong textual overlap"
        risk = "Still verify"
        note = f"Keyword overlap: {overlap:.0%}. This does not prove correctness."
    elif overlap >= 0.30:
        status = "Partial textual overlap"
        risk = "Review"
        note = f"Keyword overlap: {overlap:.0%}. Check relevance and missing details."
    else:
        status = "Weak textual overlap"
        risk = "High - review"
        note = f"Keyword overlap: {overlap:.0%}. Answer may be unsupported or paraphrased."

    if question_id in {"Q09", "Q10", "Q17", "Q19", "Q20", "Q24",
                        "Q26", "Q29", "Q30", "Q34", "Q43", "Q44",
                        "Q50", "Q51", "Q52", "Q53", "Q54"}:
        note += " Also flagged for manual review based on the initial batch inspection."

    return status, risk, note

wb = Workbook()
ws = wb.active
ws.title = "Automatic Evaluation"

headers = [
    "Test ID", "Category", "Question", "Actual RAG Answer",
    "Retrieved Sources", "API Error", "Automatic Text Check",
    "Review Priority", "Evaluation Notes", "Final Correctness (fill after review)"
]
ws.append(headers)

for item in results:
    status, risk, note = evaluate(item)
    ws.append([
        item.get("TestID", ""),
        item.get("Category", ""),
        item.get("Question", ""),
        item.get("Answer", ""),
        item.get("Sources", ""),
        item.get("Error", ""),
        status,
        risk,
        note,
        "Pending"
    ])

summary = wb.create_sheet("Summary")
summary.append(["Evaluation Summary", "Result"])
summary.append(["Questions in JSON", len(results)])
summary.append(["API errors", sum(1 for x in results if x.get("Error"))])
summary.append(["Policy text files found", len(policy_files)])
summary.append(["Report limitation",
                "Text overlap and number checks are screening signals, not definitive correctness scores."])
summary.append(["Next action",
                "Review flagged answers against the cited original policy documents before assigning final scores."])

header_fill = PatternFill("solid", fgColor="1F4E78")
for sheet in (ws, summary):
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

widths = [12, 16, 48, 72, 48, 22, 30, 22, 68, 28]
for i, width in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = width
for r in range(2, ws.max_row + 1):
    ws.row_dimensions[r].height = 70
    ws.cell(r, 10).fill = PatternFill("solid", fgColor="FFF2CC")

summary.column_dimensions["A"].width = 28
summary.column_dimensions["B"].width = 100

wb.save(OUTPUT)
print(f"Questions processed: {len(results)}")
print(f"Policy text files found: {len(policy_files)}")
print(f"Excel report created: {OUTPUT}")
