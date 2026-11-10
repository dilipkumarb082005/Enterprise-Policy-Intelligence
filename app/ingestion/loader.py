from pathlib import Path

from app.ingestion.extractor import extract_text_from_pdf


RAW_DOCUMENTS = Path("data/raw_documents")


def load_documents():

    documents = []

    # Load TXT documents
    for file_path in RAW_DOCUMENTS.rglob("*.txt"):

        with open(file_path, "r", encoding="utf-8") as file:
            text = file.read()

        category = file_path.parent.name

        documents.append({
            "document": file_path.name,
            "category": category,
            "text": text
        })

    # Load PDF documents
    for file_path in RAW_DOCUMENTS.rglob("*.pdf"):

        pages = extract_text_from_pdf(file_path)

        category = file_path.parent.name

        for page in pages:

            documents.append({
                "document": file_path.name,
                "category": category,
                "page_number": page["page_number"],
                "text": page["text"]
            })

    return documents