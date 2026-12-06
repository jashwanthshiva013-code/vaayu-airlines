from document_loader import load_documents


def split_text(text, chunk_size=500, overlap=50):
    chunks = []

    start = 0

    while start < len(text):
        end = start + chunk_size

        chunk = text[start:end]

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def create_chunks():
    documents = load_documents()

    all_chunks = []

    for document in documents:
        chunks = split_text(document["content"])

        for chunk in chunks:
            all_chunks.append({
                "filename": document["filename"],
                "content": chunk
            })

    return all_chunks


if __name__ == "__main__":
    chunks = create_chunks()

    print("Total chunks:", len(chunks))

    for i, chunk in enumerate(chunks[:5]):
        print("\n--- Chunk", i + 1, "---")
        print("Source:", chunk["filename"])
        print(chunk["content"])