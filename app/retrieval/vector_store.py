
import chromadb


CHROMA_PATH = "vector_db"

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = client.get_or_create_collection(
    name="enterprise_policies"
)


def add_documents(ids, documents, embeddings, metadatas):
    """
    Insert new document chunks or update existing chunks
    when their IDs already exist in ChromaDB.
    """

    if not ids:
        return

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )
