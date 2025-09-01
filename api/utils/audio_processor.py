"""
RagaMool Audio Processing Engine
Handles audio feature extraction, similarity computation, and song identification
"""

import librosa
import numpy as np
import requests
import tempfile
import os
from scipy.spatial.distance import cosine
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
from pydub import AudioSegment
import yt_dlp
from typing import Tuple, Dict, List, Optional
import json


class AudioProcessor:
    """Core audio processing engine for RagaMool"""

    def __init__(self):
        self.sample_rate = 22050
        self.hop_length = 512
        self.n_mfcc = 13
        self.n_chroma = 12

    def download_youtube_audio(self, url: str) -> str:
        """Download audio from YouTube URL"""
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                output_path = os.path.join(temp_dir, "audio.%(ext)s")

                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': output_path,
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'wav',
                        'preferredquality': '192',
                    }],
                    'quiet': True,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                # Find the downloaded file
                audio_file = os.path.join(temp_dir, "audio.wav")
                if os.path.exists(audio_file):
                    return audio_file

        except Exception as e:
            raise Exception(f"Failed to download YouTube audio: {str(e)}")

    def preprocess_audio(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """Load and preprocess audio file"""
        try:
            # Load audio file
            y, sr = librosa.load(audio_path, sr=self.sample_rate, mono=True)

            # Normalize audio
            y = librosa.util.normalize(y)

            # Trim silence
            y, _ = librosa.effects.trim(y, top_db=20)

            return y, sr

        except Exception as e:
            raise Exception(f"Audio preprocessing failed: {str(e)}")

    def extract_features(self, y: np.ndarray, sr: int) -> Dict:
        """Extract comprehensive audio features"""
        try:
            features = {}

            # 1. Chroma features (12-dimensional)
            chroma = librosa.feature.chroma_stft(y=y, sr=sr, hop_length=self.hop_length)
            features['chroma'] = np.mean(chroma.T, axis=0)
            features['chroma_std'] = np.std(chroma.T, axis=0)

            # 2. MFCC features (13-dimensional)
            mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=self.n_mfcc, hop_length=self.hop_length)
            features['mfcc'] = np.mean(mfcc.T, axis=0)
            features['mfcc_std'] = np.std(mfcc.T, axis=0)

            # 3. Tempo and beat features
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
            features['tempo'] = tempo
            features['beats_per_second'] = len(beats) / (len(y) / sr)

            # 4. Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            features['spectral_centroid'] = np.mean(spectral_centroids)
            features['spectral_centroid_std'] = np.std(spectral_centroids)

            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            features['spectral_rolloff'] = np.mean(spectral_rolloff)

            # 5. Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            features['zcr'] = np.mean(zcr)
            features['zcr_std'] = np.std(zcr)

            # 6. Root Mean Square Energy
            rms = librosa.feature.rms(y=y)[0]
            features['rms'] = np.mean(rms)
            features['rms_std'] = np.std(rms)

            # 7. Full chroma and MFCC sequences for DTW
            features['chroma_sequence'] = chroma.T
            features['mfcc_sequence'] = mfcc.T

            return features

        except Exception as e:
            raise Exception(f"Feature extraction failed: {str(e)}")

    def compute_similarity(self, features1: Dict, features2: Dict) -> Dict:
        """Compute similarity between two audio feature sets"""
        try:
            similarities = {}

            # 1. Chroma similarity (melody/harmony)
            chroma_sim = 1 - cosine(features1['chroma'], features2['chroma'])
            similarities['chroma_similarity'] = max(0, chroma_sim)

            # 2. MFCC similarity (timbre/texture)
            mfcc_sim = 1 - cosine(features1['mfcc'], features2['mfcc'])
            similarities['mfcc_similarity'] = max(0, mfcc_sim)

            # 3. Tempo similarity
            tempo_diff = abs(features1['tempo'] - features2['tempo'])
            tempo_sim = max(0, 1 - (tempo_diff / 180))  # Normalize by max BPM
            similarities['tempo_similarity'] = tempo_sim

            # 4. Spectral similarity
            spec_diff = abs(features1['spectral_centroid'] - features2['spectral_centroid'])
            spec_sim = max(0, 1 - (spec_diff / 8000))  # Normalize by typical range
            similarities['spectral_similarity'] = spec_sim

            # 5. Combined weighted similarity
            weights = {
                'chroma': 0.4,  # Melody is most important
                'mfcc': 0.3,  # Timbre second
                'tempo': 0.2,  # Rhythm third
                'spectral': 0.1  # Spectral least
            }

            combined_sim = (
                    weights['chroma'] * similarities['chroma_similarity'] +
                    weights['mfcc'] * similarities['mfcc_similarity'] +
                    weights['tempo'] * similarities['tempo_similarity'] +
                    weights['spectral'] * similarities['spectral_similarity']
            )

            similarities['combined_similarity'] = combined_sim

            return similarities

        except Exception as e:
            raise Exception(f"Similarity computation failed: {str(e)}")

    def dynamic_time_warping(self, seq1: np.ndarray, seq2: np.ndarray) -> Tuple[float, List]:
        """
        Compute Dynamic Time Warping distance and alignment path
        For detailed temporal alignment between audio sequences
        """
        try:
            from scipy.spatial.distance import euclidean

            n, m = len(seq1), len(seq2)

            # Create cost matrix
            dtw_matrix = np.full((n + 1, m + 1), np.inf)
            dtw_matrix[0, 0] = 0

            # Fill DTW matrix
            for i in range(1, n + 1):
                for j in range(1, m + 1):
                    cost = euclidean(seq1[i - 1], seq2[j - 1])
                    dtw_matrix[i, j] = cost + min(
                        dtw_matrix[i - 1, j],  # insertion
                        dtw_matrix[i, j - 1],  # deletion
                        dtw_matrix[i - 1, j - 1]  # match
                    )

            # Backtrack to find alignment path
            path = []
            i, j = n, m
            while i > 0 and j > 0:
                path.append((i - 1, j - 1))

                # Find minimum of three predecessors
                candidates = [
                    (dtw_matrix[i - 1, j - 1], (i - 1, j - 1)),
                    (dtw_matrix[i - 1, j], (i - 1, j)),
                    (dtw_matrix[i, j - 1], (i, j - 1))
                ]
                _, (i, j) = min(candidates)

            path.reverse()

            # Normalized DTW distance
            dtw_distance = dtw_matrix[n, m] / (n + m)
            dtw_similarity = max(0, 1 - (dtw_distance / 10))  # Normalize

            return dtw_similarity, path

        except Exception as e:
            print(f"DTW computation failed: {str(e)}")
            return 0.0, []

    def identify_song_via_api(self, audio_path: str) -> Optional[Dict]:
        """Identify song using external APIs (ACRCloud/Audd.io)"""
        try:
            # Try Audd.io API (free tier available)
            api_token = os.getenv('AUDD_API_TOKEN')
            if not api_token:
                print("⚠️ No API token found, skipping external identification")
                return None

            with open(audio_path, 'rb') as f:
                files = {'file': f}
                data = {'api_token': api_token, 'return': 'apple_music,spotify'}

                response = requests.post(
                    'https://api.audd.io/',
                    files=files,
                    data=data,
                    timeout=30
                )

            if response.status_code == 200:
                result = response.json()
                if result.get('status') == 'success' and result.get('result'):
                    song_info = result['result']
                    return {
                        'title': song_info.get('title'),
                        'artist': song_info.get('artist'),
                        'album': song_info.get('album'),
                        'release_date': song_info.get('release_date'),
                        'confidence': 0.95,  # API confidence is usually high
                        'source': 'audd.io',
                        'external_ids': {
                            'spotify': song_info.get('spotify', {}).get('external_urls', {}).get('spotify'),
                            'apple_music': song_info.get('apple_music', {}).get('url')
                        }
                    }

            return None

        except Exception as e:
            print(f"API identification failed: {str(e)}")
            return None

    def process_audio_input(self, input_data: Dict) -> Dict:
        """
        Main processing pipeline for audio input
        Handles different input types and returns processed features
        """
        try:
            temp_file = None

            # Handle different input types
            if input_data.get('type') == 'youtube_url':
                temp_file = self.download_youtube_audio(input_data['url'])
            elif input_data.get('type') == 'file_upload':
                temp_file = input_data['file_path']
            elif input_data.get('type') == 'recording':
                temp_file = input_data['file_path']
            else:
                raise ValueError("Unsupported input type")

            # Preprocess audio
            y, sr = self.preprocess_audio(temp_file)

            # Extract features
            features = self.extract_features(y, sr)

            # Try external song identification
            identification = self.identify_song_via_api(temp_file)

            result = {
                'features': features,
                'identification': identification,
                'audio_length': len(y) / sr,
                'sample_rate': sr
            }

            # Clean up temporary file if we created it
            if input_data.get('type') == 'youtube_url' and temp_file:
                try:
                    os.unlink(temp_file)
                except:
                    pass

            return result

        except Exception as e:
            raise Exception(f"Audio processing pipeline failed: {str(e)}")


# Global processor instance
audio_processor = AudioProcessor()
