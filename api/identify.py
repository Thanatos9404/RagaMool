"""
RagaMool Song Identification API
Handles song identification from various input sources
"""

from http.server import BaseHTTPRequestHandler
import json
import tempfile
import os
from urllib.parse import parse_qs
import traceback

# Import our custom modules
from api.utils.audio_processor import audio_processor


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            # Parse request
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)

            # Handle different content types
            if self.headers.get('Content-Type', '').startswith('multipart/form-data'):
                # Handle file upload
                boundary = self.headers['Content-Type'].split('boundary=')[1]
                result = self._handle_file_upload(post_data, boundary)
            else:
                # Handle JSON data
                data = json.loads(post_data.decode('utf-8'))
                result = self._handle_json_request(data)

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

    def _handle_json_request(self, data):
        """Handle JSON-based requests (URLs, song names)"""
        input_type = data.get('type')

        if input_type == 'youtube_url':
            return self._identify_from_youtube(data['url'])
        elif input_type == 'spotify_url':
            return self._identify_from_spotify(data['url'])
        elif input_type == 'song_name':
            return self._identify_from_name(data['song_name'], data.get('artist_name'))
        else:
            raise ValueError(f"Unsupported input type: {input_type}")

    def _handle_file_upload(self, post_data, boundary):
        """Handle file upload requests"""
        # Simple file parsing (in production, use proper multipart parser)
        # This is a simplified version - you'd want to use a proper library
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
            # Extract file data (simplified)
            file_start = post_data.find(b'\r\n\r\n') + 4
            file_end = post_data.rfind(b'\r\n--' + boundary.encode())
            file_data = post_data[file_start:file_end]

            temp_file.write(file_data)
            temp_file_path = temp_file.name

        try:
            # Process the uploaded file
            result = self._identify_from_file(temp_file_path)
            return result
        finally:
            # Clean up
            try:
                os.unlink(temp_file_path)
            except:
                pass

    def _identify_from_youtube(self, url):
        """Identify song from YouTube URL"""
        try:
            print(f"🎵 Identifying song from YouTube: {url}")

            # Process audio
            input_data = {'type': 'youtube_url', 'url': url}
            result = audio_processor.process_audio_input(input_data)

            # Extract key information
            identification = result.get('identification')
            features = result.get('features')

            response = {
                'success': True,
                'source': 'youtube',
                'audio_length': result.get('audio_length'),
                'features_extracted': bool(features),
                'identification': identification or {
                    'title': 'Unknown',
                    'artist': 'Unknown',
                    'confidence': 0.0,
                    'source': 'fallback'
                },
                'features': {
                    'tempo': features.get('tempo') if features else None,
                    'key_features_extracted': True if features else False
                }
            }

            return response

        except Exception as e:
            print(f"❌ YouTube identification error: {str(e)}")
            raise Exception(f"YouTube identification failed: {str(e)}")

    def _identify_from_spotify(self, url):
        """Identify song from Spotify URL"""
        try:
            # Extract Spotify track ID from URL
            if 'track/' in url:
                track_id = url.split('track/')[-1].split('?')[0]
            else:
                raise ValueError("Invalid Spotify URL format")

            # Use Spotify Web API to get track info
            # Note: You'll need to implement Spotify API integration
            # For now, return a placeholder

            return {
                'success': True,
                'source': 'spotify',
                'identification': {
                    'title': 'Track from Spotify',
                    'artist': 'Various Artist',
                    'spotify_id': track_id,
                    'confidence': 0.9,
                    'source': 'spotify_api'
                },
                'note': 'Spotify integration requires API keys'
            }

        except Exception as e:
            raise Exception(f"Spotify identification failed: {str(e)}")

    def _identify_from_name(self, song_name, artist_name=None):
        """Identify song from name search"""
        try:
            # Search logic would go here
            # For now, return a structured response

            return {
                'success': True,
                'source': 'search',
                'identification': {
                    'title': song_name,
                    'artist': artist_name or 'Unknown Artist',
                    'confidence': 0.7,
                    'source': 'search_query'
                },
                'note': 'Search-based identification - limited accuracy'
            }

        except Exception as e:
            raise Exception(f"Name-based identification failed: {str(e)}")

    def _identify_from_file(self, file_path):
        """Identify song from uploaded file"""
        try:
            print(f"🎵 Identifying song from uploaded file")

            # Process the uploaded audio file
            input_data = {'type': 'file_upload', 'file_path': file_path}
            result = audio_processor.process_audio_input(input_data)

            identification = result.get('identification')
            features = result.get('features')

            response = {
                'success': True,
                'source': 'file_upload',
                'audio_length': result.get('audio_length'),
                'features_extracted': bool(features),
                'identification': identification or {
                    'title': 'Unknown',
                    'artist': 'Unknown',
                    'confidence': 0.0,
                    'source': 'fallback'
                },
                'features': {
                    'tempo': features.get('tempo') if features else None,
                    'spectral_centroid': features.get('spectral_centroid') if features else None,
                    'key_features_extracted': True if features else False
                }
            }

            return response

        except Exception as e:
            print(f"❌ File identification error: {str(e)}")
            raise Exception(f"File identification failed: {str(e)}")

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
