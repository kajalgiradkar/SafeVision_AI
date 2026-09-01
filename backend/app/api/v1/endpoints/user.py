# backend/app/api/v1/endpoints/user.py
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from backend.app.schemas.user import UserProfileUpsert, UserProfileResponse
from backend.app.db.database import DatabaseManager, get_db

router = APIRouter()


@router.post(
    "/user/profile",
    response_model=UserProfileResponse,
    summary="Create or Update User Profile",
    description="Upserts user account and profile information into the persistent database."
)
async def upsert_user_profile(
    profile: UserProfileUpsert,
    db: DatabaseManager = Depends(get_db)
) -> UserProfileResponse:
    try:
        data = db.upsert_user(
            user_id=profile.user_id,
            full_name=profile.full_name,
            phone_number=profile.phone_number,
            email=profile.email,
            emergency_notes=profile.emergency_notes,
            preferred_language=profile.preferred_language or "en-IN"
        )
        return UserProfileResponse(**data)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save user profile: {str(exc)}")


@router.get(
    "/user/profile/{user_id}",
    response_model=UserProfileResponse,
    summary="Get User Profile by ID",
    description="Retrieves a user profile by unique user ID."
)
async def get_user_profile_by_id(
    user_id: str,
    db: DatabaseManager = Depends(get_db)
) -> UserProfileResponse:
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID '{user_id}' not found.")
    return UserProfileResponse(**user)


@router.get(
    "/user/profile",
    response_model=List[UserProfileResponse],
    summary="List Users",
    description="Lists recent user profiles stored in the database."
)
async def list_user_profiles(
    limit: int = Query(20, ge=1, le=100),
    db: DatabaseManager = Depends(get_db)
) -> List[UserProfileResponse]:
    users = db.list_users(limit=limit)
    return [UserProfileResponse(**u) for u in users]
