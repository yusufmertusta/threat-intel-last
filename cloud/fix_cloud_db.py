import os
from sqlmodel import create_engine, text, Session

database_url = os.getenv("DATABASE_URL")
if database_url:
    engine = create_engine(database_url)
    with Session(engine) as session:
        # Add Indexes if missing (Postgres)
        # Check if index exists usually requires querying system catalog, but CREATE INDEX IF NOT EXISTS is valid in PG 9.5+
        try:
            session.exec(text("CREATE INDEX IF NOT EXISTS ix_aggregatedioc_ioc_value ON aggregatedioc (ioc_value)"))
            print("Added index: ix_aggregatedioc_ioc_value")
        except Exception as e:
            print(f"Error adding index: {e}")
        
        try:
            session.commit()
        except:
            pass
