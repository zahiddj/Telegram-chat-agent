import os
import sys
import asyncio
import random
import json
from datetime import datetime, timedelta
from telethon import TelegramClient
from telethon import events as tg_events
from flask import Flask, request, render_template, redirect, url_for, flash, jsonify
from threading import Thread
from werkzeug.utils import secure_filename
import pytz
from anthropic import Anthropic

# The newest Anthropic model is "claude-sonnet-4-20250514"
DEFAULT_MODEL_STR = "claude-sonnet-4-20250514"

API_ID = int(os.environ.get('TELEGRAM_API_ID', '0'))
API_HASH = os.environ.get('TELEGRAM_API_HASH', '')
PHONE = os.environ.get('TELEGRAM_PHONE', '')
GROUP_ID = int(os.environ.get('TELEGRAM_GROUP_ID', '0'))

UPLOAD_FOLDER = 'event_images'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

EVENTS_FILE = "events.json"
MANUAL_NEWS_FILE = "manual_news.json"
SENT_MESSAGES_LOG_FILE = "sent_messages_log.json"
LOG_FILE = "bot_logs.txt"
CONFIG_FILE = "config.json"

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

session_secret = os.environ.get('SESSION_SECRET')
if not session_secret or len(session_secret) < 16:
    print("=" * 80)
    print("🔒 SECURITY ERROR: SESSION_SECRET environment variable is required!")
    print("   Set a strong random secret (minimum 16 characters) before starting.")
    print("   Example: SESSION_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')")
    print("=" * 80)
    sys.exit(1)

app.secret_key = session_secret

anthropic_key = os.environ.get('ANTHROPIC_API_KEY')
if not anthropic_key:
    print("⚠️  ANTHROPIC_API_KEY not found. AI responses will be disabled.")
    ai_client = None
else:
    ai_client = Anthropic(api_key=anthropic_key)

client_username = ""
user_reply_log = {}
loaded_events = []
loaded_manual_news = []
sent_messages_log = []
logs = []

last_event_send_time = None
last_manual_news_send_time = None
last_daily_link_fetch = None

BD_TZ = pytz.timezone('Asia/Dhaka')
telegram_loop = None

default_config = {
    "general_talk_enabled": True,
    "ai_enabled": True,
    "cooldowns": {
        "general": 60,
    },
    "active_hours": {
        "start": "08:00",
        "end": "22:00"
    },
    "event_send_interval_minutes": 120,
    "manual_news_send_interval_minutes": 60,
    "ai_context": "You are a helpful assistant in a cryptocurrency/trading Telegram group. Be friendly, supportive, and knowledgeable. Keep responses concise (2-3 sentences max). Never give financial advice.",
    "support_contact": "@blofinservice"
}

def log(message):
    timestamp = datetime.now(BD_TZ).strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    logs.append(entry)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    if len(logs) > 1000:
        logs.pop(0)

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_json(path, default):
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return default

def load_all_data():
    global loaded_events, loaded_manual_news, sent_messages_log
    loaded_events = load_json(EVENTS_FILE, [])
    loaded_manual_news = load_json(MANUAL_NEWS_FILE, [])
    sent_messages_log = load_json(SENT_MESSAGES_LOG_FILE, [])

def save_all_data():
    save_json(EVENTS_FILE, loaded_events)
    save_json(MANUAL_NEWS_FILE, loaded_manual_news)
    save_json(SENT_MESSAGES_LOG_FILE, sent_messages_log)

def load_config():
    return load_json(CONFIG_FILE, default_config)

def save_config(config):
    save_json(CONFIG_FILE, config)

bot_config = load_config()

def cooldown_passed(user_id, minutes=60):
    now = datetime.now(BD_TZ)
    last = user_reply_log.get(user_id)
    return not last or (now - last > timedelta(minutes=minutes))

def set_cooldown(user_id):
    user_reply_log[user_id] = datetime.now(BD_TZ)

def is_within_active_hours(start_str, end_str):
    now = datetime.now(BD_TZ).time()
    start = datetime.strptime(start_str, "%H:%M").time()
    end = datetime.strptime(end_str, "%H:%M").time()
    if start < end:
        return start <= now <= end
    else:
        return now >= start or now <= end

async def get_ai_response(user_message, user_name="User"):
    if not ai_client or not bot_config.get("ai_enabled", True):
        return None
    
    try:
        system_prompt = bot_config.get("ai_context", default_config["ai_context"])
        support_contact = bot_config.get("support_contact", "@blofinservice")
        
        system_prompt += f"\n\nFor support requests, direct users to {support_contact}."
        
        message = ai_client.messages.create(
            model=DEFAULT_MODEL_STR,
            max_tokens=200,
            system=system_prompt,
            messages=[
                {"role": "user", "content": f"{user_name} says: {user_message}"}
            ]
        )
        
        if message.content and len(message.content) > 0:
            content_block = message.content[0]
            if hasattr(content_block, 'text'):
                response = content_block.text
                log(f"AI response generated for '{user_message[:50]}...'")
                return response
    except Exception as e:
        log(f"[AI error] {e}")
    
    return None

async def handle_replies(event):
    global client_username, bot_config
    if not bot_config.get("general_talk_enabled", True):
        return

    if not is_within_active_hours(bot_config["active_hours"]["start"], bot_config["active_hours"]["end"]):
        return

    msg = event.raw_text
    user_id = event.sender_id

    if client_username and f"@{client_username}" in msg.lower():
        msg = msg.replace(f"@{client_username}", "").strip()

    if event.is_reply:
        reply_msg = await event.get_reply_message()
        if reply_msg and reply_msg.sender_id != user_id:
            return

    if event.message.mentioned:
        return

    if event.fwd_from:
        return

    try:
        client = app.config.get('telegram_client')
        if client:
            perm = await client.get_permissions(GROUP_ID, user_id)
            if perm and (perm.is_admin or perm.is_creator):
                return
    except Exception as e:
        log(f"[check admin error] {e}")

    cd_minutes = bot_config.get("cooldowns", {}).get("general", 60)
    
    if not cooldown_passed(user_id, cd_minutes):
        return

    sender = await event.get_sender()
    user_name = sender.first_name or "User"
    
    ai_response = await get_ai_response(msg, user_name)
    
    if ai_response:
        await event.reply(ai_response)
        set_cooldown(user_id)

async def start_telegram_client():
    global client_username, last_event_send_time, last_manual_news_send_time, telegram_loop
    
    if not API_ID or not API_HASH or not PHONE:
        log("❌ Missing Telegram credentials. Please set environment variables.")
        return
    
    client = TelegramClient("crypto_session", API_ID, API_HASH)
    await client.start(phone=PHONE)
    me = await client.get_me()
    client_username = me.username.lower() if me.username else ""
    app.config['telegram_client'] = client
    telegram_loop = asyncio.get_running_loop()
    log(f"✅ Connected as @{client_username}")

    load_all_data()

    @client.on(tg_events.NewMessage(chats=GROUP_ID))
    async def new_message(event):
        try:
            await handle_replies(event)
        except Exception as e:
            log(f"[handle_replies error] {e}")

    last_event_send_time = datetime.now(BD_TZ) - timedelta(minutes=bot_config.get("event_send_interval_minutes", 120))
    last_manual_news_send_time = datetime.now(BD_TZ) - timedelta(minutes=bot_config.get("manual_news_send_interval_minutes", 60))

    log("🤖 Bot started and running.")
    client.loop.create_task(periodic_scheduler())
    await client.run_until_disconnected()

def run_telegram():
    asyncio.run(start_telegram_client())

async def send_event_now():
    global last_event_send_time
    client = app.config.get('telegram_client')
    if not client:
        return

    if not is_within_active_hours(bot_config["active_hours"]["start"], bot_config["active_hours"]["end"]):
        return

    if not loaded_events:
        return

    event = random.choice(loaded_events)
    text = event.get("text", "")
    image_url = event.get("image")

    try:
        if image_url:
            full_path = os.path.join(UPLOAD_FOLDER, image_url)
            if os.path.exists(full_path):
                sent_msg = await client.send_file(GROUP_ID, full_path, caption=text, parse_mode='markdown')
            else:
                sent_msg = await client.send_message(GROUP_ID, text, parse_mode='markdown')
        else:
            sent_msg = await client.send_message(GROUP_ID, text, parse_mode='markdown')

        if sent_msg:
            entity = await client.get_entity(GROUP_ID)
            if hasattr(entity, 'username') and entity.username:
                link = f"https://t.me/{entity.username}/{sent_msg.id}"
            else:
                channel_part = str(GROUP_ID)[4:] if str(GROUP_ID).startswith("-100") else str(GROUP_ID)
                link = f"https://t.me/c/{channel_part}/{sent_msg.id}"

            sent_messages_log.append({
                "sent_at": datetime.now(BD_TZ).isoformat(),
                "type": "event",
                "text": text,
                "link": link
            })
            save_json(SENT_MESSAGES_LOG_FILE, sent_messages_log)

        log("📅 Event sent successfully.")
        last_event_send_time = datetime.now(BD_TZ)

    except Exception as e:
        log(f"[send_event error] {e}")

async def send_manual_news_now(index):
    global last_manual_news_send_time
    client = app.config.get('telegram_client')
    if not client:
        return

    if not is_within_active_hours(bot_config["active_hours"]["start"], bot_config["active_hours"]["end"]):
        return

    if index < 0 or index >= len(loaded_manual_news):
        return

    news_obj = loaded_manual_news[index]
    text = news_obj.get("text", "")
    if not text:
        return

    try:
        sent_msg = await client.send_message(GROUP_ID, text, parse_mode='markdown')

        if sent_msg:
            entity = await client.get_entity(GROUP_ID)
            if hasattr(entity, 'username') and entity.username:
                link = f"https://t.me/{entity.username}/{sent_msg.id}"
            else:
                channel_part = str(GROUP_ID)[4:] if str(GROUP_ID).startswith("-100") else str(GROUP_ID)
                link = f"https://t.me/c/{channel_part}/{sent_msg.id}"

            sent_messages_log.append({
                "sent_at": datetime.now(BD_TZ).isoformat(),
                "type": "manual_news",
                "text": text,
                "link": link
            })
            save_json(SENT_MESSAGES_LOG_FILE, sent_messages_log)

        log("📰 Manual news sent.")
        last_manual_news_send_time = datetime.now(BD_TZ)

        loaded_manual_news.pop(index)
        save_all_data()

    except Exception as e:
        log(f"[send_manual_news error] {e}")

async def fetch_today_sent_links():
    global last_daily_link_fetch
    client = app.config.get('telegram_client')
    if not client:
        return

    try:
        all_messages = await client.get_messages(GROUP_ID, limit=1000)
        account_me = await client.get_me()
        my_id = account_me.id

        now = datetime.now(BD_TZ)
        today_start = BD_TZ.localize(datetime(now.year, now.month, now.day))
        today_end = today_start + timedelta(days=1)

        entity = await client.get_entity(GROUP_ID)
        group_username = getattr(entity, 'username', None)

        new_links_found = 0

        for msg in all_messages:
            if msg.sender_id == my_id:
                msg_time = msg.date.astimezone(BD_TZ)

                if not (today_start <= msg_time < today_end):
                    continue

                if group_username:
                    link = f"https://t.me/{group_username}/{msg.id}"
                else:
                    channel_part = str(GROUP_ID)[4:] if str(GROUP_ID).startswith("-100") else str(GROUP_ID)
                    link = f"https://t.me/c/{channel_part}/{msg.id}"

                exists = any(item.get('link') == link for item in sent_messages_log)
                if not exists:
                    sent_messages_log.append({
                        "sent_at": msg_time.isoformat(),
                        "type": "daily_auto_log",
                        "text": msg.message or "",
                        "link": link
                    })
                    new_links_found += 1

        if new_links_found > 0:
            save_json(SENT_MESSAGES_LOG_FILE, sent_messages_log)
            log(f"✅ Auto-collected {new_links_found} message links.")

        last_daily_link_fetch = datetime.now(BD_TZ)

    except Exception as e:
        log(f"[fetch_today_sent_links error] {e}")

async def periodic_scheduler():
    global last_event_send_time, last_manual_news_send_time, last_daily_link_fetch
    
    while True:
        try:
            now = datetime.now(BD_TZ)
            
            event_interval = bot_config.get("event_send_interval_minutes", 120)
            if loaded_events and last_event_send_time and (now - last_event_send_time).total_seconds() >= event_interval * 60:
                await send_event_now()
            
            news_interval = bot_config.get("manual_news_send_interval_minutes", 60)
            if loaded_manual_news and last_manual_news_send_time and (now - last_manual_news_send_time).total_seconds() >= news_interval * 60:
                await send_manual_news_now(0)
            
            if not last_daily_link_fetch or (now - last_daily_link_fetch).total_seconds() >= 3600:
                await fetch_today_sent_links()
            
        except Exception as e:
            log(f"[scheduler error] {e}")
        
        await asyncio.sleep(60)

def get_system_status():
    client = app.config.get('telegram_client')
    telegram_connected = client is not None
    ai_available = ai_client is not None
    telegram_configured = API_ID != 0 and API_HASH and PHONE and GROUP_ID != 0
    
    bot_display = 'Not connected'
    if telegram_connected:
        if client_username:
            bot_display = f"@{client_username}"
        else:
            bot_display = "Connected (no username)"
    
    return {
        'telegram_connected': telegram_connected,
        'telegram_configured': telegram_configured,
        'ai_available': ai_available,
        'ai_enabled': bot_config.get("ai_enabled", True),
        'bot_username': bot_display
    }

@app.route('/')
def index():
    status = get_system_status()
    return render_template('index.html', 
                         events=loaded_events, 
                         manual_news=loaded_manual_news,
                         config=bot_config,
                         status=status)

@app.route('/events', methods=['GET', 'POST'])
def events():
    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        image = request.files.get('image')
        
        if text:
            image_filename = None
            if image and image.filename:
                filename = secure_filename(image.filename)
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                image.save(image_path)
                image_filename = filename
            
            loaded_events.append({
                "text": text,
                "image": image_filename
            })
            save_all_data()
            flash("Event added successfully!", "success")
        else:
            flash("Event text cannot be empty.", "error")
        
        return redirect(url_for('events'))
    
    return render_template('events.html', events=loaded_events)

@app.route('/events/delete/<int:index>')
def delete_event(index):
    if 0 <= index < len(loaded_events):
        loaded_events.pop(index)
        save_all_data()
        flash("Event deleted.", "success")
    return redirect(url_for('events'))

@app.route('/news', methods=['GET', 'POST'])
def news():
    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        
        if text:
            loaded_manual_news.append({"text": text})
            save_all_data()
            flash("News added successfully!", "success")
        else:
            flash("News text cannot be empty.", "error")
        
        return redirect(url_for('news'))
    
    return render_template('news.html', manual_news=loaded_manual_news)

@app.route('/news/delete/<int:index>')
def delete_news(index):
    if 0 <= index < len(loaded_manual_news):
        loaded_manual_news.pop(index)
        save_all_data()
        flash("News deleted.", "success")
    return redirect(url_for('news'))

@app.route('/news/send/<int:index>')
def send_news(index):
    if telegram_loop:
        asyncio.run_coroutine_threadsafe(send_manual_news_now(index), telegram_loop)
        flash("News sent to Telegram!", "success")
    else:
        flash("Telegram bot not connected.", "error")
    return redirect(url_for('news'))

@app.route('/config', methods=['GET', 'POST'])
def config():
    global bot_config
    if request.method == 'POST':
        bot_config["general_talk_enabled"] = request.form.get('general_talk_enabled') == 'on'
        bot_config["ai_enabled"] = request.form.get('ai_enabled') == 'on'
        bot_config["cooldowns"]["general"] = int(request.form.get('cooldown_general', 60))
        bot_config["active_hours"]["start"] = request.form.get('active_start', '08:00')
        bot_config["active_hours"]["end"] = request.form.get('active_end', '22:00')
        bot_config["event_send_interval_minutes"] = int(request.form.get('event_interval', 120))
        bot_config["manual_news_send_interval_minutes"] = int(request.form.get('news_interval', 60))
        bot_config["ai_context"] = request.form.get('ai_context', default_config["ai_context"])
        bot_config["support_contact"] = request.form.get('support_contact', '@blofinservice')
        
        save_config(bot_config)
        flash("Configuration saved!", "success")
        return redirect(url_for('config'))
    
    return render_template('config.html', config=bot_config)

@app.route('/logs')
def view_logs():
    return render_template('logs.html', logs=logs[-100:][::-1], sent_messages=sent_messages_log[-50:][::-1])

@app.route('/api/logs')
def api_logs():
    return jsonify({
        'logs': logs[-100:][::-1],
        'sent_messages': sent_messages_log[-50:][::-1]
    })

if __name__ == '__main__':
    telegram_thread = Thread(target=run_telegram, daemon=True)
    telegram_thread.start()
    app.run(host='0.0.0.0', port=5000, debug=False)
