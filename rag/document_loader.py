import os


DATA_FOLDER = "data"


def load_documents():
    documents = []

    for filename in os.listdir(DATA_FOLDER):
        if filename.endswith(".txt"):
            file_path = os.path.join(DATA_FOLDER, filename)

            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            documents.append({
                "filename": filename,
                "content": content
            })

    return documents


if __name__ == "__main__":
    documents = load_documents()

    print("Documents loaded:", len(documents))

    for document in documents:
        print("\n---", document["filename"], "---")
        print(document["content"][:200])