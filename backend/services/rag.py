"""
RAG (Retrieval Augmented Generation) service for VoiceRAG
Handles vector database operations with ChromaDB
Uses TF-IDF and Word2Vec for embeddings
"""
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from sklearn.feature_extraction.text import TfidfVectorizer
from gensim.models import Word2Vec
import numpy as np
import os
import pickle
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Configuration
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
MODELS_PATH = Path(os.getenv("MODELS_PATH", "./models"))
MODELS_PATH.mkdir(exist_ok=True)


class RAGService:
    """
    Vector database service for storing and retrieving document embeddings
    Uses TF-IDF and Word2Vec for hybrid embeddings
    """

    def __init__(self, collection_name: str = "voicerag_collection"):
        """
        Initialize RAG service with TF-IDF and Word2Vec

        Args:
            collection_name: Name of ChromaDB collection
        """
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=CHROMA_PATH,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Initialize TF-IDF vectorizer
        self.tfidf = TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.95,
            stop_words='english'
        )

        # Word2Vec model (will be trained when documents are added)
        self.word2vec = None
        self.embedding_dim = 100  # Word2Vec embedding dimension
        self.corpus_documents = []  # Store documents for training

        # Paths for saving models
        self.tfidf_path = MODELS_PATH / "tfidf_model.pkl"
        self.word2vec_path = MODELS_PATH / "word2vec_model.pkl"
        self.corpus_path = MODELS_PATH / "corpus_documents.pkl"

        # Load existing models if available
        self._load_models()

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "VoiceRAG document embeddings with TF-IDF and Word2Vec"}
        )

        print(f"[RAG] Initialized with TF-IDF and Word2Vec (dim={self.embedding_dim})")

    def _load_models(self):
        """Load saved TF-IDF and Word2Vec models if they exist"""
        try:
            if self.tfidf_path.exists():
                with open(self.tfidf_path, 'rb') as f:
                    self.tfidf = pickle.load(f)
                print("[RAG] Loaded TF-IDF model from disk")

            if self.word2vec_path.exists():
                with open(self.word2vec_path, 'rb') as f:
                    self.word2vec = pickle.load(f)
                print("[RAG] Loaded Word2Vec model from disk")

            if self.corpus_path.exists():
                with open(self.corpus_path, 'rb') as f:
                    self.corpus_documents = pickle.load(f)
                print(f"[RAG] Loaded corpus with {len(self.corpus_documents)} documents")
        except Exception as e:
            print(f"[RAG] Could not load models: {e}")

    def _save_models(self):
        """Save TF-IDF and Word2Vec models to disk"""
        try:
            with open(self.tfidf_path, 'wb') as f:
                pickle.dump(self.tfidf, f)

            if self.word2vec:
                with open(self.word2vec_path, 'wb') as f:
                    pickle.dump(self.word2vec, f)

            with open(self.corpus_path, 'wb') as f:
                pickle.dump(self.corpus_documents, f)

            print("[RAG] Saved models to disk")
        except Exception as e:
            print(f"[RAG] Could not save models: {e}")

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization: lowercase and split"""
        return text.lower().split()

    def _train_models(self, documents: List[str]):
        """Train or update TF-IDF and Word2Vec models"""
        # Add new documents to corpus
        self.corpus_documents.extend(documents)

        # Train/update TF-IDF
        try:
            self.tfidf.fit(self.corpus_documents)
            print(f"[RAG] Trained TF-IDF on {len(self.corpus_documents)} documents")
        except Exception as e:
            print(f"[RAG] TF-IDF training error: {e}")

        # Train/update Word2Vec
        tokenized_docs = [self._tokenize(doc) for doc in self.corpus_documents]

        if self.word2vec is None:
            # Train new Word2Vec model
            self.word2vec = Word2Vec(
                sentences=tokenized_docs,
                vector_size=self.embedding_dim,
                window=5,
                min_count=1,
                workers=4,
                epochs=10
            )
            print(f"[RAG] Trained new Word2Vec model (dim={self.embedding_dim})")
        else:
            # Update existing model with new documents
            self.word2vec.build_vocab(tokenized_docs, update=True)
            self.word2vec.train(
                tokenized_docs,
                total_examples=len(tokenized_docs),
                epochs=5
            )
            print(f"[RAG] Updated Word2Vec model with {len(documents)} new documents")

        # Save models
        self._save_models()

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate hybrid embeddings using TF-IDF and Word2Vec

        Args:
            texts: List of text strings

        Returns:
            List of embedding vectors (Word2Vec weighted by TF-IDF)
        """
        if not self.word2vec:
            # If models not trained yet, return zero vectors
            print("[RAG] Warning: Models not trained yet. Returning zero vectors.")
            return [[0.0] * self.embedding_dim for _ in texts]

        embeddings = []

        # Get TF-IDF matrix
        try:
            tfidf_matrix = self.tfidf.transform(texts)
            feature_names = self.tfidf.get_feature_names_out()
        except Exception as e:
            print(f"[RAG] TF-IDF transform error: {e}")
            return [[0.0] * self.embedding_dim for _ in texts]

        # Generate embeddings for each text
        for i, text in enumerate(texts):
            # Tokenize text
            tokens = self._tokenize(text)

            # Get Word2Vec vectors for tokens that exist in vocabulary
            word_vectors = []
            word_weights = []

            for token in tokens:
                if token in self.word2vec.wv:
                    # Get word vector
                    word_vector = self.word2vec.wv[token]

                    # Get TF-IDF weight for this token
                    if token in feature_names:
                        token_idx = np.where(feature_names == token)[0]
                        if len(token_idx) > 0:
                            weight = tfidf_matrix[i, token_idx[0]]
                        else:
                            weight = 1.0
                    else:
                        weight = 1.0

                    word_vectors.append(word_vector)
                    word_weights.append(weight)

            # Create document embedding as weighted average
            if word_vectors:
                word_vectors = np.array(word_vectors)
                word_weights = np.array(word_weights).reshape(-1, 1)

                # Weighted average
                doc_embedding = np.sum(word_vectors * word_weights, axis=0) / (np.sum(word_weights) + 1e-10)
            else:
                # No valid words found, use zero vector
                doc_embedding = np.zeros(self.embedding_dim)

            embeddings.append(doc_embedding.tolist())

        return embeddings

    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict],
        ids: List[str]
    ) -> None:
        """
        Add documents to vector database

        Args:
            documents: List of text chunks
            metadatas: List of metadata dicts (must include user_id or organization_id)
            ids: List of unique IDs for each chunk

        Example:
            rag.add_documents(
                documents=["chunk1 text", "chunk2 text"],
                metadatas=[
                    {"user_id": "user_123", "file_id": "file_abc", "page": 1},
                    {"user_id": "user_123", "file_id": "file_abc", "page": 2}
                ],
                ids=["file_abc_chunk_0", "file_abc_chunk_1"]
            )
        """
        # Train/update models with new documents
        self._train_models(documents)

        # Generate embeddings
        embeddings = self.generate_embeddings(documents)

        # Add to collection
        self.collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )

    def query(
        self,
        query_text: str,
        filter_dict: Dict,
        n_results: int = 4
    ) -> Dict:
        """
        Query vector database with text

        Args:
            query_text: Query string
            filter_dict: Filter criteria (MUST include user_id or organization_id)
            n_results: Number of results to return

        Returns:
            Dict containing documents, metadatas, distances

        Example:
            # Individual user query
            results = rag.query(
                query_text="What is the revenue?",
                filter_dict={"user_id": "user_123"},
                n_results=4
            )

            # Organization query
            results = rag.query(
                query_text="How many orders?",
                filter_dict={"organization_id": "org_xyz"},
                n_results=4
            )
        """
        # Generate query embedding
        query_embedding = self.generate_embeddings([query_text])[0]

        # Query collection with filter
        results = self.collection.query(
            query_embeddings=[query_embedding],
            where=filter_dict,
            n_results=n_results
        )

        return {
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
            "distances": results["distances"][0] if results["distances"] else []
        }

    def delete_by_filter(self, filter_dict: Dict) -> None:
        """
        Delete documents by filter

        Args:
            filter_dict: Filter criteria

        Example:
            # Delete all documents for a file
            rag.delete_by_filter({"file_id": "file_abc"})

            # Delete all documents for a user
            rag.delete_by_filter({"user_id": "user_123"})
        """
        try:
            self.collection.delete(where=filter_dict)
        except Exception as e:
            print(f"Warning: Error deleting documents: {str(e)}")

    def get_collection_count(self) -> int:
        """
        Get total number of documents in collection

        Returns:
            Number of documents
        """
        return self.collection.count()

    def build_context(self, query_results: Dict) -> str:
        """
        Build context string from query results

        Args:
            query_results: Results from query()

        Returns:
            Formatted context string
        """
        documents = query_results.get("documents", [])

        if not documents:
            return "No relevant context found."

        context_parts = []
        for i, doc in enumerate(documents, 1):
            context_parts.append(f"[Context {i}]\n{doc}\n")

        return "\n".join(context_parts)

    def extract_sources(self, query_results: Dict) -> List[str]:
        """
        Extract source information from query results

        Args:
            query_results: Results from query()

        Returns:
            List of source strings
        """
        metadatas = query_results.get("metadatas", [])
        sources = []

        for metadata in metadatas:
            if "page" in metadata:
                sources.append(f"Page {metadata['page']}")
            elif "table" in metadata:
                sources.append(f"Table: {metadata['table']}")
            elif "source" in metadata:
                sources.append(metadata["source"])

        # Remove duplicates while preserving order
        seen = set()
        unique_sources = []
        for source in sources:
            if source not in seen:
                seen.add(source)
                unique_sources.append(source)

        return unique_sources


# Global instance
rag_service = RAGService()
