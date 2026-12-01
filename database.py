import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base

#Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///tasks.db"
)

# Create database engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

# Configure session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def init_db() -> None:
    """Create database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)
