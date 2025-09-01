#!/bin/bash

echo "🚀 Deploying RagaMool to Vercel..."

# Install dependencies
echo "📦 Installing dependencies..."
cd frontend && npm install
cd .. && pip install -r requirements.txt

# Initialize database
echo "🗄️ Setting up database..."
python database/init_db.py

# Deploy to Vercel
echo "☁️ Deploying to Vercel..."
vercel --prod

echo "✅ Deployment complete!"
echo "🎵 RagaMool is now live!"
