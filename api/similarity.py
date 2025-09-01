"""
RagaMool Similarity Analysis API
Performs plagiarism detection and similarity analysis
"""

from http.server import BaseHTTPRequestHandler
import json
import tempfile
import os
import traceback

# Import our custom modules
from api.utils.audio_processor import audio_processor
from api.utils.similarity_engine import similarity_engine


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            # Parse request
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            # Perform similarity analysis
            result = self._analyze_similarity(data)

            # Send successful response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()

            self.wfile.write(json.dumps(result).encode('utf-8'))

        except Exception as e:
            self._send_error(500, f"Server error: {str(e)}")

    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def _analyze_similarity(self, data):
        """Perform comprehensive similarity analysis"""
        try:
            print("🔍 Starting similarity analysis...")

            # Extract input information
            input_type = data.get('type')
            query_metadata = data.get('metadata', {})

            # Process audio input to extract features
            if 'features' in data:
                # Features already provided
                query_features = data['features']
                print("✅ Using provided features")
            else:
                # Need to process audio input
                print(f"🎵 Processing {input_type} input...")

                if input_type == 'youtube_url':
                    input_data = {'type': 'youtube_url', 'url': data['url']}
                elif input_type == 'file_path':
                    input_data = {'type': 'file_upload', 'file_path': data['file_path']}
                else:
                    raise ValueError(f"Unsupported input type for similarity: {input_type}")

                # Process audio and extract features
                audio_result = audio_processor.process_audio_input(input_data)
                query_features = audio_result.get('features')

                if not query_features:
                    raise Exception("Failed to extract audio features")

                # Update metadata with identification if available
                if audio_result.get('identification'):
                    query_metadata.update(audio_result['identification'])

            print("🧮 Computing similarities with reference database...")

            # Perform plagiarism analysis
            analysis_result = similarity_engine.perform_plagiarism_analysis(
                query_features,
                query_metadata
            )

            # Format response
            response = {
                'success': True,
                'analysis': analysis_result,
                'summary': {
                    'total_matches': analysis_result['matches_found'],
                    'high_similarity_count': len(analysis_result['similarity_analysis']['high_similarity_matches']),
                    'possible_inspiration_count': len(
                        analysis_result['similarity_analysis']['possible_inspiration_matches']),
                    'verdict': analysis_result['plagiarism_verdict']['verdict'],
                    'confidence': analysis_result['plagiarism_verdict']['confidence'],
                    'risk_level': analysis_result['plagiarism_verdict']['risk_level']
                },
                'top_matches': analysis_result['top_matches'][:3],  # Top 3 for quick display
                'methodology': analysis_result['methodology']
            }

            print(f"✅ Analysis complete - {response['summary']['verdict']}")

            return response

        except Exception as e:
            print(f"❌ Similarity analysis error: {str(e)}")
            raise Exception(f"Similarity analysis failed: {str(e)}")

    def _send_error(self, code, message):
        """Send error response"""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        error_response = {
            'success': False,
            'error': message,
            'traceback': traceback.format_exc() if code == 500 else None
        }

        self.wfile.write(json.dumps(error_response).encode('utf-8'))
