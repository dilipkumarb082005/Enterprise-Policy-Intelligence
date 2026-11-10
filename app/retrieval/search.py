from app.embeddings.bge_embedding import create_embedding
from app.retrieval.vector_store import collection


def search_documents(query, top_k=15):
    query_embedding = create_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    return results
