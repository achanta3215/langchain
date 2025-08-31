#!/usr/bin/env python3
"""
Startup script for Claude Bot Manager Flask App
"""

import os
from app import app, init_db

# Set environment variables for development
os.environ['FLASK_ENV'] = 'development'
os.environ['FLASK_DEBUG'] = '1'

# Set encryption key if not set
if not os.environ.get('ENCRYPTION_KEY'):
    os.environ['ENCRYPTION_KEY'] = 'CGT3NeHsxJ3eaZ4h7PyOsQO0Te6lX4K7WFRCLsprFaw='

if __name__ == '__main__':
    with app.app_context():
        init_db()
    
    print("🚀 Starting Claude Bot Manager...")
    print("📝 Access the app at: http://localhost:5001")
    print("🤖 Default bot 'General Assistant' has been created")
    print("⚡ Press Ctrl+C to stop the server")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5001)