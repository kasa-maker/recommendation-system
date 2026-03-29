"""
schemas.py
==========
Pydantic schemas — API ke request aur response ka shape define karte hain.
FastAPI automatically validation karta hai in schemas se.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ══════════════════════════════════════════════
#  USER SCHEMAS
# ══════════════════════════════════════════════

class UserCreate(BaseModel):
    """Naya user banate waqt yeh data chahiye"""
    name: str = Field(..., example="Ali Hassan")
    metadata_: Optional[str] = Field(None, example="age:25, city:Karachi")

class UserResponse(BaseModel):
    """User ka response format"""
    id: int
    name: str
    metadata_: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True  # SQLAlchemy model se direct convert hoga


# ══════════════════════════════════════════════
#  ITEM SCHEMAS
# ══════════════════════════════════════════════

class ItemCreate(BaseModel):
    """Naya item (movie) banate waqt"""
    title: str = Field(..., example="Inception")
    features: Optional[str] = Field(None, example="Action|Sci-Fi|Thriller")

class ItemResponse(BaseModel):
    """Item ka response format"""
    id: int
    title: str
    features: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════
#  INTERACTION SCHEMAS
# ══════════════════════════════════════════════

class InteractionCreate(BaseModel):
    """
    POST /interact endpoint ke liye input
    Example request body:
    {
        "user_id": 1,
        "item_id": 42,
        "action": "rating",
        "rating": 4.5
    }
    """
    user_id: int  = Field(..., example=1)
    item_id: int  = Field(..., example=42)
    action: str   = Field(..., example="rating")   # "view" | "like" | "rating"
    rating: Optional[float] = Field(None, ge=0.5, le=5.0, example=4.5)
    # ge=0.5 → minimum 0.5, le=5.0 → maximum 5.0

class InteractionResponse(BaseModel):
    """Interaction save hone ka confirmation"""
    id: int
    user_id: int
    item_id: int
    action: str
    rating: Optional[float]
    timestamp: datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════
#  RECOMMENDATION SCHEMAS
# ══════════════════════════════════════════════

class RecommendedItem(BaseModel):
    """
    Ek recommended item ka format —
    item ki info + score kitna relevant hai
    """
    item_id: int
    title: str
    features: Optional[str]
    score: float = Field(..., description="Hybrid relevance score (0.0 to 1.0)")
    reason: str  = Field(..., description="Why recommended: content/collaborative/popular")

class RecommendationResponse(BaseModel):
    """
    GET /recommend/{user_id} ka final response
    """
    user_id: int
    recommendations: List[RecommendedItem]
    total: int
    strategy_used: str  # "hybrid", "content", "popular" (cold start)