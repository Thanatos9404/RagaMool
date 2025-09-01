"""
RagaMool Similarity Detection Engine
Advanced similarity analysis with evidence generation
"""

import numpy as np
from typing import List, Dict, Tuple
from database.models import Song, SimilarityResult, get_db_session
from sqlalchemy import and_
import json
from api.utils.audio_processor import audio_processor


class SimilarityEngine:
    """Advanced similarity detection and plagiarism analysis"""

    def __init__(self):
        self.similarity_thresholds = {
            'high_copy': 0.85,
            'possible_inspiration': 0.70,
            'unlikely': 0.70
        }

    def find_similar_songs(self, query_features: Dict, max_results: int = 10) -> List[Dict]:
        """
        Find similar songs from reference database using vector similarity
        """
        session = get_db_session()

        try:
            # Extract query vectors
            query_chroma = np.array(query_features['chroma'])
            query_mfcc = np.array(query_features['mfcc'])

            # Query database for songs (filter by older release dates if known)
            songs = session.query(Song).all()

            results = []

            for song in songs:
                try:
                    # Get stored feature vectors
                    db_chroma = np.array(song.chroma_vector)
                    db_mfcc = np.array(song.mfcc_vector)

                    # Compute similarities
                    chroma_sim = 1 - np.dot(query_chroma, db_chroma) / (
                            np.linalg.norm(query_chroma) * np.linalg.norm(db_chroma)
                    )
                    chroma_sim = max(0, min(1, chroma_sim))

                    mfcc_sim = 1 - np.dot(query_mfcc, db_mfcc) / (
                            np.linalg.norm(query_mfcc) * np.linalg.norm(db_mfcc)
                    )
                    mfcc_sim = max(0, min(1, mfcc_sim))

                    # Combined similarity with weights
                    combined_sim = (0.6 * chroma_sim) + (0.4 * mfcc_sim)

                    # Tempo similarity
                    tempo_sim = 1 - abs(query_features.get('tempo', 120) - (song.tempo or 120)) / 180
                    tempo_sim = max(0, tempo_sim)

                    # Final weighted score
                    final_score = (0.7 * combined_sim) + (0.3 * tempo_sim)

                    if final_score > 0.3:  # Only include reasonable matches
                        results.append({
                            'song_id': song.id,
                            'title': song.title,
                            'artist': song.artist,
                            'release_year': song.release_year,
                            'similarity_score': final_score,
                            'chroma_similarity': chroma_sim,
                            'mfcc_similarity': mfcc_sim,
                            'tempo_similarity': tempo_sim,
                            'genre': song.genre,
                            'spotify_id': song.spotify_id
                        })

                except Exception as e:
                    print(f"Error processing song {song.id}: {str(e)}")
                    continue

            # Sort by similarity score
            results.sort(key=lambda x: x['similarity_score'], reverse=True)

            return results[:max_results]

        except Exception as e:
            raise Exception(f"Similarity search failed: {str(e)}")
        finally:
            session.close()

    def analyze_temporal_alignment(self, query_features: Dict, reference_features: Dict) -> Dict:
        """
        Analyze temporal alignment between query and reference using DTW
        """
        try:
            if 'chroma_sequence' not in query_features or 'chroma_sequence' not in reference_features:
                return {'dtw_similarity': 0.0, 'aligned_segments': []}

            query_seq = query_features['chroma_sequence']
            ref_seq = reference_features['chroma_sequence']

            # Limit sequence length for performance
            max_len = 1000
            if len(query_seq) > max_len:
                query_seq = query_seq[:max_len]
            if len(ref_seq) > max_len:
                ref_seq = ref_seq[:max_len]

            # Compute DTW alignment
            dtw_sim, alignment_path = audio_processor.dynamic_time_warping(query_seq, ref_seq)

            # Extract significant aligned segments
            aligned_segments = []
            if alignment_path:
                # Group consecutive alignments into segments
                current_segment = None
                segment_threshold = 10  # Minimum segment length

                for i, (q_idx, r_idx) in enumerate(alignment_path):
                    if current_segment is None:
                        current_segment = {
                            'query_start': q_idx,
                            'query_end': q_idx,
                            'reference_start': r_idx,
                            'reference_end': r_idx,
                            'length': 1
                        }
                    elif abs(q_idx - current_segment['query_end']) <= 2:
                        # Extend current segment
                        current_segment['query_end'] = q_idx
                        current_segment['reference_end'] = r_idx
                        current_segment['length'] += 1
                    else:
                        # Start new segment
                        if current_segment['length'] >= segment_threshold:
                            aligned_segments.append(current_segment)

                        current_segment = {
                            'query_start': q_idx,
                            'query_end': q_idx,
                            'reference_start': r_idx,
                            'reference_end': r_idx,
                            'length': 1
                        }

                # Add final segment
                if current_segment and current_segment['length'] >= segment_threshold:
                    aligned_segments.append(current_segment)

            return {
                'dtw_similarity': dtw_sim,
                'aligned_segments': aligned_segments[:5],  # Top 5 segments
                'total_aligned_length': sum(seg['length'] for seg in aligned_segments)
            }

        except Exception as e:
            print(f"Temporal alignment analysis failed: {str(e)}")
            return {'dtw_similarity': 0.0, 'aligned_segments': []}

    def generate_similarity_evidence(self, query_features: Dict, matches: List[Dict]) -> Dict:
        """
        Generate detailed evidence for similarity claims
        """
        evidence = {
            'high_similarity_matches': [],
            'possible_inspiration_matches': [],
            'analysis_summary': {
                'total_matches_found': len(matches),
                'high_confidence_matches': 0,
                'medium_confidence_matches': 0,
                'methodology': 'Chroma + MFCC feature analysis with DTW alignment'
            }
        }

        for match in matches:
            similarity_score = match['similarity_score']

            # Categorize match
            if similarity_score >= self.similarity_thresholds['high_copy']:
                category = 'high_copy'
                evidence['analysis_summary']['high_confidence_matches'] += 1
            elif similarity_score >= self.similarity_thresholds['possible_inspiration']:
                category = 'possible_inspiration'
                evidence['analysis_summary']['medium_confidence_matches'] += 1
            else:
                continue  # Skip low-confidence matches

            # Create evidence entry
            evidence_entry = {
                'reference_song': {
                    'title': match['title'],
                    'artist': match['artist'],
                    'release_year': match['release_year'],
                    'genre': match.get('genre'),
                    'spotify_id': match.get('spotify_id')
                },
                'similarity_metrics': {
                    'overall_score': round(similarity_score, 3),
                    'chroma_similarity': round(match['chroma_similarity'], 3),
                    'mfcc_similarity': round(match['mfcc_similarity'], 3),
                    'tempo_similarity': round(match['tempo_similarity'], 3)
                },
                'category': category,
                'confidence_level': 'High' if similarity_score >= 0.85 else 'Medium',
                'evidence_strength': self._calculate_evidence_strength(match)
            }

            # Add to appropriate category
            if category == 'high_copy':
                evidence['high_similarity_matches'].append(evidence_entry)
            else:
                evidence['possible_inspiration_matches'].append(evidence_entry)

        return evidence

    def _calculate_evidence_strength(self, match: Dict) -> str:
        """Calculate evidence strength based on multiple factors"""
        score = match['similarity_score']
        chroma_sim = match['chroma_similarity']
        mfcc_sim = match['mfcc_similarity']

        # Multiple high similarities indicate strong evidence
        high_similarities = sum([
            1 for sim in [score, chroma_sim, mfcc_sim]
            if sim >= 0.8
        ])

        if high_similarities >= 2 and score >= 0.85:
            return 'Very Strong'
        elif high_similarities >= 1 and score >= 0.75:
            return 'Strong'
        elif score >= 0.70:
            return 'Moderate'
        else:
            return 'Weak'

    def perform_plagiarism_analysis(self, query_features: Dict, query_metadata: Dict = None) -> Dict:
        """
        Complete plagiarism analysis pipeline
        """
        try:
            print("🔍 Starting similarity analysis...")

            # Find similar songs
            similar_songs = self.find_similar_songs(query_features, max_results=15)

            print(f"📊 Found {len(similar_songs)} potential matches")

            # Generate evidence
            evidence = self.generate_similarity_evidence(query_features, similar_songs)

            # Create final analysis result
            analysis_result = {
                'query_metadata': query_metadata or {},
                'similarity_analysis': evidence,
                'matches_found': len(similar_songs),
                'top_matches': similar_songs[:5],
                'plagiarism_verdict': self._determine_plagiarism_verdict(evidence),
                'analysis_timestamp': str(np.datetime64('now')),
                'methodology': {
                    'feature_extraction': 'Librosa (Chroma, MFCC, Tempo)',
                    'similarity_computation': 'Cosine similarity with weighted features',
                    'temporal_alignment': 'Dynamic Time Warping (DTW)',
                    'confidence_thresholds': self.similarity_thresholds
                }
            }

            return analysis_result

        except Exception as e:
            raise Exception(f"Plagiarism analysis failed: {str(e)}")

    def _determine_plagiarism_verdict(self, evidence: Dict) -> Dict:
        """Determine overall plagiarism verdict"""
        high_matches = len(evidence['high_similarity_matches'])
        medium_matches = len(evidence['possible_inspiration_matches'])

        if high_matches > 0:
            verdict = "Highly likely copied"
            confidence = "High"
            explanation = f"Found {high_matches} songs with >85% similarity"
        elif medium_matches > 2:
            verdict = "Possibly inspired by multiple sources"
            confidence = "Medium"
            explanation = f"Found {medium_matches} songs with 70-85% similarity"
        elif medium_matches > 0:
            verdict = "Possibly inspired"
            confidence = "Medium"
            explanation = f"Found {medium_matches} songs with moderate similarity"
        else:
            verdict = "Unlikely to be copied"
            confidence = "High"
            explanation = "No significant similarities found with reference database"

        return {
            'verdict': verdict,
            'confidence': confidence,
            'explanation': explanation,
            'risk_level': 'High' if high_matches > 0 else 'Medium' if medium_matches > 0 else 'Low'
        }


# Global similarity engine instance
similarity_engine = SimilarityEngine()
