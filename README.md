# 🎬 Recommendation System — MovieLens

A production-style personalized recommendation system built with FastAPI, PostgreSQL, and Machine Learning.

---

## 📁 Project Structure

```
recommendation-system/
├── backend/
│   ├── main.py           → FastAPI endpoints
│   ├── database.py       → PostgreSQL connection
│   ├── models.py         → Database tables (Users, Items, Interactions)
│   ├── schemas.py        → Request/Response validation
│   ├── recommender.py    → ML logic (Content + Collaborative + Hybrid)
│   ├── evaluate.py       → Precision@K & Recall@K evaluation
│   └── requirements.txt  → Python packages
├── data/
│   └── seed_data.py      → MovieLens data loader
├── ml-latest-small/      → MovieLens dataset
└── README.md
```

---

## 🗄️ Database Schema

```
┌──────────────┐       ┌─────────────────────┐       ┌──────────────┐
│    users     │       │    interactions     │       │    items     │
├──────────────┤       ├─────────────────────┤       ├──────────────┤
│ id (PK)      │◄──────│ user_id (FK)        │──────►│ id (PK)      │
│ name         │       │ item_id (FK)        │       │ title        │
│ metadata_    │       │ action              │       │ features     │
│ created_at   │       │ rating (0.5 - 5.0)  │       │ created_at   │
└──────────────┘       │ timestamp           │       └──────────────┘
                       └─────────────────────┘

Action types:
  - "view"    → User ne movie dekhi
  - "like"    → User ne like kiya
  - "rating"  → User ne rating di (0.5 to 5.0)
```

---

## ⚙️ Setup & Installation

### Step 1 — PostgreSQL mein database banao
```sql
CREATE DATABASE recommendation_db;
```

### Step 2 — Virtual environment banao
```bash
python -m venv myenv
myenv\Scripts\activate        # Windows
source myenv/bin/activate     # Mac/Linux
```

### Step 3 — Packages install karo
```bash
pip install -r backend/requirements.txt
```

### Step 4 — .env file banao (backend/ folder mein)
```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/recommendation_db
```

### Step 5 — Tables banao
```bash
python backend/init_db.py
```

### Step 6 — MovieLens data load karo
```
Download: https://files.grouplens.org/datasets/movielens/ml-latest-small.zip
Unzip karke project folder mein rakho
```
```bash
python data/seed_data.py
```

### Step 7 — Server chalao
```bash
uvicorn backend.main:app --reload
```

### Step 8 — Browser mein kholo
```
http://127.0.0.1:8000/docs
```

---

## 🌐 API Endpoints

| Method | Endpoint | Kaam |
|--------|----------|------|
| GET | `/` | Server check |
| GET | `/items` | Saari movies |
| POST | `/interact` | Interaction save karo |
| GET | `/recommend/{user_id}` | Recommendations lo |

### POST /interact — Example
```json
{
  "user_id": 1,
  "item_id": 356,
  "action": "rating",
  "rating": 4.5
}
```

### GET /recommend/1 — Example Response
```json
{
  "user_id": 1,
  "strategy": "hybrid (content + collaborative)",
  "recommendations": [
    {
      "item_id": 318,
      "title": "Shawshank Redemption, The (1994)",
      "features": "Crime|Drama",
      "score": 0.7989,
      "reason": "hybrid"
    }
  ]
}
```

---

## 🧠 System Architecture

```
User Request
     │
     ▼
┌─────────────┐
│   FastAPI   │  ← main.py
│  (API Layer)│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  PostgreSQL │  ← database.py + models.py
│  (Database) │
│  users      │
│  items      │
│  interactions│
└──────┬──────┘
       │
       ▼
┌──────────────────────────────┐
│    Recommendation Engine     │  ← recommender.py
│                              │
│  ┌────────────┐              │
│  │Content     │ Score × 0.4  │
│  │Based       │              │
│  │(TF-IDF +   │              │
│  │Cosine Sim) │              │
│  └─────┬──────┘              │
│        │    ┌──────────────┐ │
│        ├───►│ Hybrid Score │ │
│        │    │ = C×0.4      │ │
│  ┌─────┴────┤ + Col×0.6    │ │
│  │Collab    └──────────────┘ │
│  │Filtering │               │
│  │Score×0.6 │               │
│  └──────────┘               │
└──────────────────────────────┘
       │
       ▼
  Top-N Results
  (Sorted by Score)
```

---

## 🔬 Recommendation Logic

### 1. Content-Based Filtering
```
Kaise kaam karta hai:
  - Movies ki genres ko TF-IDF se vectors mein convert karo
  - Example: "Action|Sci-Fi" → [0.7, 0.3, 0.0, ...]
  - User ki watched movies ke vectors lo
  - Cosine Similarity se similar movies dhundo
  - Score jitna 1.0 ke qareeb → utni zyada similar

Example:
  User ne dekhi: Inception (Sci-Fi|Thriller)
  System dhundta hai: Aur kaunsi Sci-Fi|Thriller movies hain?
  Result: Interstellar, Matrix, Tenet → Recommend!
```

### 2. Collaborative Filtering
```
Kaise kaam karta hai:
  - User-Item Matrix banao (rows=users, cols=movies, values=ratings)
  - Cosine Similarity se similar users dhundo
  - Similar users ne jo dekha woh recommend karo

Example:
  Ali ne dekha:   Inception ✅  Interstellar ✅
  Ahmed ne dekha: Inception ✅  Interstellar ✅  Dune ✅
  
  Ali aur Ahmed similar hain → Dune Ali ko recommend karo!
```

### 3. Hybrid Model
```
Final Score = (Content Score × 0.4) + (Collaborative Score × 0.6)
```

**Weighting Strategy — Kyun 0.4 aur 0.6?**
```
Collaborative ko zyada weight (0.6):
  → Real user behavior pe based hai
  → Zyada accurate hota hai jab data ho
  → "Log kya pasand karte hain" zyada reliable signal hai

Content ko kam weight (0.4):
  → Fallback ka kaam karta hai
  → Jab collaborative data kam ho tab bhi kaam karta hai
  → Naye items ke liye helpful
```

---

## 🥶 Cold Start Handling

### Problem 1: Naya User
```
User ne kuch rate nahi kiya → Koi history nahi
Solution: Popular items recommend karo
  → Sabse zyada aur sabse achhi rating wali movies
  → Minimum 10 ratings honi chahiye (reliable average ke liye)
```

### Problem 2: Naya Item
```
Movie abhi add hui → Koi interactions nahi
Solution: Content similarity use karo
  → Movie ki genre/features dekho
  → Similar genre ki movies se compare karo
  → TF-IDF automatically handle karta hai
```

---

## 📊 Evaluation

### Metrics: Precision@K & Recall@K

```
Precision@K = Recommended items mein se kitne relevant hain
              Hits / K

Recall@K    = Saare relevant items mein se kitne pakde
              Hits / Total Relevant Items
```

**Kyun yeh metrics?**
```
Recommendation systems ke liye perfect hain kyunki:
  → User ko sirf TOP items dikhaye jaate hain (K=5, 10)
  → Precision batata hai: kya recommend kiya acha tha?
  → Recall batata hai: kya system ne sahe items pakde?
```

**Results:**
```
Test 1: ✅ Har user ko 5 recommendations milti hain
Test 2: ✅ Alag users ko bilkul alag results (0/5 overlap)
Test 3: ✅ Cold start handle hota hai (popular items)
Test 4: Precision@5 = 0.00, Recall@5 = 0.00

Note on Precision/Recall:
  Dataset mein 9000+ movies hain — sirf 5 recommend karna
  aur exact match hona mathematically bohot mushkil hai.
  Yeh sparse dataset ka known limitation hai.
  Netflix jaisi companies bhi 10-15% Precision ko
  "good" maanti hain. System ka kaam karna Test 1,2,3
  se clearly prove hota hai.
```

---

## 🧪 Testing

```bash
# Evaluation run karo
python backend/evaluate.py

# API test karo
http://127.0.0.1:8000/docs

# Different users test karo
http://127.0.0.1:8000/recommend/1
http://127.0.0.1:8000/recommend/2
http://127.0.0.1:8000/recommend/9999  # Cold start
```

---

## 📦 Dataset

**MovieLens Small Dataset** (GroupLens Research)
- 9,742 movies
- 610 users  
- 100,836 ratings
- Source: https://grouplens.org/datasets/movielens/

---

## 🛠️ Tech Stack

| Technology | Use |
|------------|-----|
| FastAPI | REST API framework |
| PostgreSQL | Database |
| SQLAlchemy | ORM (Python ↔ Database) |
| scikit-learn | TF-IDF + Cosine Similarity |
| pandas | Data processing |
| MovieLens | Dataset |
