
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import json

from app.embeddings.bge_embedding import create_embedding
from app.retrieval.vector_store import add_documents


CHUNKS_FILE = "data/processed_documents/chunks.json"


def embed_and_store_chunks(chunks):

    texts = [chunk["text"] for chunk in chunks]

    embeddings = [
        create_embedding(text)
        for text in texts
    ]

    ids = []

    for chunk in chunks:

        if "page_number" in chunk:

            chunk_id = (
                f"{chunk['category']}_"
                f"{chunk['document']}_"
                f"page{chunk['page_number']}_"
                f"chunk{chunk['chunk_number']}"
            )

        else:

            chunk_id = (
                f"{chunk['category']}_"
                f"{chunk['document']}_"
                f"chunk{chunk['chunk_number']}"
            )

        ids.append(chunk_id)


    metadatas = []

    for chunk in chunks:

        metadata = {
            "document": chunk["document"],
            "category": chunk["category"],
            "chunk_number": chunk["chunk_number"]
        }

        # Preserve page number for PDF documents
        if "page_number" in chunk:
            metadata["page_number"] = chunk["page_number"]

        metadatas.append(metadata)

    add_documents(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


if __name__ == "__main__":

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    print(f"Chunks loaded: {len(chunks)}")

    count = embed_and_store_chunks(chunks)

    print(f"Embeddings created: {count}")
    print(
        f"Embedding dimensions: "
        f"{len(create_embedding(chunks[0]['text']))}"
    )

    print("Embeddings stored in ChromaDB successfully")
