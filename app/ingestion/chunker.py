import sys
import json
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from loader import load_documents


CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

OUTPUT_FOLDER = Path("data/processed_documents")


def create_chunks(text):

    chunks = []

    start = 0

    while start < len(text):

        end = start + CHUNK_SIZE

        chunk = text[start:end]
        chunks.append(chunk)

        start = end - CHUNK_OVERLAP

    return chunks


def create_document_chunks(document):

    chunks = create_chunks(document["text"])

    document_chunks = []

    for number, chunk in enumerate(chunks, start=1):

        chunk_data = {
            "document": document["document"],
            "category": document["category"],
            "chunk_number": number,
            "text": chunk
        }

        # Preserve page number for PDF documents
        if "page_number" in document:
            chunk_data["page_number"] = document["page_number"]

        document_chunks.append(chunk_data)

    return document_chunks


if __name__ == "__main__":

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    documents = load_documents()

    all_chunks = []
    chunk_id = 1

    for document in documents:

        chunks = create_document_chunks(document)

        for chunk in chunks:

            chunk["chunk_id"] = chunk_id

            all_chunks.append(chunk)

            chunk_id += 1

    output_file = OUTPUT_FOLDER / "chunks.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            all_chunks,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Documents processed: {len(documents)}")
    print(f"Total chunks created: {len(all_chunks)}")
    print(f"Saved to: {output_file}")
