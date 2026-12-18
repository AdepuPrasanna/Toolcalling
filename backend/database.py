
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import make_url

from config import SUPABASE_DB_URL


# =====================================
# DATABASE CONNECTION
# =====================================

db_url = make_url(SUPABASE_DB_URL.strip())

# Use psycopg driver
if db_url.drivername in ("postgresql", "postgres"):
    db_url = db_url.set(drivername="postgresql+psycopg")


# Create database engine
engine = create_engine(
    db_url,
    pool_pre_ping=True,
    pool_recycle=300
)


# =====================================
# TEST DATABASE CONNECTION
# =====================================

def test_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT version()")
        )

        return result.scalar()


# =====================================
# GET ALL TABLES AND COLUMNS
# =====================================

def get_table_metadata():

    inspector = inspect(engine)

    tables = inspector.get_table_names(
        schema="public"
    )

    metadata = {}

    for table in tables:

        columns = inspector.get_columns(
            table,
            schema="public"
        )

        metadata[table] = [
            {
                "name": column["name"],
                "type": str(column["type"])
            }
            for column in columns
        ]

    return metadata
