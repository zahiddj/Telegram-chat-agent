# Smart Telegram Bot - Project Documentation

## Overview
An intelligent Telegram group management bot with AI-powered conversational responses, automated event/news posting, and a web-based dashboard for management. Built with Flask, Telethon, and Anthropic Claude AI.

## Current State
✅ **Fully Implemented** - All core features are complete and operational
- Bot requires environment variables for Telegram credentials (security fix applied)
- Flask web dashboard running on port 5000 with health status indicators
- AI integration ready (requires ANTHROPIC_API_KEY for full functionality)
- Dashboard shows real-time connection status and configuration alerts

## Recent Changes (Oct 11, 2025)
- Rebuilt entire bot from scratch with modern architecture
- Replaced static keyword-based responses with intelligent AI-powered conversations
- Implemented comprehensive web dashboard with Bootstrap 5 UI
- Added smart message filtering (admin detection, reply detection, forward detection)
- Created automated scheduling system for events and news
- Built message tracking and logging system with Telegram links

### Security Fixes Applied
- Removed all hardcoded credentials from source code
- Implemented environment variable-only configuration
- Added health status indicators in dashboard for connection/AI availability
- Updated documentation with security warnings and proper setup instructions

## Project Architecture

### Core Components
1. **Telegram Bot** (Telethon)
   - Handles message events in configured group
   - Filters out admin messages, replies, and forwards
   - Manages user cooldowns to prevent spam
   - Respects active hours configuration

2. **AI Integration** (Anthropic Claude)
   - Uses claude-sonnet-4-20250514 model
   - Context-aware conversational responses
   - Configurable personality via system prompt
   - Automatic support contact direction

3. **Web Dashboard** (Flask)
   - Event management with image uploads
   - News queue management
   - Configuration interface
   - Logs and message history viewer

4. **Automated Posting System**
   - Random event selection from pool
   - Sequential news queue processing
   - Configurable intervals
   - Active hours compliance
   - Daily message link collection

### File Structure
```
├── main.py                 # Core application
├── templates/              # HTML templates
│   ├── base.html          # Base layout
│   ├── index.html         # Dashboard home
│   ├── events.html        # Event management
│   ├── news.html          # News management
│   ├── config.html        # Configuration
│   └── logs.html          # Logs viewer
├── static/
│   └── style.css          # Custom styling
├── event_images/          # Uploaded event images
├── events.json            # Event data
├── manual_news.json       # News queue
├── sent_messages_log.json # Message history
├── config.json            # Bot configuration
├── bot_logs.txt           # Activity logs
└── crypto_session.session # Telegram session
```

## Configuration

### Environment Variables (Required)
⚠️ **NEVER commit actual credential values to version control!**

- `TELEGRAM_API_ID`: Your API ID from my.telegram.org
- `TELEGRAM_API_HASH`: Your API Hash from my.telegram.org  
- `TELEGRAM_PHONE`: Your phone number with country code (e.g., +1234567890)
- `TELEGRAM_GROUP_ID`: Your group ID (e.g., -1001234567890)
- `ANTHROPIC_API_KEY`: Claude API key from console.anthropic.com (optional)
- `SESSION_SECRET`: Random secure string for Flask sessions

### Bot Settings (configurable via dashboard)
- **General Talk**: Enable/disable responses
- **AI Responses**: Toggle AI-powered replies
- **Cooldown**: Minutes between responses (default: 60)
- **Active Hours**: 08:00-22:00 Asia/Dhaka
- **Event Interval**: 120 minutes
- **News Interval**: 60 minutes
- **AI Context**: System prompt for AI personality
- **Support Contact**: @blofinservice

## Key Features

### Smart Response System
- **AI-Powered**: Uses Claude to understand intent and generate natural responses
- **Cooldown Protection**: Prevents spam with per-user timing
- **Admin Filtering**: Never replies to admins or creators
- **Context Detection**: Avoids interrupting user-to-user conversations
- **Active Hours**: Only operates during configured hours

### Event & News Management
- **Events**: Automated posting with optional images
- **News Queue**: Sequential posting from queue
- **Link Tracking**: Automatic Telegram message link collection
- **Random Selection**: Events chosen randomly, news sequential

### Web Dashboard
- **Bootstrap 5 UI**: Modern, responsive design
- **Real-time Logs**: Auto-refresh every 30 seconds
- **Flash Messages**: User feedback for all actions
- **Mobile Friendly**: Works on all devices

## First-Time Setup
1. Run the bot - it will prompt for Telegram authentication
2. Check your phone for SMS/Telegram code
3. Enter the verification code in console
4. Session will be saved for future runs
5. Add ANTHROPIC_API_KEY for AI features
6. Access dashboard to configure and add content

## User Preferences
- Prefers modern, clean UI with Bootstrap
- Wants intelligent, context-aware bot responses
- Needs automated posting with timing control
- Values admin filtering and spam prevention
- Asia/Dhaka timezone (GMT+6)

## Tech Stack
- **Backend**: Python 3.11, Flask, Telethon, Anthropic
- **Frontend**: Bootstrap 5, Vanilla JavaScript
- **Data**: JSON-based storage
- **AI**: Claude Sonnet 4
- **Timezone**: PyTZ (Asia/Dhaka)

## Notes
- LSP type warnings exist but don't affect runtime
- Telegram session persists between runs
- All data stored in JSON files
- Flask runs in development mode (OK for Replit)
- Bot operates in background thread alongside Flask
