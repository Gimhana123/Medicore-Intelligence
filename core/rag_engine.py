import os
import chromadb
from chromadb.config import Settings
import google.generativeai as genai
from dotenv import load_dotenv
from typing import List, Dict

load_dotenv()

# Configure Gemini
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    # Fallback to manual check if load_dotenv didn't pick it up
    try:
        with open(".env", "r") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    api_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    except:
        pass

if not api_key:
    print("[RAG Warning] GEMINI_API_KEY not found. RAG functionality will be limited.")
else:
    genai.configure(api_key=api_key)

# ChromaDB Settings
CHROMA_PATH = "knowledge_base/chroma"
COLLECTION_NAME = "medicore_kb"
MODEL_NAME = "models/gemini-embedding-001"

# Initialize ChromaDB client
try:
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
except Exception as e:
    print(f"[RAG Error] ChromaDB Init Failed: {e}")
    chroma_client = None

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Simple sliding window chunking for text."""
    words = text.split()
    chunks = []
    if not words:
        return []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        if i + chunk_size >= len(words):
            break
    return chunks

def get_embeddings(texts: List[str]) -> List[List[float]]:
    """Fetch embeddings from Google Gemini API."""
    if not texts:
        return []
    try:
        result = genai.embed_content(
            model=MODEL_NAME,
            content=texts,
            task_type="retrieval_document"
        )
        return result['embedding']
    except Exception as e:
        print(f"[RAG Error] Embedding failed: {e}")
        return []

def build_index():
    """Build the vector index from documents in knowledge_base/."""
    if not chroma_client:
        return
    
    kb_dir = "knowledge_base"
    if not os.path.exists(kb_dir):
        os.makedirs(kb_dir)
        
    # Get or create collection
    collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)
    
    # Clear existing if needed (for demo/rebuild purposes)
    count = collection.count()
    if count > 0:
        print(f"[RAG] Clearing existing collection '{COLLECTION_NAME}' ({count} items)...")
        chroma_client.delete_collection(COLLECTION_NAME)
        collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)

    documents_to_add = []
    ids_to_add = []
    embeddings_to_add = []
    metadatas_to_add = []

    for filename in os.listdir(kb_dir):
        if filename.endswith(".md"):
            path = os.path.join(kb_dir, filename)
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
                chunks = chunk_text(content)
                if not chunks:
                    continue
                
                embeddings = get_embeddings(chunks)
                if not embeddings:
                    continue
                    
                for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                    doc_id = f"{filename}_{i}"
                    documents_to_add.append(chunk)
                    ids_to_add.append(doc_id)
                    embeddings_to_add.append(emb)
                    metadatas_to_add.append({"source": filename, "chunk_index": i})
    
    if documents_to_add:
        collection.add(
            ids=ids_to_add,
            embeddings=embeddings_to_add,
            documents=documents_to_add,
            metadatas=metadatas_to_add
        )
        print(f"[RAG] ChromaDB index built with {len(documents_to_add)} chunks.")
    else:
        print("[RAG] No documents found to index.")

def search(query: str, top_k: int = 3) -> List[Dict]:
    """Search for relevant chunks using ChromaDB."""
    if not chroma_client:
        return []
    
    kb_dir = "knowledge_base"
    collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)
    
    # 1. Automatic rebuild check (simpler: if collection is empty but files exist)
    if collection.count() == 0:
        for filename in os.listdir(kb_dir):
            if filename.endswith(".md"):
                print("[RAG] Collection empty but files found. Building index...")
                build_index()
                collection = chroma_client.get_collection(name=COLLECTION_NAME)
                break

    try:
        query_emb_result = genai.embed_content(
            model=MODEL_NAME,
            content=query,
            task_type="retrieval_query"
        )
        query_emb = query_emb_result['embedding']
    except Exception as e:
        print(f"[RAG Search Error] Embedding query failed: {e}")
        return []
    
    # 2. Query ChromaDB
    try:
        results = collection.query(
            query_embeddings=[query_emb],
            n_results=top_k
        )
        
        # 3. Format result to provide consistent interface
        formatted_results = []
        if results["documents"]:
            for i in range(len(results["documents"][0])):
                formatted_results.append({
                    "content": results["documents"][0][i],
                    "score": 1.0 - results["distances"][0][i], # Chroma uses distances (lower is better)
                    "source": results["metadatas"][0][i]["source"]
                })
        return formatted_results
    except Exception as e:
        print(f"[RAG Search Error] ChromaDB query failed: {e}")
        return []

if __name__ == "__main__":
    # Test build
    build_index()
    # Test search
    res = search("What are the visiting hours?")
    for r in res:
        print(f"[{r['score']:.4f}] {r['content'][:100]}...")
