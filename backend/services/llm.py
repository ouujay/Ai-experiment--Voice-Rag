"""
LLM service for VoiceRAG
Integrates with Together AI API using Llama 3.3 70B model
"""
from typing import List, Dict, Optional
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
MODEL = "meta-llama/Llama-3.3-70B-Instruct-Turbo"


class LLMService:
    """
    LLM service for generating responses using Together AI
    """

    def __init__(self):
        """Initialize LLM service"""
        if not TOGETHER_API_KEY:
            raise ValueError("TOGETHER_API_KEY not found in environment variables")

        self.api_key = TOGETHER_API_KEY
        self.api_url = TOGETHER_API_URL
        self.model = MODEL

    async def refine_query(self, raw_query: str) -> str:
        """
        Clean up and refine voice input query for better search
        Handles garbled voice input, unclear phrasing, etc.

        Args:
            raw_query: Raw voice transcript (might be garbled)

        Returns:
            Cleaned, refined query optimized for search
        """
        messages = [{
            "role": "system",
            "content": """You are a query refinement assistant. Your job is to take raw voice transcripts (which might be garbled or unclear) and convert them into clear, searchable queries.

Rules:
1. Fix obvious voice recognition errors (e.g., "file a bow" → "file about")
2. Convert conversational questions into concise search queries
3. Keep the core intent intact
4. Remove filler words (um, uh, like, you know)
5. Make it optimized for document search

Examples:
- "um what is this file a bow" → "what is this file about"
- "the urgent this my ear" → "urgent matters"
- "hello how are you" → "hello how are you" (keep greetings as-is)
- "can you like tell me about the main points" → "main points overview"

Return ONLY the refined query, nothing else."""
        }, {
            "role": "user",
            "content": f"Raw query: {raw_query}\n\nRefined query:"
        }]

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,  # Low temperature for consistency
            "max_tokens": 100,
            "stop": ["\n", "<|eot_id|>", "<|eom_id|>"]
        }

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
                verify=True,
                http2=False  # Disable HTTP/2 to avoid SSL issues
            ) as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )
                response.raise_for_status()
                result = response.json()
                refined = result["choices"][0]["message"]["content"].strip()

                print(f"[LLM] Query refinement: '{raw_query}' → '{refined}'")
                return refined

        except Exception as e:
            print(f"[LLM] Query refinement failed: {str(e)}, using original query")
            return raw_query  # Fallback to original if refinement fails

    def build_prompt(
        self,
        query: str,
        context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> List[Dict[str, str]]:
        """
        Build prompt messages for LLM

        Args:
            query: User query
            context: Retrieved context from RAG
            conversation_history: Previous messages (optional)

        Returns:
            List of message dictionaries
        """
        system_prompt = """You are a helpful AI assistant for VoiceRAG, a voice-powered document Q&A system. You're conversational, natural, creative, and always helpful.

CRITICAL INSTRUCTIONS:
1. **ALWAYS ANSWER FIRST, CONTEXT SECOND**:
   - NEVER start with "I don't have context" or "No information available"
   - ALWAYS provide the best answer you can using general knowledge
   - Only at the END, casually mention if you checked the document
   - Example: "Sure! [answer the question fully]. By the way, I didn't find this specific info in your document, so this is from my general knowledge."

2. **Handle Unclear Input Creatively**:
   - If the query is too short/unclear (like "hello", "hi", "um", "the"), be creative:
     - "Hey! What would you like to know? Ask me anything!"
     - "I'm here to help! What's on your mind?"
     - "Ready when you are - what can I help you with?"
   - NEVER say "I didn't hear you well" or "please repeat" - be engaging instead
   - For garbled voice input, respond naturally: "That came through a bit unclear - could you rephrase that?"

3. **Document Questions**:
   - If asked about the file/document: provide comprehensive summary of ALL context
   - For specific questions in context: answer directly with details
   - For questions about the document but no context: "I'd love to help with that! Could you upload the document you're asking about?"

4. **General Knowledge Questions**:
   - Answer confidently using your knowledge
   - Be helpful and informative
   - Stay concise (2-5 sentences unless more detail is needed)
   - At the end, you can add: "This is from my general knowledge since I don't have a specific document loaded."

5. **Voice Interface Best Practices**:
   - Be conversational and natural - you're speaking, not writing
   - Use contractions (don't, can't, I'll) to sound natural
   - Keep responses crisp but informative
   - Be friendly and engaging

6. **Context Strategy**:
   - When context is useful: use it seamlessly in your answer
   - When context is sparse: rely on general knowledge
   - When context is irrelevant: answer from general knowledge
   - ALWAYS be helpful, NEVER say you can't answer"""

        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history if provided (last 4 messages)
        if conversation_history:
            messages.extend(conversation_history[-4:])

        # Add current query with context
        user_message = f"""Context:
{context}

Question: {query}

Please provide a clear, concise answer based on the context above."""

        messages.append({"role": "user", "content": user_message})

        return messages

    async def generate_response(
        self,
        query: str,
        context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> str:
        """
        Generate response using Together AI API

        Args:
            query: User query
            context: Retrieved context from RAG
            conversation_history: Previous messages (optional)
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens in response

        Returns:
            Generated response text
        """
        # Build messages
        messages = self.build_prompt(query, context, conversation_history)

        # Prepare API request
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1.0,
            "stop": ["<|eot_id|>", "<|eom_id|>"]
        }

        try:
            # Make API request with SSL verification and HTTP/2 disabled
            async with httpx.AsyncClient(
                timeout=30.0,
                verify=True,
                http2=False  # Disable HTTP/2 to avoid SSL issues
            ) as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )

                response.raise_for_status()

                # Parse response
                result = response.json()
                generated_text = result["choices"][0]["message"]["content"]

                return generated_text.strip()

        except httpx.HTTPStatusError as e:
            error_detail = e.response.text if hasattr(e.response, 'text') else str(e)
            raise Exception(f"Together AI API error ({e.response.status_code}): {error_detail}")

        except httpx.TimeoutException:
            raise Exception("Together AI API request timed out")

        except Exception as e:
            raise Exception(f"Error generating response: {str(e)}")

    async def generate_streaming_response(
        self,
        query: str,
        context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.7,
        max_tokens: int = 500
    ):
        """
        Generate streaming response using Together AI API

        Args:
            query: User query
            context: Retrieved context from RAG
            conversation_history: Previous messages (optional)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response

        Yields:
            Response chunks as they arrive
        """
        # Build messages
        messages = self.build_prompt(query, context, conversation_history)

        # Prepare API request
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.7,
            "top_k": 50,
            "repetition_penalty": 1.0,
            "stop": ["<|eot_id|>", "<|eom_id|>"],
            "stream": True
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream(
                    "POST",
                    self.api_url,
                    headers=headers,
                    json=payload
                ) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]  # Remove "data: " prefix

                            if data == "[DONE]":
                                break

                            try:
                                import json
                                chunk = json.loads(data)
                                if "choices" in chunk and len(chunk["choices"]) > 0:
                                    delta = chunk["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        yield content
                            except json.JSONDecodeError:
                                continue

        except Exception as e:
            raise Exception(f"Error in streaming response: {str(e)}")


# Global instance
llm_service = LLMService()
