import faiss
import pickle
import numpy as np

from sentence_transformers import SentenceTransformer


# Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")


# Load FAISS vector store
index = faiss.read_index("rag/vector.index")


# Load original text chunks
with open("rag/chunks.pkl", "rb") as file:
    chunks = pickle.load(file)


def search(query, top_k=3):

    # Convert user's question into an embedding
    query_embedding = model.encode([query])

    # Convert to float32
    query_embedding = np.array(query_embedding).astype("float32")

    # Search similar vectors
    distances, indices = index.search(query_embedding, top_k)

    results = []

    for i in indices[0]:

        if i != -1:
            results.append(chunks[i])

    return results


if __name__ == "__main__":

    question = input("Ask a question: ")

    results = search(question)

    print("\nRelevant information:\n")

    for result in results:
        print("Source:", result["filename"])
        print(result["content"])
        print("-" * 50)