"""
Database table definitions using SQLAlchemy ORM.
Yahan 3 tables hain: users, items, interactions
"""

from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import relationship
from database import Base


# ─────────────────────────────────────────────
# TABLE 1: users
# ─────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100), nullable=False)
    metadata_  = Column(Text, nullable=True)           # extra info (age, location etc.)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship: ek user ke multiple interactions ho sakte hain
    interactions = relationship("Interaction", back_populates="user")

    def __repr__(self):
        return f"<User id={self.id} name={self.name}>"


# ─────────────────────────────────────────────
# TABLE 2: items  (movies in MovieLens)
# ─────────────────────────────────────────────
class Item(Base):
    __tablename__ = "items"

    id         = Column(Integer, primary_key=True, index=True)
    title      = Column(String(255), nullable=False)
    features   = Column(Text, nullable=True)    # genres like "Action|Comedy|Drama"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship: ek item ke multiple interactions ho sakte hain
    interactions = relationship("Interaction", back_populates="item")

    def __repr__(self):
        return f"<Item id={self.id} title={self.title}>"


# ─────────────────────────────────────────────
# TABLE 3: interactions
# User ne item ke saath kya kiya? (view, like, rating)
# ─────────────────────────────────────────────
class Interaction(Base):
    __tablename__ = "interactions"

    id        = Column(Integer, primary_key=True, index=True)
    user_id   = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_id   = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)

    # action type: "view", "like", ya "rating"
    action    = Column(String(20), nullable=False, default="view")

    # Rating value (sirf tab jab action="rating" ho, e.g. 4.5)
    rating    = Column(Float, nullable=True)

    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="interactions")
    item = relationship("Item", back_populates="interactions")

    def __repr__(self):
        return f"<Interaction user={self.user_id} item={self.item_id} action={self.action}>"