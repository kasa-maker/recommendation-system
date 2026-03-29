# recommender.py
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models import User, Item, Interaction


# ══════════════════════════════════════════════
# HELPER — Database se data load karo
# ══════════════════════════════════════════════
def load_data(db: Session):
    """Database se items aur interactions DataFrame mein load karo"""

    # Saari movies
    items = db.query(Item).all()
    items_df = pd.DataFrame([
        {"item_id": i.id, "title": i.title, "features": i.features or ""}
        for i in items
    ])

    # Saari interactions (ratings)
    interactions = db.query(Interaction).all()
    interactions_df = pd.DataFrame([
        {
            "user_id": inter.user_id,
            "item_id": inter.item_id,
            "rating": inter.rating if inter.rating else 1.0
        }
        for inter in interactions
    ])

    return items_df, interactions_df


# ══════════════════════════════════════════════
# TARIKA 1 — Content-Based Filtering
# "Jo tune dekha, usi jaisi movies dhundo"
# ══════════════════════════════════════════════
def content_based_recommendations(user_id: int, items_df, interactions_df, top_n=10):
    """
    Kaise kaam karta hai:
    1. User ne kya dekha? woh movies lo
    2. Un movies ki genres dekho
    3. Similar genres wali aur movies dhundo
    """

    # User ki history
    user_history = interactions_df[interactions_df["user_id"] == user_id]["item_id"].tolist()

    if not user_history:
        return {}  # Koi history nahi — empty return

    # TF-IDF — genres ko numbers mein convert karo
    # Example: "Action|Sci-Fi" → [0.7, 0.3, 0, 0, ...]
    tfidf = TfidfVectorizer(token_pattern=r"[^|]+")
    tfidf_matrix = tfidf.fit_transform(items_df["features"].fillna("Unknown"))

    # Cosine Similarity — har movie ki doosri se similarity calculate karo
    # 1.0 = bilkul same, 0.0 = bilkul alag
    similarity_matrix = cosine_similarity(tfidf_matrix)

    # User ki watched movies ki similarity scores collect karo
    scores = {}
    for item_id in user_history:
        # Is movie ka index dhundo
        idx_list = items_df[items_df["item_id"] == item_id].index.tolist()
        if not idx_list:
            continue
        idx = idx_list[0]

        # Is movie se similar saari movies ke scores
        for i, score in enumerate(similarity_matrix[idx]):
            other_item_id = items_df.iloc[i]["item_id"]
            # Already dekhi hui movies skip karo
            if other_item_id not in user_history:
                if other_item_id not in scores:
                    scores[other_item_id] = 0
                scores[other_item_id] += score  # scores jama karte jao

    # Top N results sort karke return karo
    sorted_scores = dict(
        sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
    )
    return sorted_scores


# ══════════════════════════════════════════════
# TARIKA 2 — Collaborative Filtering
# "Tere jaisa banda kya dekha?"
# ══════════════════════════════════════════════
def collaborative_recommendations(user_id: int, items_df, interactions_df, top_n=10):
    """
    Kaise kaam karta hai:
    1. User-Item matrix banao (kaun sa user, kaun si movie, kitni rating)
    2. Is user se milte julte users dhundo
    3. Unki movies suggest karo
    """

    if interactions_df.empty:
        return {}

    # User-Item Matrix banao
    # Rows = Users, Columns = Movies, Values = Ratings
    #
    #          Movie1  Movie2  Movie3
    # User1      5       3       0
    # User2      0       4       5
    # User3      4       0       3
    #
    try:
        matrix = interactions_df.pivot_table(
            index="user_id",
            columns="item_id",
            values="rating",
            fill_value=0  # Na dekhi hui movies = 0
        )
    except Exception:
        return {}

    # Yeh user matrix mein hai?
    if user_id not in matrix.index:
        return {}

    # Users ke beech similarity calculate karo
    user_similarity = cosine_similarity(matrix)
    user_similarity_df = pd.DataFrame(
        user_similarity,
        index=matrix.index,
        columns=matrix.index
    )

    # Is user se similar top 5 users dhundo
    similar_users = (
        user_similarity_df[user_id]
        .drop(user_id)           # Khud ko remove karo
        .sort_values(ascending=False)
        .head(5)
        .index.tolist()
    )

    # User ki apni history
    user_history = set(
        interactions_df[interactions_df["user_id"] == user_id]["item_id"].tolist()
    )

    # Similar users ne jo dekha, woh collect karo
    scores = {}
    for similar_user in similar_users:
        # Similar user ki movies
        similar_user_items = interactions_df[
            interactions_df["user_id"] == similar_user
        ]

        similarity_score = user_similarity_df[user_id][similar_user]

        for _, row in similar_user_items.iterrows():
            item_id = row["item_id"]
            # Already dekhi hui skip karo
            if item_id not in user_history:
                if item_id not in scores:
                    scores[item_id] = 0
                # Rating × Similarity = score
                scores[item_id] += row["rating"] * similarity_score

    # Top N return karo
    sorted_scores = dict(
        sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
    )
    return sorted_scores


# ══════════════════════════════════════════════
# TARIKA 3 — Hybrid (Dono Mix)
# "Content + Collaborative = Best Results"
# ══════════════════════════════════════════════
def hybrid_recommendations(user_id: int, db: Session, top_n=5):
    """
    Final Score = (Content Score × 0.4) + (Collaborative Score × 0.6)

    Kyun 0.4 aur 0.6?
    - Collaborative zyada accurate hota hai jab data ho
    - Content fallback karta hai jab data kam ho
    """

    items_df, interactions_df = load_data(db)

    # Content scores
    content_scores = content_based_recommendations(
        user_id, items_df, interactions_df, top_n=20
    )

    # Collaborative scores
    collab_scores = collaborative_recommendations(
        user_id, items_df, interactions_df, top_n=20
    )

    # ── Normalize karo (0 to 1 ke beech lao) ──
    def normalize(scores):
        if not scores:
            return {}
        max_val = max(scores.values())
        if max_val == 0:
            return scores
        return {k: v / max_val for k, v in scores.items()}

    content_scores = normalize(content_scores)
    collab_scores  = normalize(collab_scores)

    # ── Hybrid Score Calculate karo ──
    all_items = set(content_scores.keys()) | set(collab_scores.keys())
    hybrid_scores = {}

    for item_id in all_items:
        c_score = content_scores.get(item_id, 0)   # Content score (0 agar nahi)
        col_score = collab_scores.get(item_id, 0)  # Collab score (0 agar nahi)

        # Final formula
        hybrid_scores[item_id] = (c_score * 0.4) + (col_score * 0.6)

    # Top N sort karke lo
    top_items = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    # Item details add karo
    results = []
    for item_id, score in top_items:
        item_row = items_df[items_df["item_id"] == item_id]
        if not item_row.empty:
            results.append({
                "item_id": int(item_id),
                "title": item_row.iloc[0]["title"],
                "features": item_row.iloc[0]["features"],
                "score": round(score, 4),
                "reason": _get_reason(item_id, content_scores, collab_scores)
            })

    return results


# ══════════════════════════════════════════════
# COLD START — Naya User
# "Koi history nahi? Popular items dikhao"
# ══════════════════════════════════════════════
def popular_recommendations(db: Session, top_n=5):
    """
    Naye user ke liye — sabse zyada rate ki gayi movies
    """
    items_df, interactions_df = load_data(db)

    if interactions_df.empty:
        # Koi data nahi — pehli 5 movies return karo
        return items_df.head(top_n).to_dict("records")

    # Har movie ki average rating nikalo
    popular = (
        interactions_df.groupby("item_id")["rating"]
        .agg(["mean", "count"])
        .reset_index()
    )
    popular.columns = ["item_id", "avg_rating", "total_ratings"]

    # Sirf woh movies jo kam az kam 10 baar rate hui hon
    popular = popular[popular["total_ratings"] >= 10]
    popular = popular.sort_values("avg_rating", ascending=False).head(top_n)

    # Item details add karo
    results = []
    for _, row in popular.iterrows():
        item_row = items_df[items_df["item_id"] == row["item_id"]]
        if not item_row.empty:
            results.append({
                "item_id": int(row["item_id"]),
                "title": item_row.iloc[0]["title"],
                "features": item_row.iloc[0]["features"],
                "score": round(float(row["avg_rating"]), 4),
                "reason": "popular"
            })

    return results


# ══════════════════════════════════════════════
# HELPER — Reason batao kyun recommend kiya
# ══════════════════════════════════════════════
def _get_reason(item_id, content_scores, collab_scores):
    in_content = item_id in content_scores
    in_collab  = item_id in collab_scores

    if in_content and in_collab:
        return "hybrid"
    elif in_content:
        return "content-based"
    else:
        return "collaborative"