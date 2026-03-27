from typing import List, Dict, Any
from langchain_community.chat_models import ChatOllama
import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from titan_core.app.db.models import ChatHistory, Client
from titan_core.app.core.config import settings

logger = logging.getLogger(__name__)

class TitanBrain:
    def __init__(self):
        # Initialize LLM (Ollama)
        # Stateless mode: No vector store or embeddings.
        self.llm = ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model="llama3:70b-quantized",
            temperature=0.7
        )

    async def memorize_interaction(self, session: AsyncSession, user_query: str, ai_response: str):
        """
        Saves the interaction to the database (Stateless mode: No vector store).
        """
        # Save to SQL
        chat_entry = ChatHistory(user_query=user_query, ai_response=ai_response)
        session.add(chat_entry)
        await session.commit()

    async def consult(self, query: str, session: AsyncSession, client_id: int = None) -> Dict[str, Any]:
        """
        Consults the brain. Direct passthrough to LLM (Stateless).
        """
        try:
            # 1. Fetch Client Data if applicable (SQL Context only)
            client_context = ""
            if client_id:
                stmt = select(Client).where(Client.id == client_id)
                result = await session.execute(stmt)
                client = result.scalar_one_or_none()
                if client:
                    client_context = f"Client Context: {client.name}, Contract: {client.contract_value}, Summary: {client.ai_summary}\n"

            # 2. Construct Prompt (No retrieval)
            prompt = f"""
            You are Titan, a Senior Strategy AI for a high-end agency.

            Context from Database:
            {client_context}

            User Query: {query}

            Answer strategically and concisely:
            """

            # 3. Generate Response (Async)
            response = await self.llm.ainvoke(prompt)
            content = response.content

            # 4. Memorize (SQL only)
            await self.memorize_interaction(session, query, content)

            # Return raw response wrapped in expected structure
            return {
                "response": content,
                "sources": [] # No sources in stateless mode
            }

        except Exception as e:
            logger.error(f"Error in TitanBrain consult: {e}")
            raise e
