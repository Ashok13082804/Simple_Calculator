"""
RAG Engine — ChromaDB + Sentence Transformers (offline)
Retrieves relevant formulas/concepts from local vector database.
"""

import os
import json
import logging

logger = logging.getLogger(__name__)

# Lazy imports — gracefully degrade if not installed
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning('[RAG] chromadb not installed. RAG search will use keyword fallback.')

try:
    # Suppress Hugging Face unauthenticated request warnings
    from huggingface_hub.utils import logging as hf_logging
    hf_logging.set_verbosity_error()
except ImportError:
    pass

try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False
    logger.warning('[RAG] sentence-transformers not installed. Using keyword search.')


CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(__file__), '..', 'chroma_db')
COLLECTION_NAME = 'smart_calculator_knowledge'


class RAGEngine:
    def __init__(self):
        self._collection = None
        self._model = None
        self._initialized = False
        self._init()

    def _init(self):
        """Initialize ChromaDB and SentenceTransformer"""
        if not CHROMA_AVAILABLE or not ST_AVAILABLE:
            logger.info('[RAG] Running in keyword-fallback mode.')
            return
        try:
            os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
            client = chromadb.PersistentClient(
                path=CHROMA_PERSIST_DIR,
                settings=Settings(anonymized_telemetry=False)
            )
            self._collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={'hnsw:space': 'cosine'}
            )
            # Load embedding model (all-MiniLM-L6-v2 is small ~80MB)
            self._model = SentenceTransformer('all-MiniLM-L6-v2')
            self._initialized = True
            logger.info('[RAG] ChromaDB + SentenceTransformer initialized.')
        except Exception as e:
            logger.error(f'[RAG] Initialization error: {e}')

    def is_ready(self) -> bool:
        return self._initialized and self._collection is not None

    def add_documents(self, documents: list, ids: list, metadatas: list = None):
        """Embed and store documents in ChromaDB"""
        if not self.is_ready():
            return
        try:
            embeddings = self._model.encode(documents, show_progress_bar=False).tolist()
            self._collection.upsert(
                documents=documents,
                embeddings=embeddings,
                ids=ids,
                metadatas=metadatas or [{}] * len(documents)
            )
        except Exception as e:
            logger.error(f'[RAG] Add documents error: {e}')

    def search(self, query: str, n_results: int = 5) -> dict:
        """Semantic search in vector DB, fallback to keyword search"""
        if self.is_ready():
            return self._vector_search(query, n_results)
        return self._keyword_search(query, n_results)

    def _vector_search(self, query: str, n_results: int) -> dict:
        """ChromaDB cosine similarity search"""
        try:
            query_emb = self._model.encode([query]).tolist()
            results = self._collection.query(
                query_embeddings=query_emb,
                n_results=min(n_results, max(1, self._collection.count()))
            )
            items = []
            for i, doc in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][i] if results.get('metadatas') else {}
                dist = results['distances'][0][i] if results.get('distances') else 1.0
                items.append({
                    'text': doc,
                    'metadata': meta,
                    'score': round(1 - dist, 4),  # cosine similarity
                    'id': results['ids'][0][i]
                })
            return {'success': True, 'results': items, 'source': 'vector_db', 'query': query}
        except Exception as e:
            logger.error(f'[RAG] Vector search error: {e}')
            return self._keyword_search(query, n_results)

    def _keyword_search(self, query: str, n_results: int) -> dict:
        """Fallback keyword search over built-in knowledge"""
        from backend.knowledge_base import INLINE_KNOWLEDGE
        query_low = query.lower()
        scored = []
        for item in INLINE_KNOWLEDGE:
            text = item.get('text', '').lower()
            tags = ' '.join(item.get('tags', [])).lower()
            # Simple TF-like score
            score = sum(1 for word in query_low.split() if word in text or word in tags)
            if score > 0:
                scored.append({**item, 'score': score / max(len(query_low.split()), 1)})
        scored.sort(key=lambda x: x['score'], reverse=True)
        return {
            'success': True,
            'results': scored[:n_results],
            'source': 'keyword_fallback',
            'query': query
        }

    def ask(self, question: str) -> dict:
        """RAG-powered Q&A: retrieve → augment → generate"""
        search_res = self.search(question, n_results=4)
        context_docs = [r['text'] for r in search_res.get('results', [])]
        context = '\n\n'.join(context_docs[:3]) if context_docs else ''

        # Build a structured response from retrieved context
        if context_docs:
            response = self._generate_answer(question, context)
        else:
            response = self._no_context_answer(question)

        return {
            'success': True,
            'answer': response,
            'context_used': context_docs,
            'sources': [r.get('metadata', {}).get('source', 'knowledge_base')
                        for r in search_res.get('results', [])],
            'retrieval_source': search_res.get('source', 'none')
        }

    def _generate_answer(self, question: str, context: str) -> str:
        """Generate answer using Ollama LLM or rule-based"""
        try:
            import requests
            from backend.ai_assistant import OLLAMA_URL, OLLAMA_MODEL
            r = requests.get(f'{OLLAMA_URL}/api/tags', timeout=2)
            if r.status_code == 200:
                prompt = (
                    f"You are a mathematical assistant. Use the following knowledge base excerpts "
                    f"to answer the user's question accurately and concisely.\n\n"
                    f"Knowledge Base:\n{context}\n\n"
                    f"Question: {question}\n\n"
                    f"Answer (step-by-step if needed, max 200 words):"
                )
                resp = requests.post(
                    f'{OLLAMA_URL}/api/generate',
                    json={'model': OLLAMA_MODEL, 'prompt': prompt, 'stream': False},
                    timeout=60
                )
                if resp.status_code == 200:
                    return resp.json().get('response', '')
        except Exception:
            pass

        # Rule-based answer from context
        return (
            f"Based on the knowledge base:\n\n"
            f"{context[:800]}\n\n"
            f"---\n*Retrieved from local mathematical knowledge base.*"
        )

    def _no_context_answer(self, question: str) -> str:
        return (
            f"I couldn't find specific information about *\"{question}\"* in the knowledge base.\n\n"
            f"**Suggestions:**\n"
            f"- Try rephrasing your question with specific math terms\n"
            f"- Use the Calculator tab to compute expressions directly\n"
            f"- Ask the AI Chat for formula explanations\n\n"
            f"*Tip: Install Ollama for more comprehensive AI answers.*"
        )

    def document_count(self) -> int:
        """Return number of documents in the vector DB"""
        if self.is_ready():
            try:
                return self._collection.count()
            except Exception:
                return 0
        return 0
