"""
Comprehensive Test Suite for VoiceRAG System
Tests RAG functionality, file processing, and data isolation
"""
import sys
import os
from pathlib import Path

# Fix Windows encoding issues
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from services.rag import rag_service
from services.file_processor import file_processor
from services.llm import llm_service
import uuid
from typing import List, Dict


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}\n")


def print_success(text: str):
    """Print success message"""
    print(f"{Colors.GREEN}[OK] {text}{Colors.END}")


def print_error(text: str):
    """Print error message"""
    print(f"{Colors.RED}[FAIL] {text}{Colors.END}")


def print_info(text: str):
    """Print info message"""
    print(f"{Colors.YELLOW}[INFO] {text}{Colors.END}")


def test_rag_embeddings():
    """Test 1: RAG Embedding Generation"""
    print_header("TEST 1: RAG Embedding Generation")

    try:
        # Test texts
        test_texts = [
            "The quick brown fox jumps over the lazy dog",
            "Machine learning is a subset of artificial intelligence",
            "Python is a popular programming language"
        ]

        print_info(f"Generating embeddings for {len(test_texts)} texts...")

        # Generate embeddings
        embeddings = rag_service.generate_embeddings(test_texts)

        # Verify embeddings
        assert len(embeddings) == len(test_texts), "Embedding count mismatch"
        assert len(embeddings[0]) == 384, "Embedding dimension should be 384"
        assert all(isinstance(emb, list) for emb in embeddings), "Embeddings should be lists"

        print_success(f"Successfully generated {len(embeddings)} embeddings")
        print_success(f"Each embedding has {len(embeddings[0])} dimensions")
        print_success("All embeddings are valid numeric vectors")

        return True
    except Exception as e:
        print_error(f"Embedding generation failed: {str(e)}")
        return False


def test_rag_add_and_query():
    """Test 2: RAG Add Documents and Query"""
    print_header("TEST 2: RAG Add Documents and Query")

    try:
        # Create test user
        test_user_id = str(uuid.uuid4())
        file_id = str(uuid.uuid4())

        print_info(f"Test User ID: {test_user_id}")

        # Test documents
        documents = [
            "The revenue for Q3 2024 was $5.2 million dollars.",
            "The company expanded into three new markets: Europe, Asia, and South America.",
            "Customer satisfaction scores increased by 15% this quarter.",
            "The new product launch exceeded expectations with 10,000 units sold."
        ]

        # Metadata for each document
        metadatas = [
            {
                "user_id": test_user_id,
                "file_id": file_id,
                "account_type": "individual",
                "chunk_index": i,
                "source": "test_document.pdf"
            }
            for i in range(len(documents))
        ]

        # Document IDs
        ids = [f"{file_id}_chunk_{i}" for i in range(len(documents))]

        print_info(f"Adding {len(documents)} documents to vector database...")

        # Add documents
        rag_service.add_documents(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )

        print_success(f"Successfully added {len(documents)} documents")

        # Query the database
        print_info("Querying: 'What was the revenue?'")

        query_results = rag_service.query(
            query_text="What was the revenue?",
            filter_dict={"user_id": test_user_id},
            n_results=2
        )

        # Verify results
        assert len(query_results["documents"]) > 0, "No results returned"
        assert "5.2 million" in query_results["documents"][0], "Revenue not in top result"

        print_success(f"Retrieved {len(query_results['documents'])} relevant chunks")
        print_success(f"Top result: {query_results['documents'][0][:80]}...")

        # Test data isolation
        print_info("Testing data isolation with different user ID...")

        different_user_id = str(uuid.uuid4())
        isolated_results = rag_service.query(
            query_text="What was the revenue?",
            filter_dict={"user_id": different_user_id},
            n_results=2
        )

        assert len(isolated_results["documents"]) == 0, "Data isolation failed!"
        print_success("Data isolation working correctly - no cross-user data leakage")

        # Clean up
        print_info("Cleaning up test data...")
        rag_service.delete_by_filter({"file_id": file_id})
        print_success("Test data cleaned up")

        return True
    except Exception as e:
        print_error(f"RAG add/query test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_file_processor():
    """Test 3: File Processing (Text Chunking)"""
    print_header("TEST 3: File Processing and Chunking")

    try:
        # Test text
        sample_text = """
        VoiceRAG is a voice-powered RAG platform. It allows users to upload documents
        and chat with them using natural voice. The system uses ChromaDB for vector storage,
        sentence-transformers for embeddings, and Together AI for LLM responses.

        The platform supports two modes: File Chat Mode for individual users and Company Mode
        for organizations to connect their databases. All data is isolated by user_id or
        organization_id to ensure security.
        """ * 10  # Repeat to create enough text for multiple chunks

        print_info(f"Processing text ({len(sample_text)} characters)...")

        # Create chunks
        chunks = file_processor.chunk_text(sample_text)

        # Verify chunks
        assert len(chunks) > 0, "No chunks created"
        assert all(isinstance(chunk, str) for chunk in chunks), "Invalid chunk type"

        print_success(f"Successfully created {len(chunks)} text chunks")
        print_success(f"First chunk: {chunks[0][:100]}...")
        print_success(f"Average chunk size: {sum(len(c) for c in chunks) // len(chunks)} characters")

        return True
    except Exception as e:
        print_error(f"File processing test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_context_building():
    """Test 4: Context Building from Query Results"""
    print_header("TEST 4: Context Building")

    try:
        # Simulate query results
        mock_results = {
            "documents": [
                "The company's Q3 revenue was $5.2 million.",
                "Customer satisfaction increased by 15% this quarter.",
                "We expanded into three new international markets."
            ],
            "metadatas": [
                {"source": "financial_report.pdf", "page": 3},
                {"source": "customer_survey.pdf", "page": 1},
                {"source": "expansion_plan.pdf", "page": 5}
            ],
            "distances": [0.2, 0.3, 0.4]
        }

        print_info("Building context from query results...")

        # Build context
        context = rag_service.build_context(mock_results)

        # Verify context
        assert len(context) > 0, "Empty context"
        assert "5.2 million" in context, "Context missing key information"
        assert "[Context 1]" in context, "Context formatting incorrect"

        print_success("Successfully built context string")
        print_success(f"Context length: {len(context)} characters")
        print_success(f"Context preview: {context[:150]}...")

        # Extract sources
        print_info("Extracting sources...")
        sources = rag_service.extract_sources(mock_results)

        assert len(sources) > 0, "No sources extracted"
        assert "Page 3" in sources, "Page source not extracted"

        print_success(f"Extracted {len(sources)} unique sources: {sources}")

        return True
    except Exception as e:
        print_error(f"Context building test failed: {str(e)}")
        return False


def test_organization_isolation():
    """Test 5: Organization Data Isolation"""
    print_header("TEST 5: Organization Data Isolation")

    try:
        # Create test organizations
        org_a_id = str(uuid.uuid4())
        org_b_id = str(uuid.uuid4())

        print_info(f"Organization A: {org_a_id}")
        print_info(f"Organization B: {org_b_id}")

        # Add documents for Organization A
        docs_org_a = [
            "Organization A's Q3 sales were $10 million.",
            "Organization A has 50 employees worldwide."
        ]

        metadatas_org_a = [
            {
                "organization_id": org_a_id,
                "account_type": "organization",
                "source": "org_a_data",
                "chunk_index": i
            }
            for i in range(len(docs_org_a))
        ]

        ids_org_a = [f"org_a_chunk_{i}" for i in range(len(docs_org_a))]

        # Add documents for Organization B
        docs_org_b = [
            "Organization B's Q3 sales were $20 million.",
            "Organization B has 100 employees worldwide."
        ]

        metadatas_org_b = [
            {
                "organization_id": org_b_id,
                "account_type": "organization",
                "source": "org_b_data",
                "chunk_index": i
            }
            for i in range(len(docs_org_b))
        ]

        ids_org_b = [f"org_b_chunk_{i}" for i in range(len(docs_org_b))]

        print_info("Adding documents for both organizations...")

        # Add to vector DB
        rag_service.add_documents(docs_org_a, metadatas_org_a, ids_org_a)
        rag_service.add_documents(docs_org_b, metadatas_org_b, ids_org_b)

        print_success("Documents added for both organizations")

        # Query as Organization A
        print_info("Querying as Organization A...")
        results_org_a = rag_service.query(
            query_text="What are the sales numbers?",
            filter_dict={"organization_id": org_a_id},
            n_results=2
        )

        # Verify Organization A only sees their data
        assert len(results_org_a["documents"]) > 0, "Org A got no results"
        assert "$10 million" in results_org_a["documents"][0], "Org A got wrong data"
        assert "$20 million" not in str(results_org_a["documents"]), "Org A can see Org B data!"

        print_success("Organization A can only see their own data ($10M)")

        # Query as Organization B
        print_info("Querying as Organization B...")
        results_org_b = rag_service.query(
            query_text="What are the sales numbers?",
            filter_dict={"organization_id": org_b_id},
            n_results=2
        )

        # Verify Organization B only sees their data
        assert len(results_org_b["documents"]) > 0, "Org B got no results"
        assert "$20 million" in results_org_b["documents"][0], "Org B got wrong data"
        assert "$10 million" not in str(results_org_b["documents"]), "Org B can see Org A data!"

        print_success("Organization B can only see their own data ($20M)")
        print_success("✓ CRITICAL: Organization data isolation is working correctly!")

        # Clean up
        print_info("Cleaning up test data...")
        rag_service.delete_by_filter({"organization_id": org_a_id})
        rag_service.delete_by_filter({"organization_id": org_b_id})
        print_success("Test data cleaned up")

        return True
    except Exception as e:
        print_error(f"Organization isolation test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_vector_db_stats():
    """Test 6: Vector Database Statistics"""
    print_header("TEST 6: Vector Database Statistics")

    try:
        # Get collection count
        total_docs = rag_service.get_collection_count()

        print_info(f"Total documents in vector database: {total_docs}")
        print_success("Successfully retrieved database statistics")

        return True
    except Exception as e:
        print_error(f"Database stats test failed: {str(e)}")
        return False


def run_all_tests():
    """Run all tests and print summary"""
    print_header("VOICERAG SYSTEM TEST SUITE")
    print(f"{Colors.BOLD}Testing RAG functionality, data isolation, and file processing{Colors.END}\n")

    tests = [
        ("Embedding Generation", test_rag_embeddings),
        ("Add Documents & Query", test_rag_add_and_query),
        ("File Processing & Chunking", test_file_processor),
        ("Context Building", test_context_building),
        ("Organization Isolation", test_organization_isolation),
        ("Vector DB Statistics", test_vector_db_stats)
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print_error(f"Test '{test_name}' crashed: {str(e)}")
            results.append((test_name, False))

        print()  # Blank line between tests

    # Print summary
    print_header("TEST SUMMARY")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        if result:
            print_success(f"{test_name:.<50} PASSED")
        else:
            print_error(f"{test_name:.<50} FAILED")

    print(f"\n{Colors.BOLD}Total: {passed}/{total} tests passed{Colors.END}")

    if passed == total:
        print(f"\n{Colors.GREEN}{Colors.BOLD}✓ ALL TESTS PASSED!{Colors.END}\n")
        return True
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}✗ SOME TESTS FAILED{Colors.END}\n")
        return False


if __name__ == "__main__":
    print(f"\n{Colors.BOLD}Starting VoiceRAG System Tests...{Colors.END}\n")

    # Check if environment is set up
    if not os.path.exists("./chroma_db"):
        print_error("ChromaDB directory not found. Make sure you're in the backend directory.")
        sys.exit(1)

    # Run all tests
    success = run_all_tests()

    # Exit with appropriate code
    sys.exit(0 if success else 1)
