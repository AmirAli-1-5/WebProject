from typing import List, Dict, Any
from langchain_community.chat_models import ChatOllama
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from titan_core.app.db.models import ChatHistory, Client
from titan_core.app.core.config import settings

logger = logging.getLogger(__name__)

class TitanBrain:
    def __init__(self):
        # Initialize Embeddings
        # Using HuggingFaceEmbeddings as it is compatible with Python 3.14 (unlike fastembed)
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

        # Initialize Vector Store (ChromaDB)
        self.vector_store = Chroma(
            collection_name="titan_memory",
            embedding_function=self.embeddings,
            persist_directory="./chroma_db"
        )

        # Initialize LLM (Ollama)
        self.llm = ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model="llama3:70b-quantized",
            temperature=0.7
        )

        self.retriever = self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 5}
        )

    async def memorize_interaction(self, session: AsyncSession, user_query: str, ai_response: str):
        """
        Saves the interaction to the database and vector store.
        """
        # Save to SQL
        chat_entry = ChatHistory(user_query=user_query, ai_response=ai_response)
        session.add(chat_entry)
        await session.commit()

        # Save to Vector Store
        doc = Document(
            page_content=f"User: {user_query}\nAI: {ai_response}",
            metadata={"timestamp": str(chat_entry.timestamp)}
        )
        # ChromaDB async add is not always fully async depending on impl, but we can wrap or use add_documents
        # Langchain currently often wraps sync Chroma client. For strict async we might need run_in_executor
        # But we will leave add_documents as is for now as it's often fast enough or threaded in newer versions.
        # However, for the retrieval/invoke we MUST use async.
        self.vector_store.add_documents([doc])

    async def consult(self, query: str, session: AsyncSession, client_id: int = None) -> Dict[str, Any]:
        """
        Consults the brain. Retrieves context and generates response.
        """
        try:
            context_docs = []

            # 1. Fetch Client Data if applicable
            client_context = ""
            if client_id:
                stmt = select(Client).where(Client.id == client_id)
                result = await session.execute(stmt)
                client = result.scalar_one_or_none()
                if client:
                    client_context = f"Client Context: {client.name}, Contract: {client.contract_value}, Summary: {client.ai_summary}\n"

            # 2. Retrieve similar past interactions (Async)
            # Ensure retriever supports aget_relevant_documents
            retrieved_docs = await self.retriever.aget_relevant_documents(query)
            context_docs.extend([d.page_content for d in retrieved_docs])

            # 3. Construct Prompt
            context_str = "\n".join(context_docs)
            prompt = f"""
            You are Titan, a Senior Strategy AI for a high-end agency.

            Context from Database:
            {client_context}

            Relevant Past Interactions:
            {context_str}

            User Query: {query}

            Answer strategically and concisely:
            """

            # 4. Generate Response (Async)
            response = await self.llm.ainvoke(prompt)
            content = response.content

            # 5. Memorize
            await self.memorize_interaction(session, query, content)

            return {
                "response": content,
                "sources": [d.page_content for d in retrieved_docs]
            }

        except Exception as e:
            logger.error(f"Error in TitanBrain consult: {e}")
            raise e
