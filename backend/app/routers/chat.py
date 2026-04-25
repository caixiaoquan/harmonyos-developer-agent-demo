"""Chat API router."""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse, JSONResponse
from typing import Optional
from app.models import ChatRequest, ChatResponse, ConversationSummary, SkillInfo, KnowledgeUploadResponse
from app.agent import get_agent, get_memory_manager
from app.rag import get_vector_store, DocumentLoader
from pathlib import Path
import uuid
import json

router = APIRouter(prefix="/api", tags=["chat"])


class UnicodeJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


@router.post("/chat")
async def chat(request: ChatRequest):
    """Send a message and get a streaming response."""
    agent = get_agent()

    if request.stream:
        return StreamingResponse(
            agent.chat(request.message, request.conversation_id),
            media_type="text/event-stream",
        )
    else:
        result = await agent.chat_sync(request.message, request.conversation_id)
        return UnicodeJSONResponse(content=result)


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations():
    """Get list of all conversations."""
    memory_manager = get_memory_manager()
    return memory_manager.list_conversations()


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get a specific conversation with all messages."""
    memory_manager = get_memory_manager()
    conversation = memory_manager.get_conversation(conversation_id)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conversation


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    memory_manager = get_memory_manager()
    success = memory_manager.delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"status": "deleted", "conversation_id": conversation_id}


@router.get("/skills", response_model=list[SkillInfo])
async def list_skills():
    """Get list of available skills."""
    agent = get_agent()
    return agent.get_skills_info()


@router.post("/knowledge/upload", response_model=KnowledgeUploadResponse)
async def upload_knowledge(file: UploadFile = File(...)):
    """Upload a document to the knowledge base."""
    # Validate file type
    allowed_extensions = {".pdf", ".txt", ".md"}
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not supported. Allowed: {allowed_extensions}",
        )

    # Save file temporarily
    temp_dir = Path("./temp_uploads")
    temp_dir.mkdir(exist_ok=True)
    temp_path = temp_dir / f"{uuid.uuid4()}{file_ext}"

    try:
        # Write uploaded file
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)

        # Load and process document
        chunks, format_type = DocumentLoader.load_file(str(temp_path))

        if not chunks:
            return KnowledgeUploadResponse(
                filename=file.filename,
                chunks=0,
                status="error",
                message="No content extracted from file",
            )

        # Add to vector store
        vector_store = get_vector_store()
        metadatas = [{"source": file.filename, "format": format_type} for _ in chunks]
        ids = [f"{file.filename}_{i}" for i in range(len(chunks))]

        await vector_store.add_documents(chunks, metadatas, ids)

        return KnowledgeUploadResponse(
            filename=file.filename,
            chunks=len(chunks),
            status="success",
            message=f"Successfully added {len(chunks)} chunks to knowledge base",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # Cleanup temp file
        if temp_path.exists():
            temp_path.unlink()


@router.get("/knowledge/stats")
async def get_knowledge_stats():
    """Get knowledge base statistics."""
    vector_store = get_vector_store()
    return {
        "document_count": vector_store.count(),
    }
