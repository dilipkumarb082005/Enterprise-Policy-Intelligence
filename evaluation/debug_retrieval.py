
from app.retrieval.search import search_documents
from app.retrieval.reranker import rerank_documents

question = "What are the requirements for taking leave while working remotely?"

results = search_documents(question, top_k=8)
documents = results["documents"][0]
metadatas = results["metadatas"][0]

ranked_documents = rerank_documents(question, documents)

selected = []
seen_documents = set()

for index, document, score in ranked_documents:
    source_name = metadatas[index].get("document", "unknown")

    if source_name not in seen_documents:
        selected.append((index, document, score))
        seen_documents.add(source_name)

    if len(selected) == 3:
        break

if len(selected) < 3:
    for index, document, score in ranked_documents:
        if all(index != item[0] for item in selected):
            selected.append((index, document, score))

        if len(selected) == 3:
            break

for index, document, score in selected:
    print("\n" + "=" * 60)
    print("Score:", round(score, 4))
    print("Document:", metadatas[index].get("document"))
    print("Chunk:", metadatas[index].get("chunk_number"))
    print("Text:\n", document)
