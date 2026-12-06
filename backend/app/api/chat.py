import ast
import datetime
import json
import re
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.attempt import Attempt
from app.models.chat_session import ChatSession
from app.models.concept import Concept
from app.models.concept_prerequisite import ConceptPrerequisite
from app.models.course import Course
from app.models.learning_observation import LearningObservation
from app.models.mastery import Mastery
from app.models.message import Message
from app.models.misconception import Misconception
from app.models.student_profile import StudentProfile
from app.prompts.tutoring import BASE_TUTOR_PROMPT, STRATEGY_PROMPTS
from app.schemas.chat import (
    ChatSessionCreate,
    ChatSessionOut,
    ChatSessionRename,
    ImageUploadResponse,
    MessageCreate,
    MessageOut,
    TutorResponse,
    VisionAnalysisOut,
)
from app.services.llm.groq_service import (
    PARSE_FALLBACK_FEEDBACK,
    GroqError,
    GroqTutorService,
)
from app.services.mastery import next_review_at, update_mastery
from app.services.vision import (
    MAX_IMAGE_BYTES,
    CloudflareVisionError,
    CloudflareVisionService,
    ImageValidationError,
    VisionAnalysis,
    prepare_image_bytes,
)

router = APIRouter(prefix="/chat", tags=["chat"])
groq_service = GroqTutorService()
vision_service = CloudflareVisionService()


async def _ensure_default_course(db: DatabaseSession, user_id: int) -> Course:
    result = await db.execute(
        select(Course).where(
            Course.owner_id == user_id,
            Course.title == "Grade 5 Mathematics",
        )
    )
    course = result.scalar_one_or_none()
    if course:
        return course

    course = Course(
        title="Grade 5 Mathematics",
        description="Adaptive mathematics tutoring for Grade 5.",
        grade_level="5",
        subject="Mathematics",
        owner_id=user_id,
    )
    db.add(course)
    await db.flush()

    definitions = [
        ("multiplication-equal-groups", "Multiplication as equal groups", "Understand multiplication as repeated equal groups.", 1),
        ("division-equal-grouping", "Division as equal grouping", "Share objects into equal groups.", 1),
        ("division-remainders", "Division with remainders", "Interpret division when objects remain.", 2),
        ("multiplication-word-problems", "Multiplication word problems", "Choose multiplication and explain a solution.", 2),
        ("division-word-problems", "Division word problems", "Choose division and explain a solution.", 2),
    ]
    concepts: dict[str, Concept] = {}
    for index, (slug, name, objective, difficulty) in enumerate(definitions, start=1):
        concept = Concept(
            course_id=course.id,
            slug=slug,
            name=name,
            description=objective,
            skill_category="mathematics",
            learning_objective=objective,
            difficulty=difficulty,
            order_index=index,
        )
        db.add(concept)
        concepts[slug] = concept
    await db.flush()
    db.add_all([
        ConceptPrerequisite(concept_id=concepts["division-equal-grouping"].id, prerequisite_id=concepts["multiplication-equal-groups"].id),
        ConceptPrerequisite(concept_id=concepts["division-remainders"].id, prerequisite_id=concepts["division-equal-grouping"].id),
        ConceptPrerequisite(concept_id=concepts["multiplication-word-problems"].id, prerequisite_id=concepts["multiplication-equal-groups"].id),
        ConceptPrerequisite(concept_id=concepts["division-word-problems"].id, prerequisite_id=concepts["division-equal-grouping"].id),
    ])
    await db.commit()
    await db.refresh(course)
    return course


async def _owned_session(db: DatabaseSession, session_id: int, user_id: int) -> ChatSession:
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


@router.get("/sessions", response_model=list[ChatSessionOut])
async def list_sessions(current_user: CurrentUser, db: DatabaseSession):
    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id, ChatSession.is_archived.is_(False))
        .where(ChatSession.messages.any())
        .order_by(ChatSession.last_message_at.desc().nullslast(), ChatSession.updated_at.desc())
    )
    return result.scalars().all()


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_in: ChatSessionCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    course = await db.get(Course, session_in.course_id)
    if not course or course.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    now = datetime.datetime.now(datetime.UTC)
    session = ChatSession(
        user_id=current_user.id,
        course_id=course.id,
        title=session_in.title,
        updated_at=now,
        last_message_at=None,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.patch("/sessions/{session_id}", response_model=ChatSessionOut)
async def rename_session(
    session_id: int,
    session_in: ChatSessionRename,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    session = await _owned_session(db, session_id, current_user.id)
    session.title = session_in.title
    await db.commit()
    await db.refresh(session)
    return session


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    session = await _owned_session(db, session_id, current_user.id)
    session.is_archived = True
    await db.commit()


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut])
async def list_messages(session_id: int, current_user: CurrentUser, db: DatabaseSession):
    await _owned_session(db, session_id, current_user.id)
    result = await db.execute(
        select(Message).where(Message.session_id == session_id).order_by(Message.created_at, Message.id)
    )
    return result.scalars().all()


def _title_from_message(content: str) -> str:
    words = content.strip().split()
    title = " ".join(words[:8])
    return (title[:117] + "...") if len(title) > 120 else title


async def _student_context(db: DatabaseSession, user_id: int, course_id: int, session_id: int) -> dict[str, Any]:
    profile_result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == user_id))
    profile = profile_result.scalar_one_or_none()
    concept_result = await db.execute(
        select(Concept).where(Concept.course_id == course_id).order_by(Concept.order_index)
    )
    concepts = concept_result.scalars().all()
    mastery_result = await db.execute(
        select(Mastery, Concept)
        .join(Concept, Mastery.concept_id == Concept.id)
        .where(Mastery.user_id == user_id, Concept.course_id == course_id)
    )
    mastery = [{"concept": concept.name, "score": row.score, "attempts": row.attempts} for row, concept in mastery_result.all()]
    misconception_result = await db.execute(
        select(Misconception, Concept)
        .join(Concept, Misconception.concept_id == Concept.id)
        .where(Misconception.user_id == user_id, Concept.course_id == course_id)
        .order_by(Misconception.last_seen_at.desc())
        .limit(5)
    )
    misconceptions = [{"concept": concept.name, "description": row.description, "count": row.count} for row, concept in misconception_result.all()]
    observation_result = await db.execute(
        select(LearningObservation).where(
            LearningObservation.user_id == user_id,
            LearningObservation.session_id == session_id,
        ).order_by(LearningObservation.created_at.desc()).limit(8)
    )
    observations = [
        {"approach": row.teaching_approach, "hints_used": row.hints_used, "independent": row.independent_success}
        for row in observation_result.scalars().all()
    ]
    message_result = await db.execute(
        select(Message).where(Message.session_id == session_id).order_by(Message.created_at.desc(), Message.id.desc()).limit(12)
    )
    history = [
        {"role": row.role, "content": row.content, "metadata": row.response_metadata}
        for row in reversed(message_result.scalars().all())
    ]
    previous_hint = 0
    for item in reversed(history):
        if item["role"] == "assistant" and item["metadata"]:
            previous_hint = int(item["metadata"].get("hint_level", 0))
            break
    return {
        "grade": profile.grade_level if profile and profile.grade_level else "5",
        "age_band": profile.age_band if profile and profile.age_band else "10-11",
        "language": "English",
        "course": "Grade 5 Mathematics",
        "subject": "Mathematics",
        "concepts": [{"name": c.name, "objective": c.learning_objective} for c in concepts],
        "mastery": mastery,
        "misconceptions": misconceptions,
        "observations": observations,
        "history": history,
        "previous_hint": previous_hint,
    }


def ast_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return ast_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Num):
        return float(node.n)
    if isinstance(node, ast.BinOp):
        left = ast_eval(node.left)
        right = ast_eval(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
    raise ValueError("Unsupported arithmetic expression")


def _safe_arithmetic_answer(question: str, student_answer: str) -> bool | None:
    match = re.search(r"(-?\d+(?:\.\d+)?)\s*(\+|[-×x*÷/])\s*(-?\d+(?:\.\d+)?)", question)
    if not match:
        return None
    left, operator, right = match.groups()
    operator_map = {"+": "+", "-": "-", "×": "*", "x": "*", "*": "*", "÷": "/", "/": "/"}
    expression = f"{left}{operator_map[operator]}{right}"
    try:
        tree = ast.parse(expression, mode="eval")
        allowed = (ast.Expression, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Num, ast.Constant)
        if any(type(node) not in allowed for node in ast.walk(tree)):
            return None
        result = ast_eval(tree)
    except (SyntaxError, ValueError, ZeroDivisionError):
        return None
    numbers = re.findall(r"-?\d+(?:\.\d+)?", student_answer)
    if not numbers:
        return None
    return abs(float(numbers[-1]) - float(result)) < 1e-9


def _recover_unparsed_arithmetic_response(
    tutor: TutorResponse,
    arithmetic_result: bool | None,
) -> TutorResponse:
    if tutor.feedback != PARSE_FALLBACK_FEEDBACK or arithmetic_result is None:
        return tutor

    tutor.response_type = "feedback"
    tutor.message = (
        "That's right! You got it. How did you work it out?"
        if arithmetic_result
        else "Not quite yet. Let's break the calculation into smaller steps. What could you work out first?"
    )
    tutor.question = "How did you work it out?" if arithmetic_result else "What could you work out first?"
    tutor.feedback = "Your answer is correct." if arithmetic_result else "Let's try another strategy."
    tutor.next_action = "continue"
    return tutor


def _hint_level(context: dict[str, Any], content: str) -> int:
    if re.search(r"\b(new|different|another)\s+(question|problem)\b", content, re.IGNORECASE):
        return 0
    struggle = re.search(r"\b(don't know|dont know|stuck|confused|can't|cannot|help|hint)\b", content, re.IGNORECASE)
    if struggle:
        return min(4, int(context["previous_hint"]) + 1)
    if int(context["previous_hint"]) > 0:
        return min(4, int(context["previous_hint"]) + 1)
    return 0


def _choose_concept(context: dict[str, Any], content: str) -> str:
    text = content.lower()
    for concept in context["concepts"]:
        name = concept["name"].lower()
        if any(word in text for word in name.split()) and len(name) > 8:
            return concept["name"]
    return context["concepts"][0]["name"] if context["concepts"] else "Multiplication as equal groups"


def _select_approaches(context: dict[str, Any], requested_hint: int) -> tuple[list[str], str]:
    weak = any(row["score"] < 0.5 for row in context["mastery"])
    approaches = ["socratic_questioning"]
    if weak:
        approaches.append("retrieval_practice")
    if requested_hint >= 2:
        approaches.append("worked_example")
    if requested_hint >= 3:
        approaches.append("scaffolding")
    strategy = "\n".join(STRATEGY_PROMPTS[name] for name in approaches)
    return approaches, strategy


def _build_tutor_prompt(
    context: dict[str, Any],
    content: str,
    selected_concept: str,
    requested_hint: int,
    strategy: str,
    vision_analysis: VisionAnalysis | None = None,
) -> str:
    is_human_values = content.startswith("[Human Values reflection]") or any(
        item["role"] == "user"
        and item["content"].startswith("[Human Values reflection]")
        for item in context["history"]
    )
    if is_human_values:
        return (
            "You are a warm, age-appropriate Human Values tutor for a Grade 5 student. "
            "Continue from the student's reflection. Acknowledge their perspective without judgment, "
            "then ask one gentle Socratic question about feelings, impact, fairness, or responsibility. "
            "Do not give a single 'correct' moral answer or switch to mathematics."
            "\nTeaching strategy instructions:\n"
            + STRATEGY_PROMPTS["socratic_questioning"]
            + "\nStudent and learning context:\n"
            + str(context)
        )

    prompt = (
        BASE_TUTOR_PROMPT
        + "\nTeaching strategy instructions:\n"
        + strategy
        + "\nStudent and learning context:\n"
        + str(context)
        + f"\nCurrent concept: {selected_concept}\nRequested hint level: {requested_hint}"
    )
    if vision_analysis is not None:
        prompt += (
            "\n\nStudent-uploaded image interpretation (via vision analysis; do not pretend unclear handwriting is certain):\n"
            + json.dumps(vision_analysis.model_dump(), ensure_ascii=False)
            + "\nRespond to what is visible in the student's uploaded work or diagram. "
            "If the vision analysis notes uncertainty or unclear text, gently ask the student to clarify that part. "
            "Guide the student with a thoughtful question rather than immediately giving the final answer."
        )
    return prompt


async def _record_tutor_turn(
    db: DatabaseSession,
    *,
    session: ChatSession,
    user_id: int,
    student_text: str,
    selected_concept: str,
    requested_hint: int,
    approaches: list[str],
    tutor: TutorResponse,
    arithmetic_result: bool | None = None,
    extra_observation_meta: dict[str, Any] | None = None,
) -> Message:
    if tutor.hint_level != requested_hint:
        tutor.hint_level = requested_hint

    metadata = tutor.model_dump()
    reply = Message(
        session_id=session.id,
        role="assistant",
        content=tutor.message,
        citations=[],
        response_metadata=metadata,
    )
    db.add(reply)

    concept_result = await db.execute(
        select(Concept).where(
            Concept.course_id == session.course_id,
            Concept.name == selected_concept,
        )
    )
    concept = concept_result.scalar_one_or_none()
    if concept:
        assessment = tutor.assessment_result or {}
        score = assessment.get("score")
        if arithmetic_result is not None:
            score = 1.0 if arithmetic_result else 0.0
        elif isinstance(score, (int, float)):
            score = float(score)
        else:
            score = None
        is_correct = score >= 0.7 if score is not None else None

        if score is not None:
            mastery_result = await db.execute(
                select(Mastery).where(Mastery.user_id == user_id, Mastery.concept_id == concept.id)
            )
            mastery = mastery_result.scalar_one_or_none()
            if mastery is None:
                mastery = Mastery(user_id=user_id, concept_id=concept.id, score=0.0, attempts=0, correct=0)
                db.add(mastery)
                await db.flush()
            mastery.score = update_mastery(mastery.score, mastery.attempts, score, concept.difficulty)
            mastery.attempts += 1
            if is_correct:
                mastery.correct += 1
            now = datetime.datetime.now(datetime.UTC)
            mastery.last_practiced_at = now
            mastery.next_review_at = next_review_at(mastery.score, now)

            db.add(Attempt(
                user_id=user_id,
                concept_id=concept.id,
                kind="chat_check",
                user_answer=student_text,
                is_correct=is_correct,
                score=score,
                feedback=tutor.feedback,
            ))

            if is_correct is False:
                misconception_result = await db.execute(
                    select(Misconception).where(
                        Misconception.user_id == user_id,
                        Misconception.concept_id == concept.id,
                    )
                )
                misconception = misconception_result.scalar_one_or_none()
                if misconception:
                    misconception.count += 1
                    misconception.description = f"Repeated difficulty with {concept.name}"
                    misconception.last_seen_at = datetime.datetime.now(datetime.UTC)
                else:
                    db.add(Misconception(
                        user_id=user_id,
                        concept_id=concept.id,
                        description=f"Difficulty with {concept.name}",
                        count=1,
                    ))

        obs_meta = {"selected_approaches": approaches, "question": tutor.question}
        if extra_observation_meta:
            obs_meta.update(extra_observation_meta)
        db.add(LearningObservation(
            user_id=user_id,
            course_id=session.course_id,
            concept_id=concept.id,
            session_id=session.id,
            teaching_approach=tutor.teaching_approach,
            evidence_type="answer_accuracy" if score is not None else "hint_usage",
            outcome_score=score,
            hints_used=requested_hint,
            independent_success=bool(is_correct and requested_hint == 0),
            helpfulness_feedback=tutor.feedback,
            observation_metadata=obs_meta,
        ))

    now = datetime.datetime.now(datetime.UTC)
    session.updated_at = now
    session.last_message_at = now
    return reply


@router.post("/sessions/{session_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
async def create_message(
    session_id: int,
    message_in: MessageCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    session = await _owned_session(db, session_id, current_user.id)
    if message_in.role not in {"user", "system"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid message role")

    if message_in.role == "system":
        message_in.role = "user"
    user_msg = Message(
        session_id=session_id,
        role="user",
        content=message_in.content.strip(),
        citations=message_in.citations,
    )
    db.add(user_msg)
    if not session.title:
        session.title = _title_from_message(message_in.content)
    await db.flush()

    context = await _student_context(db, current_user.id, session.course_id, session_id)
    requested_hint = _hint_level(context, message_in.content)
    selected_concept = _choose_concept(context, message_in.content)
    approaches, strategy = _select_approaches(context, requested_hint)
    system_prompt = _build_tutor_prompt(
        context, message_in.content, selected_concept, requested_hint, strategy
    )

    history = [
        {"role": item["role"], "content": item["content"]}
        for item in context["history"]
        if item["role"] in {"user", "assistant"}
    ]
    history.append({"role": "user", "content": message_in.content})
    try:
        tutor = await groq_service.complete(system_prompt, history[-12:])
    except GroqError as exc:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    previous_assistant = next(
        (item for item in reversed(context["history"]) if item["role"] == "assistant"),
        None,
    )
    previous_question = previous_assistant["content"] if previous_assistant else ""
    arithmetic_result = _safe_arithmetic_answer(previous_question, message_in.content)
    tutor = _recover_unparsed_arithmetic_response(tutor, arithmetic_result)

    reply = await _record_tutor_turn(
        db,
        session=session,
        user_id=current_user.id,
        student_text=message_in.content,
        selected_concept=selected_concept,
        requested_hint=requested_hint,
        approaches=approaches,
        tutor=tutor,
        arithmetic_result=arithmetic_result,
    )
    await db.commit()
    await db.refresh(reply)
    return reply


@router.post(
    "/sessions/{session_id}/images",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_session_image(
    session_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
    file: Annotated[UploadFile, File()],
    message: Annotated[str, Form()] = "",
):
    session = await _owned_session(db, session_id, current_user.id)

    raw_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Image exceeds the maximum allowed size of 5 MB.",
        )

    try:
        processed_bytes, image_meta = prepare_image_bytes(raw_bytes, file.content_type)
    except ImageValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    finally:
        del raw_bytes

    try:
        vision_analysis = await vision_service.analyze_image(
            processed_bytes,
            student_question=message,
        )
    except CloudflareVisionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    finally:
        del processed_bytes

    note = message.strip()
    user_content = (
        f"[Uploaded image] {note}"
        if note
        else f"[Uploaded image] {vision_analysis.image_description}"
    )

    user_msg = Message(
        session_id=session_id,
        role="user",
        content=user_content,
        citations=[],
        response_metadata={
            "has_image": True,
            "image_metadata": image_meta,
            "vision_analysis": vision_analysis.model_dump(),
        },
    )
    db.add(user_msg)
    if not session.title:
        session.title = _title_from_message(note or vision_analysis.possible_topic or "Image discussion")
    await db.flush()

    context = await _student_context(db, current_user.id, session.course_id, session_id)
    combined_topic_text = " ".join(
        filter(None, [note, vision_analysis.detected_subject, vision_analysis.possible_topic, vision_analysis.visible_text])
    )
    requested_hint = _hint_level(context, note or combined_topic_text)
    selected_concept = _choose_concept(context, combined_topic_text)
    approaches, strategy = _select_approaches(context, requested_hint)
    system_prompt = _build_tutor_prompt(
        context,
        user_content,
        selected_concept,
        requested_hint,
        strategy,
        vision_analysis=vision_analysis,
    )

    history = [
        {"role": item["role"], "content": item["content"]}
        for item in context["history"]
        if item["role"] in {"user", "assistant"}
    ]
    history.append({
        "role": "user",
        "content": (
            f"{user_content}\n"
            f"Visual summary: {vision_analysis.image_description}\n"
            f"Visible text: {vision_analysis.visible_text or 'none detected'}\n"
            f"Observations: {'; '.join(vision_analysis.observations) or 'none'}\n"
            f"Uncertainty: {vision_analysis.uncertainty or 'none'}"
        ),
    })

    try:
        tutor = await groq_service.complete(system_prompt, history[-12:])
    except GroqError as exc:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    reply = await _record_tutor_turn(
        db,
        session=session,
        user_id=current_user.id,
        student_text=user_content,
        selected_concept=selected_concept,
        requested_hint=requested_hint,
        approaches=approaches,
        tutor=tutor,
        extra_observation_meta={
            "from_image_upload": True,
            "detected_subject": vision_analysis.detected_subject,
            "possible_topic": vision_analysis.possible_topic,
        },
    )
    await db.commit()
    await db.refresh(user_msg)
    await db.refresh(reply)
    return ImageUploadResponse(
        user_message=user_msg,
        assistant_message=reply,
        vision_analysis=VisionAnalysisOut.model_validate(vision_analysis.model_dump()),
    )
