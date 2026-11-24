from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from datetime import datetime, timezone

from app.api.deps import get_db, get_current_user
from app.models.chat_session import ChatSession
from app.models.course import Course
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import ChatSessionCreate, ChatSessionOut, MessageCreate, MessageOut

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_in: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    course = await db.get(Course, session_in.course_id)
    if not course or course.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    session = ChatSession(user_id=current_user.id, course_id=session_in.course_id)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut])
async def list_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    result = await db.execute(
        select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
    )
    return result.scalars().all()


@router.post("/sessions/{session_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
async def create_message(
    session_id: int,
    message_in: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    user_msg = Message(
        session_id=session_id,
        role=message_in.role,
        content=message_in.content,
        citations=message_in.citations,
    )
    db.add(user_msg)
    await db.commit()
    await db.refresh(user_msg)

    # Mock tutor reply (Phase 1 placeholder — real RAG comes later).
    reply = Message(
        session_id=session_id,
        role="assistant",
        content="This is a mock tutor reply. RAG integration comes in a later phase.",
        citations=[],
    )
    db.add(reply)
    await db.commit()
    await db.refresh(reply)
    return reply