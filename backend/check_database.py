from sqlalchemy import inspect, text
from app.database import engine

try:
    with engine.connect() as conn:
        tables = inspect(engine).get_table_names()

        print("\nDATABASE TABLE RECORD COUNTS")
        print("-" * 40)

        for table in tables:
            query = text(f"SELECT COUNT(*) FROM `{table}`")
            count = conn.execute(query).scalar()

            print(f"{table}: {count} records")

        print("-" * 40)
        print(f"Total tables: {len(tables)}")

except Exception as error:
    print("Database error:", error)