import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import get_db
from models import User, Item, Interaction
from schemas import InteractionCreate
from recommender import hybrid_recommendations, popular_recommendations

app = FastAPI(title="Recommendation System")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Recommendation System chal raha hai! ✅"}


@app.get("/items")
def get_items(db: Session = Depends(get_db)):
    items = db.query(Item).limit(20).all()  # UI cards ke liye 20
    return [
        {"id": item.id, "title": item.title, "features": item.features}
        for item in items
    ]

# Sirf dropdown ke liye — saari movies
@app.get("/items/all")
def get_all_items(db: Session = Depends(get_db)):
    items = db.query(Item).all()  # saari movies
    return [
        {"id": item.id, "title": item.title}
        for item in items
    ]


@app.post("/interact")
def add_interaction(data: InteractionCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User nahi mila!")

    item = db.query(Item).filter(Item.id == data.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Movie nahi mili!")

    interaction = Interaction(
        user_id=data.user_id,
        item_id=data.item_id,
        action=data.action,
        rating=data.rating
    )
    db.add(interaction)
    db.commit()

    return {
        "message": "Interaction save ho gaya!",
        "user_id": data.user_id,
        "item_id": data.item_id,
        "action": data.action
    }


@app.get("/recommend/{user_id}")
def recommend(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        popular = popular_recommendations(db, top_n=5)
        return {
            "user_id": user_id,
            "strategy": "cold-start (popular items)",
            "recommendations": popular
        }

    recommendations = hybrid_recommendations(user_id, db, top_n=5)

    if not recommendations:
        popular = popular_recommendations(db, top_n=5)
        return {
            "user_id": user_id,
            "strategy": "cold-start (no history)",
            "recommendations": popular
        }

    return {
        "user_id": user_id,
        "strategy": "hybrid (content + collaborative)",
        "recommendations": recommendations
    }