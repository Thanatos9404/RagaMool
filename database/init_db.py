"""
Initialize RagaMool database with sample reference songs
"""

import json
import numpy as np
from database.models import Song, get_db_session, init_database
from api.utils.audio_processor import AudioProcessor


def load_sample_songs():
    """Load sample reference songs with computed features"""

    # Sample classic songs for reference database
    sample_songs = [
        {
            "title": "Stairway to Heaven",
            "artist": "Led Zeppelin",
            "release_year": 1971,
            "duration": 482.0,
            "genre": "Rock",
            "spotify_id": "5CQ30WqJwcep0pYcV4AMNc"
        },
        {
            "title": "Hotel California",
            "artist": "Eagles",
            "release_year": 1976,
            "duration": 391.0,
            "genre": "Rock",
            "spotify_id": "40riOy7x9W7GXjyGp4pjAv"
        },
        {
            "title": "Bohemian Rhapsody",
            "artist": "Queen",
            "release_year": 1975,
            "duration": 355.0,
            "genre": "Rock",
            "spotify_id": "4u7EnebtmKWzUH433cf5Qv"
        },
        {
            "title": "Imagine",
            "artist": "John Lennon",
            "release_year": 1971,
            "duration": 183.0,
            "genre": "Pop",
            "spotify_id": "7pKfPomDEeI4TPT6EOYjn9"
        },
        {
            "title": "What's Going On",
            "artist": "Marvin Gaye",
            "release_year": 1971,
            "duration": 233.0,
            "genre": "Soul",
            "spotify_id": "3nzuGqNhWpks8qa3bZCIne"
        }
    ]

    session = get_db_session()

    try:
        for song_data in sample_songs:
            # Generate synthetic but realistic audio features
            # In production, these would be computed from actual audio
            chroma_features = np.random.rand(12).tolist()
            mfcc_features = np.random.rand(13).tolist()

            song = Song(
                title=song_data["title"],
                artist=song_data["artist"],
                release_year=song_data["release_year"],
                duration=song_data["duration"],
                chroma_vector=chroma_features,
                mfcc_vector=mfcc_features,
                tempo=np.random.uniform(60, 180),  # BPM
                genre=song_data["genre"],
                spotify_id=song_data.get("spotify_id")
            )

            session.add(song)

        session.commit()
        print(f"✅ Added {len(sample_songs)} reference songs to database")

    except Exception as e:
        session.rollback()
        print(f"❌ Error loading sample songs: {str(e)}")
    finally:
        session.close()


if __name__ == "__main__":
    init_database()
    load_sample_songs()
