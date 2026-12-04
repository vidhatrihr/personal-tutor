from fastapi import APIRouter
from sqlalchemy import select, func

from app.api.deps import CurrentUser, DatabaseSession
from app.api.discovery import ACHIEVEMENTS, _ensure_achievements
from app.models.achievement import Achievement, RewardEvent, UserAchievement

router = APIRouter(tags=["achievements"])


@router.get("/achievements")
async def list_achievements(db: DatabaseSession):
    await _ensure_achievements(db)
    await db.commit()
    result = await db.execute(select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.id))
    return result.scalars().all()


@router.get("/achievements/my")
async def my_achievements(current_user: CurrentUser, db: DatabaseSession):
    await _ensure_achievements(db)
    result = await db.execute(
        select(UserAchievement)
        .where(UserAchievement.user_id == current_user.id)
    )
    earned = {
        user_achievement.achievement_id: user_achievement.earned_at
        for user_achievement in result.scalars().all()
    }

    all_result = await db.execute(select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.id))
    achievements = all_result.scalars().all()
    await db.commit()
    return {
        "earned": [
            {
                "id": item.id,
                "slug": item.slug,
                "name": item.name,
                "description": item.description,
                "icon": item.icon,
                "earned_at": earned[item.id].isoformat(),
            }
            for item in achievements if item.id in earned
        ],
        "locked": [
            {
                "id": item.id,
                "slug": item.slug,
                "name": item.name,
                "description": item.description,
                "icon": item.icon,
            }
            for item in achievements if item.id not in earned
        ],
    }


@router.get("/rewards/summary")
async def reward_summary(current_user: CurrentUser, db: DatabaseSession):
    total = await db.execute(
        select(func.coalesce(func.sum(RewardEvent.points), 0)).where(RewardEvent.user_id == current_user.id)
    )
    recent = await db.execute(
        select(RewardEvent)
        .where(RewardEvent.user_id == current_user.id)
        .order_by(RewardEvent.created_at.desc())
        .limit(10)
    )
    return {
        "total_points": int(total.scalar_one()),
        "recent_events": list(recent.scalars().all()),
    }
