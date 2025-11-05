# Smart Telegram Bot with AI

An intelligent Telegram group management bot powered by Claude AI, featuring automated event posting, news scheduling, and smart conversational responses.

## Features

- **AI-Powered Responses**: Uses Anthropic Claude for intelligent, context-aware conversations
- **Automated Events**: Schedule events with images to post at regular intervals
- **Manual News Queue**: Queue news items to send automatically
- **Smart Filtering**: Avoids replying to admins, forwarded messages, and user-to-user conversations
- **Cooldown Management**: Prevents spam with configurable cooldowns per user
- **Active Hours**: Only operates during specified hours
- **Web Dashboard**: Manage everything through a beautiful web interface
- **Message Tracking**: Logs all sent messages with links for analytics

## Setup

### Required Environment Variables

⚠️ **SECURITY**: Never commit API credentials to source control. Always use environment variables.

1. **Set Environment Variables** (Required):
   ```
   TELEGRAM_API_ID=your_api_id
   TELEGRAM_API_HASH=your_api_hash
   TELEGRAM_PHONE=+1234567890
   TELEGRAM_GROUP_ID=-1001234567890
   ANTHROPIC_API_KEY=your_anthropic_key (optional, for AI features)
   SESSION_SECRET=random_secure_string
   ```

   Get your Telegram credentials from: https://my.telegram.org/apps
   Get Anthropic API key from: https://console.anthropic.com/

2. **First-Time Telegram Authentication**:
   - On first run, check the console logs for "Please enter the code you received:"
   - You'll receive a verification code via SMS or Telegram
   - Enter the code in the console
   - Session will be saved to `crypto_session.session` for future runs
   - **CRITICAL SECURITY**: 
     - The session file grants FULL account access
     - NEVER commit it to version control (already in .gitignore)
     - If compromised, revoke access from Telegram settings immediately

3. **Access Dashboard**:
   - Dashboard will be available on port 5000
   - Status banner shows connection state and any configuration issues
   - Add events, news, and configure settings through the web interface

## Dashboard Pages

- **Home**: Overview of bot status and statistics
- **Events**: Add/manage automated events with images
- **News**: Queue and send manual news items
- **Config**: Configure AI behavior, cooldowns, and active hours
- **Logs**: View bot activity and sent message history

## Configuration

Customize bot behavior in the Config page:
- Enable/disable general talk and AI responses
- Set cooldown periods
- Define active hours (Asia/Dhaka timezone)
- Adjust auto-post intervals
- Configure AI personality and support contact

## Technologies

- **Backend**: Flask, Telethon, Anthropic Claude AI
- **Frontend**: Bootstrap 5, Vanilla JavaScript
- **Storage**: JSON-based for events, news, and logs
