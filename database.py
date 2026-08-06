import os

from sqlmodel import Session, create_engine

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/butcher_shop"
)

engine = create_engine(DATABASE_URL)


# FastAPI dependency: yields a session per request, closes it when the request ends
def get_session():
    with Session(engine) as session:
        yield session
