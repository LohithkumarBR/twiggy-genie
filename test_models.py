from backend.app.database.connection import engine
from backend.app.database.base import Base

from backend.app.models import Restaurant, Dish

print("Restaurant model:", Restaurant.__tablename__)
print("Dish model:", Dish.__tablename__)

print("\nRegistered tables:")

for table in Base.metadata.tables:
    print(table)

print("\nDatabase engine:", engine.url.database)
print("\nModel imports successful!")