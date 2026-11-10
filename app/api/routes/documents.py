from fastapi import APIRouter, UploadFile, File, Form
from pathlib import Path

from app.ingestion.loader import load_documents
from app.ingestion.chunker import create_document_chunks
from app.embeddings.embed_documents import embed_and_store_chunks
from app.retrieval.vector_store import collection


router = APIRouter()


UPLOAD_DIR = Path("data/raw_documents")


@router.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...)
):

    # 1. Create category folder
    category_dir = UPLOAD_DIR / category
    category_dir.mkdir(parents=True, exist_ok=True)

    # 2. Check whether the document already exists in ChromaDB
    existing = collection.get(
        where={
            "$and": [
                {"document": file.filename},
                {"category": category}
            ]
        }
    )

    if existing["ids"]:
        return {
            "filename": file.filename,
            "category": category,
            "message": "Document already exists",
            "chunks_created": 0,
            "chunks_stored": len(existing["ids"])
        }

    # 3. Save uploaded document
    file_path = category_dir / file.filename

    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())

    # 4. Load documents
    documents = load_documents()

    # 5. Find ALL pages/records belonging to the uploaded document
    uploaded_documents = []

    for document in documents:

        if (
            document["document"] == file.filename
            and document["category"] == category
        ):
            uploaded_documents.append(document)

    if not uploaded_documents:
        return {
            "message": "Document saved but processing failed"
        }

    # 6. Create chunks for ALL pages/records
    all_chunks = []

    for document in uploaded_documents:

        chunks = create_document_chunks(document)

        all_chunks.extend(chunks)

    # 7. Create embeddings and store all chunks
    stored_chunks = embed_and_store_chunks(all_chunks)

    return {
        "filename": file.filename,
        "category": category,
        "message": "Document uploaded and processed successfully",
        "chunks_created": len(all_chunks),
        "chunks_stored": stored_chunks,
        "pages_processed": len(uploaded_documents),
        "path": str(file_path)
    }
