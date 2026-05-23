import chromadb 
from sentence_transformers import SentenceTransformer 

CHROMA_PATH = "chroma_db"
COLLECTION_NAME = "documents"

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(name=COLLECTION_NAME)

embedding_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def save_chunks_to_chroma(filename: str, chunks: list):
    texts = [chunk["text"] for chunk in chunks]

    if not texts:
        return 0

    embeddings = embedding_model.encode(texts).tolist()

    ids = [
        f"{filename}_page_{chunk['page']}_chunk_{chunk['chunk_index']}"
        for chunk in chunks
    ]

    metadatas = [
        {
            "filename": filename,
            "page": chunk["page"],
            "chunk_index": chunk["chunk_index"]
        }
        for chunk in chunks
    ]

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


def search_similar_chunks(query: str, top_k: int = 3):
    query_embedding = embedding_model.encode([query]).tolist()[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    return results

def delete_document_from_chroma(filename: str):
    results = collection.get(
        where={"filename": filename}
    )
    ids = results.get("ids", [])
    if ids:
        collection.delete(ids=ids)
    return len(ids)