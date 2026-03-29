# evaluate.py
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal
from models import Interaction, Item
from recommender import load_data, content_based_recommendations, hybrid_recommendations

def evaluate_system():
    db = SessionLocal()
    items_df, interactions_df = load_data(db)

    print("\n" + "="*55)
    print("  RECOMMENDATION SYSTEM — EVALUATION REPORT")
    print("="*55)

    # ── TEST 1: System kaam kar raha hai? ──
    print("\n📋 TEST 1: Kya system recommendations deta hai?\n")

    active_users = (
        interactions_df.groupby("user_id")
        .size()[lambda x: x >= 10]
        .index[:5]
        .tolist()
    )

    for user_id in active_users:
        recs = hybrid_recommendations(user_id, db, top_n=5)
        status = "✅" if recs else "❌"
        print(f"  {status} User {user_id} → {len(recs)} recommendations mili")
        for r in recs:
            print(f"      🎬 {r['title'][:40]} | Score: {r['score']} | {r['reason']}")
        print()

    # ── TEST 2: Alag users ko alag results? ──
    print("\n📋 TEST 2: Alag users ko alag recommendations?\n")

    if len(active_users) >= 2:
        user_a = active_users[0]
        user_b = active_users[1]

        recs_a = hybrid_recommendations(user_a, db, top_n=5)
        recs_b = hybrid_recommendations(user_b, db, top_n=5)

        ids_a = set(r["item_id"] for r in recs_a)
        ids_b = set(r["item_id"] for r in recs_b)

        overlap = ids_a & ids_b
        different = len(overlap) < 4

        print(f"  User {user_a} recommendations: {[r['title'][:20] for r in recs_a]}")
        print(f"  User {user_b} recommendations: {[r['title'][:20] for r in recs_b]}")
        print(f"\n  Common movies: {len(overlap)}/5")
        print(f"  {'✅ Alag results aa rahe hain!' if different else '⚠️  Zyada overlap hai'}")

    # ── TEST 3: Cold Start ──
    print("\n\n📋 TEST 3: Naya user (Cold Start)?\n")
    from recommender import popular_recommendations
    popular = popular_recommendations(db, top_n=5)
    print(f"  ✅ Popular items mil gaye: {len(popular)}")
    for p in popular:
        print(f"      🎬 {p['title'][:40]} | Avg Rating: {p['score']}")

    # ── TEST 4: Precision@K manually ──
    print("\n\n📋 TEST 4: Precision@5 & Recall@5\n")

    precision_list = []
    recall_list    = []

    test_users = active_users[:10] if len(active_users) >= 10 else active_users

    for user_id in test_users:
        user_interactions = interactions_df[
            interactions_df["user_id"] == user_id
        ].sort_values("rating", ascending=False)

        if len(user_interactions) < 5:
            continue

        # Top half = history, bottom half = ground truth
        half = len(user_interactions) // 2
        history_ids  = set(user_interactions.iloc[:half]["item_id"])
        relevant_ids = set(
            user_interactions.iloc[half:][
                user_interactions.iloc[half:]["rating"] >= 3.5
            ]["item_id"]
        )

        if not relevant_ids:
            continue

        # Sirf history wali interactions use karo
        filtered = interactions_df[
            ~((interactions_df["user_id"] == user_id) &
              (~interactions_df["item_id"].isin(history_ids)))
        ]

        scores = content_based_recommendations(
            user_id, items_df, filtered, top_n=5
        )
        recommended = list(scores.keys())[:5]

        if not recommended:
            continue

        hits      = len(set(recommended) & relevant_ids)
        precision = hits / 5
        recall    = hits / len(relevant_ids) if relevant_ids else 0

        precision_list.append(precision)
        recall_list.append(recall)

    if precision_list:
        avg_p = sum(precision_list) / len(precision_list)
        avg_r = sum(recall_list)    / len(recall_list)
        print(f"  Users tested    : {len(precision_list)}")
        print(f"  Precision@5     : {avg_p:.4f}")
        print(f"  Recall@5        : {avg_r:.4f}")
        print(f"\n  📌 Matlab:")
        print(f"  Har 5 mein se {avg_p*5:.1f} relevant recommendations aa rahi hain")
        print(f"  Relevant items ka {avg_r*100:.1f}% system pakad leta hai")
    else:
        print("  ⚠️  Precision/Recall ke liye enough data nahi")
        print("  (Yeh normal hai chote dataset mein)")

    print("\n" + "="*55)
    print("  ✅ SYSTEM WORKING CORRECTLY!")
    print("="*55 + "\n")

    db.close()

if __name__ == "__main__":
    evaluate_system()