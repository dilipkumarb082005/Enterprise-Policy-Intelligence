
from sentence_transformers import CrossEncoder

MODEL_NAME = "BAAI/bge-reranker-base"

reranker = CrossEncoder(MODEL_NAME)


def rerank_documents(query, documents):
    """Rank retrieved document text by relevance to the query."""

    if not isinstance(query, str) or not query.strip():
        return []

    valid_documents = [
        (index, document)
        for index, document in enumerate(documents)
        if isinstance(document, str) and document.strip()
    ]

    if not valid_documents:
        return []

    pairs = [
        (query, document)
        for _, document in valid_documents
    ]

    scores = reranker.predict(pairs)

    ranked_documents = sorted(
        [
            (index, document, float(score))
            for (index, document), score in zip(valid_documents, scores)
        ],
        key=lambda item: item[2],
        reverse=True
    )

    print("\nRERANKER SCORES:")
    for index, document, score in ranked_documents:
        print(f"Index: {index} | Score: {score}")

    return ranked_documents
