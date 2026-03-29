import sys
import os

# Yeh line Python ko batati hai ke models.py kahan hai
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from database import engine, Base
import models

print("Tables bana raha hun...")
Base.metadata.create_all(bind=engine)
print("✅ Done! users, items, interactions tables ban gayi.")