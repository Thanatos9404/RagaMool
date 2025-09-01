"""
RagaMool Database Models
PostgreSQL with pgvector for similarity search
"""

import os
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pgvector.sqlalchemy import Vector
from datetime import datetime
import numpy as np

Base = declarative_base()


class Song(Base):
    """Reference songs database with pre-computed audio features"""
    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    artist = Column(String, nullable=False, index=True)
    release_year = Column(Integer, nullable=False, index=True)
    duration = Column(Float)  # in seconds

    # Audio fingerprints and features
    chroma_vector = Column(Vector(12))  # 12-dimensional chroma
    mfcc_vector = Column(Vector(13))  # 13 MFCC coefficients
    tempo = Column(Float)
    key_signature = Column(String)

    # Metadata
    spotify_id = Column(String, unique=True)
    youtube_id = Column(String)
    genre = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Song(title='{self.title}', artist='{self.artist}', year={self.release_year})>"


class SimilarityResult(Base):
    """Store similarity analysis results"""
    __tablename__ = "similarity_results"

    id = Column(Integer, primary_key=True, index=True)
    query_song_title = Column(String, nullable=False)
    query_song_artist = Column(String, nullable=False)

    reference_song_id = Column(Integer, nullable=False)
    similarity_score = Column(Float, nullable=False)
    similarity_type = Column(String)  # 'chroma', 'mfcc', 'combined'

    # Evidence data
    matched_segments = Column(Text)  # JSON string of time segments
    confidence = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)


# Database connection
def get_database_url():
    """Get database URL from environment variables"""
    if os.getenv("POSTGRES_URL"):
        return os.getenv("POSTGRES_URL")
    return "postgresql://user:password@localhost:5432/ragamool"


def create_db_engine():
    """Create SQLAlchemy engine with pgvector support"""
    database_url = get_database_url()

    engine = create_engine(
        database_url,
        pool_size=10,
        max_overflow=20,
        pool_recycle=300
    )

    # Enable pgvector extension
    with engine.connect() as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.commit()

    return engine


def get_db_session():
    """Get database session"""
    engine = create_db_engine()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def init_database():
    """Initialize database tables"""
    engine = create_db_engine()
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully")


if __name__ == "__main__":
    init_database()
