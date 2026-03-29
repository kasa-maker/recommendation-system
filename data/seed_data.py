"""
seed_data.py
============
MovieLens dataset ko database mein load karta hai.

Dataset Download:
  https://files.grouplens.org/datasets/movielens/ml-latest-small.zip
Run karne ka tarika:
  python seed_data.py
"""

import sys
import os
import pandas as pd

# Backend folder mein se import
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.database import engine, SessionLocal, Base
from backend.models import User, Item, Interaction

# ─────────────────────────────────────────────
# CONFIG — paths adjust karo apne system ke mutabiq
# ─────────────────────────────────────────────
MOVIES_CSV  = "ml-latest-small/movies.csv"
RATINGS_CSV = "ml-latest-small/ratings.csv"

MAX_USERS = 500    # Kitne users load karne hain (testing ke liye kam rakhein)
MAX_ITEMS = 1000   # Kitni movies load karni hain


def create_tables():
    """Saari tables banata hai agar exist na karti hon"""
    print("📦 Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables created: users, items, interactions\n")


def seed_items(db, movies_df):
    """
    movies.csv → items table
    Format: movieId, title, genres
    """
    print(f"🎬 Loading {min(MAX_ITEMS, len(movies_df))} movies into items table...")

    items_added = 0
    for _, row in movies_df.head(MAX_ITEMS).iterrows():
        # Check karo pehle se exist na kare
        existing = db.query(Item).filter(Item.id == int(row["movieId"])).first()
        if not existing:
            item = Item(
                id=int(row["movieId"]),
                title=str(row["title"]),
                features=str(row["genres"])  # e.g. "Action|Comedy|Drama"
            )
            db.add(item)
            items_added += 1

    db.commit()
    print(f"✅ {items_added} movies loaded into items table\n")


def seed_users_and_interactions(db, ratings_df, valid_item_ids):
    """
    ratings.csv → users + interactions tables
    Format: userId, movieId, rating, timestamp
    """
    # Sirf un movies ki interactions rakho jo items table mein hain
    ratings_df = ratings_df[ratings_df["movieId"].isin(valid_item_ids)]

    unique_user_ids = ratings_df["userId"].unique()[:MAX_USERS]
    ratings_df = ratings_df[ratings_df["userId"].isin(unique_user_ids)]

    print(f"👤 Loading {len(unique_user_ids)} users...")

    # ── Step 1: Users insert karo ──
    users_added = 0
    for user_id in unique_user_ids:
        existing = db.query(User).filter(User.id == int(user_id)).first()
        if not existing:
            user = User(
                id=int(user_id),
                name=f"User_{user_id}",     # MovieLens mein actual names nahi hote
                metadata_=f"movielens_user_id:{user_id}"
            )
            db.add(user)
            users_added += 1

    db.commit()
    print(f"✅ {users_added} users loaded\n")

    # ── Step 2: Interactions insert karo ──
    print(f"🔗 Loading {len(ratings_df)} interactions (ratings)...")

    interactions_added = 0
    for _, row in ratings_df.iterrows():
        interaction = Interaction(
            user_id=int(row["userId"]),
            item_id=int(row["movieId"]),
            action="rating",
            rating=float(row["rating"]),
            # MovieLens timestamp Unix format mein hai, convert karo
            # (SQLAlchemy server_default handle kar lega agar skip karein)
        )
        db.add(interaction)
        interactions_added += 1

        # Batch commit — memory efficient
        if interactions_added % 1000 == 0:
            db.commit()
            print(f"  ... {interactions_added} interactions saved")

    db.commit()
    print(f"✅ {interactions_added} interactions loaded\n")


def print_summary(db):
    """Final counts print karo"""
    users_count        = db.query(User).count()
    items_count        = db.query(Item).count()
    interactions_count = db.query(Interaction).count()

    print("=" * 45)
    print("📊 DATABASE SUMMARY")
    print("=" * 45)
    print(f"  👤 Users        : {users_count}")
    print(f"  🎬 Items/Movies : {items_count}")
    print(f"  🔗 Interactions : {interactions_count}")
    print("=" * 45)
    print("\n🎉 Seed complete! Ab FastAPI run karo.\n")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    # 1. Check files exist karte hain
    if not os.path.exists(MOVIES_CSV) or not os.path.exists(RATINGS_CSV):
        print("❌ ERROR: MovieLens CSV files nahi mile!")
        print(f"   Expected: {MOVIES_CSV}")
        print(f"   Expected: {RATINGS_CSV}")
        print("\n📥 Download karo:")
        print("   https://files.grouplens.org/datasets/movielens/ml-latest-small.zip")
        print("   Unzip karo is script ke saath wali folder mein\n")
        sys.exit(1)

    # 2. CSV files padho
    print("📂 Reading CSV files...")
    movies_df  = pd.read_csv(MOVIES_CSV)
    ratings_df = pd.read_csv(RATINGS_CSV)
    print(f"   Movies  : {len(movies_df)} rows")
    print(f"   Ratings : {len(ratings_df)} rows\n")

    # 3. Tables banao
    create_tables()

    # 4. DB session lo
    db = SessionLocal()

    try:
        # 5. Items (movies) seed karo
        seed_items(db, movies_df)

        # 6. Valid item IDs collect karo (foreign key ke liye)
        valid_item_ids = set(
            row[0] for row in db.query(Item.id).all()
        )

        # 7. Users + Interactions seed karo
        seed_users_and_interactions(db, ratings_df, valid_item_ids)

        # 8. Summary dikhao
        print_summary(db)

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error during seeding: {e}")
        raise

    finally:
        db.close()