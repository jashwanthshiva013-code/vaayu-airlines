import faiss
import pickle
import numpy as np

from embeddings import create_embeddings


def create_vector_store():

    # Create embeddings
    chunks, embeddings = create_embeddings()

    # Convert embeddings to NumPy float32
    embeddings = np.array(embeddings).astype("float32")

    # Create FAISS index
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(dimension)

    # Add embeddings to the index
    index.add(embeddings)

    # Save FAISS index
    faiss.write_index(index, "rag/vector.index")

    # Save chunks
    with open("rag/chunks.pkl", "wb") as file:
        pickle.dump(chunks, file)

    print("Vector store created successfully!")
    print("Total vectors:", index.ntotal)
    print("Vector dimension:", dimension)


if __name__ == "__main__":
    create_vector_store()