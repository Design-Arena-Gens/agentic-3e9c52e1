from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import requests
from urllib.parse import urlparse, parse_qs

app = Flask(__name__)
CORS(app)

def extract_video_id(url):
    """Extract YouTube video ID from various URL formats"""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
        r'youtube\.com\/watch\?.*v=([^&\n?#]+)',
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    # If it's already just an ID
    if re.match(r'^[A-Za-z0-9_-]{11}$', url):
        return url

    return None

def get_youtube_comments(video_id, max_results=100):
    """Fetch comments from YouTube using a scraping approach"""
    try:
        # Using youtube-comment-downloader approach
        import googleapiclient.discovery
        import googleapiclient.errors

        # This is a fallback - we'll use yt-dlp instead
        import yt_dlp

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
            'skip_download': True,
        }

        url = f'https://www.youtube.com/watch?v={video_id}'

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        # Get comments using yt-dlp
        ydl_opts['getcomments'] = True
        ydl_opts['extract_flat'] = False

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        comments = []
        if 'comments' in info and info['comments']:
            for comment in info['comments'][:max_results]:
                comments.append({
                    'author': comment.get('author', 'Unknown'),
                    'text': comment.get('text', ''),
                    'likes': comment.get('like_count', 0),
                    'timestamp': comment.get('timestamp', 0),
                    'id': comment.get('id', ''),
                    'replies': comment.get('replies', [])
                })

        return {
            'video_id': video_id,
            'video_title': info.get('title', ''),
            'video_author': info.get('uploader', ''),
            'comment_count': len(comments),
            'comments': comments
        }

    except Exception as e:
        return {'error': str(e)}

@app.route('/')
def home():
    return jsonify({
        'status': 'ok',
        'message': 'YouTube Comments API',
        'endpoints': {
            '/api/comments': 'GET - Fetch comments for a YouTube video',
        },
        'usage': {
            'url': '/api/comments?url=https://www.youtube.com/watch?v=VIDEO_ID',
            'video_id': '/api/comments?video_id=VIDEO_ID',
            'max_results': '/api/comments?video_id=VIDEO_ID&max_results=50'
        }
    })

@app.route('/api/comments', methods=['GET'])
def get_comments():
    url = request.args.get('url')
    video_id = request.args.get('video_id')
    max_results = int(request.args.get('max_results', 100))

    if not url and not video_id:
        return jsonify({
            'error': 'Please provide either "url" or "video_id" parameter'
        }), 400

    if url:
        video_id = extract_video_id(url)
        if not video_id:
            return jsonify({
                'error': 'Invalid YouTube URL'
            }), 400

    result = get_youtube_comments(video_id, max_results)

    if 'error' in result:
        return jsonify(result), 500

    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
