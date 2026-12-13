"""
WIZARD MEGA BOT — single-file Telegram group utility bot
Python 3.9+ | python-telegram-bot v20+
Install: pip install "python-telegram-bot>=20,<23" pillow gTTS qrcode[pil] pypdf deep-translator aiohttp
Optional packages may be omitted; related commands will explain what is missing.

Paste your Telegram bot token into BOT_TOKEN below. Set OWNER_ID to your numeric Telegram ID (optional).
For group join/leave events, disable privacy mode with BotFather and grant the bot appropriate admin rights.
Run: python wizard_mega_bot.py
"""

import asyncio
import ast
import contextlib
import io
import json
import logging
import math
import os
import random
import re
import secrets
import sqlite3
import string
import time
from datetime import datetime, timezone
from pathlib import Path

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions,
    InputFile
)
from telegram.constants import ChatType, ParseMode
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ChatMemberHandler, InlineQueryHandler, ContextTypes, filters
)

# ========================= CONFIG =========================
BOT_TOKEN = "9203838510:AAEuis0rPL_cXKKKBmVS3K_f6uPT8ZcnGto"
OWNER_ID = 0  # Optional: your numeric Telegram user ID
BRAND = "ʙʏ- ᴡɪᴢᴀʀᴅ"
DB_PATH = "wizard_mega_bot.sqlite3"
DEFAULT_RULES = "Be respectful. No spam, scams, harassment or unwanted links."
XP_PER_MESSAGE = 5
COINS_START = 100
# ==========================================================

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO
)
log = logging.getLogger("wizard-mega-bot")

# Graceful optional imports
try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None
try:
    from gtts import gTTS
except Exception:
    gTTS = None
try:
    import qrcode
except Exception:
    qrcode = None
try:
    from pypdf import PdfReader, PdfWriter
except Exception:
    PdfReader = PdfWriter = None
try:
    from deep_translator import GoogleTranslator
except Exception:
    GoogleTranslator = None
try:
    import aiohttp
except Exception:
    aiohttp = None

DB_LOCK = asyncio.Lock()
TASKS = set()
TRUTHS = [
"What is one tiny thing that instantly improves your mood?",
"Which song do you secretly know almost every word of?",
"What is the funniest misunderstanding you have had?",
"What is a harmless habit you would like to change?",
"Which fictional world would you visit for one day?",
"What is the most unusual food combination you enjoy?",
"What is one skill you wish you could learn overnight?",
"What is the funniest nickname someone has given you?",
"What is something you were scared of as a little kid?",
"What is your most-used emoji and why?",
"What is a small achievement you are proud of?",
"Which movie can you watch again and again?",
"What is the weirdest dream you remember?",
"What is one thing you would put in a time capsule?",
"Which subject would you teach if you were a teacher?",
"What is the silliest thing that makes you laugh?",
"What is your favourite memory from a school trip?",
"What is one app you open more than you should?",
"What is a talent people might not guess you have?",
"What is the best compliment you have received?",
"What is one trend you never understood?",
"If you had a personal theme song, what would it be?",
"What is your funniest autocorrect mistake?",
"What is one thing you would invent to make life easier?",
"Which cartoon character matches your personality?",
"What is the most random fact you know?",
"What is one place you want to explore someday?",
"What is your favourite rainy-day activity?",
"What is a simple thing you are grateful for today?",
"What is the funniest thing that happened in class?",
"What is one word you often pronounce differently?",
"What is your dream weekend plan?",
"What is the strangest item in your school bag or desk?",
"Which fictional character would be your best teammate?",
"What is one game you are surprisingly good at?",
"What is a food you disliked but now enjoy?",
"What is one thing you would do with a free day and no phone?",
"What is the most memorable gift you have received?",
"What is one thing you would like to be famous for?",
"What is your favourite way to celebrate good news?",
"What is a funny excuse you have used for being late?",
"What is one thing you always forget?",
"What is your ideal study or work playlist like?",
"What is the most interesting thing you learned recently?",
"If you could swap lives with a fictional character, who?",
"What is a harmless secret talent you have?",
"What is one rule you would add to this group?",
"What is your favourite festival tradition?",
"What is one challenge you would like to try this year?",
"What is the funniest group-chat moment you remember?"
]
DARES = [
"Speak like a news reporter for your next three messages.",
"Send a sentence using exactly five emojis.",
"Describe your day like a movie trailer.",
"Type your next message using only lowercase letters.",
"Give everyone in the group a friendly one-word compliment.",
"Write a four-line poem about your favourite snack.",
"Explain how to make tea like a sports commentator.",
"Use a tongue twister in your next voice message, if comfortable.",
"Invent a superhero name for the person above you.",
"Make up a funny slogan for this group.",
"Reply to the next message with a dramatic movie-style reaction.",
"Describe an ordinary object as if it were a luxury product.",
"Write a mini story containing the words wizard, mango and moon.",
"Say the alphabet backwards as far as you can.",
"Create a new emoji combination and explain its meaning.",
"Give your current mood a weather forecast.",
"Write a compliment in the style of a royal announcement.",
"Make a harmless pun about your favourite food.",
"Send a message that rhymes with the word 'day'.",
"Describe your favourite movie without naming it.",
"Invent a funny name for a new planet.",
"Write a two-line motivational speech for a sleepy cat.",
"Use only questions in your next three chat messages.",
"Make a 10-word story about a mysterious suitcase.",
"Describe your favourite hobby in exactly seven words.",
"Create a friendly team chant for this group.",
"Write a fake award title for the group admin.",
"Explain your favourite game to an alien in one sentence.",
"Make a sentence where every word starts with W.",
"Give the group a fictional newspaper headline.",
"Describe a sandwich like a five-star restaurant review.",
"Write a tiny rap about Monday.",
"Use three different languages in one friendly sentence.",
"Invent a new festival and its main tradition.",
"Make a funny weather report for your room.",
"Write a positive quote without using the word 'happy'.",
"Describe your favourite colour without naming it.",
"Give an imaginary pet a royal full name.",
"Create a riddle whose answer is 'phone'.",
"Write a dramatic goodbye to your last snack.",
"Make a sentence containing five words that start with S.",
"Give a friendly nickname to the group (keep it kind).",
"Describe a pencil as if it were a famous celebrity.",
"Write a short poem about a rainy evening.",
"Make up a new sport and explain its one rule.",
"Send a message as if you are a museum tour guide.",
"Create a slogan for a fictional space café.",
"Write a cheerful 1-line review of today.",
"Tell a harmless joke suitable for everyone.",
"End your next message with a positive affirmation."
]
BAD_WORDS = {"spam", "scam", "phishing", "free money"}  # Add group-specific terms here if needed.

def now_text():
    return datetime.now().strftime("%d %b %Y, %I:%M:%S %p")

def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS settings(chat INTEGER PRIMARY KEY, welcome INTEGER DEFAULT 1,
      antilink INTEGER DEFAULT 0, antispam INTEGER DEFAULT 1, badword INTEGER DEFAULT 0,
      night INTEGER DEFAULT 0, rules TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS users(chat INTEGER, user INTEGER, name TEXT, xp INTEGER DEFAULT 0,
      coins INTEGER DEFAULT 100, warns INTEGER DEFAULT 0, level INTEGER DEFAULT 0,
      title TEXT DEFAULT '', last_daily INTEGER DEFAULT 0, last_work INTEGER DEFAULT 0,
      last_rob INTEGER DEFAULT 0, afk TEXT DEFAULT '', PRIMARY KEY(chat,user));
    CREATE TABLE IF NOT EXISTS filters(chat INTEGER, trigger TEXT, reply TEXT, PRIMARY KEY(chat,trigger));
    CREATE TABLE IF NOT EXISTS tasks(user INTEGER, id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, done INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS notes(user INTEGER, key TEXT, value TEXT, PRIMARY KEY(user,key));
    CREATE TABLE IF NOT EXISTS used(chat INTEGER, kind TEXT, item INTEGER, PRIMARY KEY(chat,kind,item));
    CREATE TABLE IF NOT EXISTS giveaways(id INTEGER PRIMARY KEY AUTOINCREMENT, chat INTEGER, msg INTEGER,
      prize TEXT, ends REAL, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS giveaway_users(gid INTEGER, user INTEGER, PRIMARY KEY(gid,user));
    CREATE TABLE IF NOT EXISTS confessions(id INTEGER PRIMARY KEY AUTOINCREMENT, chat INTEGER, text TEXT, status TEXT DEFAULT 'pending');
    """)
    c.commit()
    c.close()

def ensure_user(chat, user, name):
    c = db()
    c.execute("INSERT OR IGNORE INTO users(chat,user,name,coins) VALUES(?,?,?,?)",
              (chat, user, name, COINS_START))
    c.execute("UPDATE users SET name=? WHERE chat=? AND user=?", (name, chat, user))
    c.commit()
    c.close()

def get_user(chat, user):
    c = db()
    row = c.execute("SELECT * FROM users WHERE chat=? AND user=?", (chat,user)).fetchone()
    c.close()
    return row

def add_reward(chat, user, xp=0, coins=0):
    c = db()
    c.execute("INSERT OR IGNORE INTO users(chat,user,name,coins) VALUES(?,?,?,?)",
              (chat,user,str(user),COINS_START))
    c.execute("UPDATE users SET xp=MAX(0,xp+?), coins=MAX(0,coins+?) WHERE chat=? AND user=?",
              (xp,coins,chat,user))
    row = c.execute("SELECT xp,level FROM users WHERE chat=? AND user=?", (chat,user)).fetchone()
    level = int(math.sqrt(max(0,row["xp"]) / 100))
    leveled = level > row["level"]
    c.execute("UPDATE users SET level=? WHERE chat=? AND user=?", (level,chat,user))
    c.commit()
    c.close()
    return leveled, level

async def is_admin(update, context):
    if update.effective_chat.type == ChatType.PRIVATE:
        return True
    try:
        member = await context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False

def group_only(update):
    return update.effective_chat and update.effective_chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)

async def admin_required(update, context):
    if not await is_admin(update, context):
        await update.effective_message.reply_text("⛔ This command is for group admins.")
        return False
    return True

def schedule(coro):
    task = asyncio.create_task(coro)
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    return task

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "╭━━━━━━━━━━━━━━━━━━╮\n"
        "      ✦ ᴡɪᴢᴀʀᴅ ᴍᴇɢᴀ ʙᴏᴛ ✦\n"
        f"          {BRAND}\n"
        "╰━━━━━━━━━━━━━━━━━━╯\n\n"
        "Welcome! Your group companion is ready.\n"
        "🛡 Moderation  •  🎮 Games\n💰 Economy  •  🛠 Utilities\n🔥 Engagement\n\n"
        "Use the buttons below or /help to explore commands."
    )
    keyboard = [
        [InlineKeyboardButton("🛡 Moderation", callback_data="menu_mod"),
         InlineKeyboardButton("🎮 Games", callback_data="menu_games")],
        [InlineKeyboardButton("💰 Economy", callback_data="menu_economy"),
         InlineKeyboardButton("🛠 Utilities", callback_data="menu_utils")],
        [InlineKeyboardButton("🔥 Engagement", callback_data="menu_engage"),
         InlineKeyboardButton("📜 Rules", callback_data="rules_show")]
    ]
    await update.effective_message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

HELP = {
"menu_mod": "🛡 *MODERATION*\n/settings — Admin dashboard\n/warn, /unwarn, /mute, /unmute\n/kick, /ban, /unban, /purge, /pin\n/rules, /setrules, /filter, /stop",
"menu_games": "🎮 *GAMES*\n/chorpolice — Raja Mantri Chor Sipahi\n/td, /truth, /dare, /spin\n/ttt, /rps, /wordchain\n/ship, /roast, /compliment",
"menu_economy": "💰 *ECONOMY*\n/profile, /daily, /work, /rob\n/bet, /pay, /shop, /leaderboard\nChat to earn XP automatically.",
"menu_utils": "🛠 *UTILITIES*\n/qr, /wiki, /weather, /calc, /pass\n/tr, /tts, /remind, /todo, /note\n/img2pdf, /mergepdf, /sticker, /toimg, /meme",
"menu_engage": "🔥 *ENGAGEMENT*\n/confess — DM the bot to submit\n/giveaway 10m prize\n/pomodoro 25\n/afk — set or clear AFK status\n/broadcast and /stats (owner only)"
}

async def help_cmd(update, context):
    await update.effective_message.reply_text(
        "✦ ᴡɪᴢᴀʀᴅ ᴍᴇɢᴀ ʜᴇʟᴘ ✦\n" + "\n".join(v.replace("*","") for v in HELP.values()) +
        f"\n\n{BRAND}", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🛡 Moderation",callback_data="menu_mod"),
             InlineKeyboardButton("🎮 Games",callback_data="menu_games")],
            [InlineKeyboardButton("💰 Economy",callback_data="menu_economy"),
             InlineKeyboardButton("🛠 Utilities",callback_data="menu_utils")],
            [InlineKeyboardButton("🔥 Engagement",callback_data="menu_engage")]
        ]))

async def callbacks(update, context):
    q = update.callback_query
    await q.answer()
    data = q.data
    if data.startswith("menu_"):
        await q.edit_message_text(HELP.get(data,"Help"), parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back",callback_data="menu_home")]]))
    elif data == "menu_home":
        await q.edit_message_text("✦ ᴡɪᴢᴀʀᴅ ᴍᴇɢᴀ ʙᴏᴛ ✦\nChoose a category:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🛡 Moderation",callback_data="menu_mod"),InlineKeyboardButton("🎮 Games",callback_data="menu_games")],
                [InlineKeyboardButton("💰 Economy",callback_data="menu_economy"),InlineKeyboardButton("🛠 Utilities",callback_data="menu_utils")],
                [InlineKeyboardButton("🔥 Engagement",callback_data="menu_engage")]]))
    elif data == "rules_show":
        c=db(); row=c.execute("SELECT rules FROM settings WHERE chat=?",(q.message.chat_id,)).fetchone(); c.close()
        await q.message.reply_text((row["rules"] if row and row["rules"] else DEFAULT_RULES)+f"\n\n{BRAND}")
    elif data.startswith("setting:"):
        if not await callback_admin(q, context):
            return
        _, key = data.split(":",1)
        allowed={"welcome","antilink","antispam","badword","night"}
        if key not in allowed: return
        c=db(); c.execute("INSERT OR IGNORE INTO settings(chat) VALUES(?)",(q.message.chat_id,))
        c.execute(f"UPDATE settings SET {key}=1-{key} WHERE chat=?",(q.message.chat_id,))
        row=c.execute("SELECT * FROM settings WHERE chat=?",(q.message.chat_id,)).fetchone(); c.commit(); c.close()
        await q.edit_message_text(settings_text(row),reply_markup=settings_keyboard(row))
    elif data.startswith("role:"):
        game = context.bot_data.get("chor_games",{}).get(str(q.message.chat_id))
        if not game: await q.answer("Game is no longer active.",show_alert=True); return
        uid=int(data.split(":")[1])
        if uid != q.from_user.id:
            await q.answer("This secret role button belongs to another player.",show_alert=True)
        else:
            await q.answer("Your secret role: "+game["roles"].get(str(uid),"Not assigned"),show_alert=True)
    elif data.startswith("td:"):
        await truth_dare_callback(q, context, data)
    elif data.startswith("give:"):
        gid=int(data.split(":")[1]); c=db()
        active=c.execute("SELECT active FROM giveaways WHERE id=?",(gid,)).fetchone()
        if not active or not active["active"]:
            c.close(); await q.answer("This giveaway has ended.",show_alert=True); return
        c.execute("INSERT OR IGNORE INTO giveaway_users(gid,user) VALUES(?,?)",(gid,q.from_user.id))
        c.commit(); c.close()
        await q.answer("You're entered in the giveaway! 🎉",show_alert=True)
    elif data.startswith("conf:"):
        await confession_callback(q, context, data)
    elif data.startswith("whisper:"):
        token=data.split(":",1)[1]
        item=context.bot_data.get("whispers",{}).get(token)
        if not item:
            await q.answer("This whisper has expired.",show_alert=True)
        elif (q.from_user.username or "").lower()!=item["target"]:
            await q.answer("This whisper is only for its intended recipient.",show_alert=True)
        else:
            await q.answer(item["text"],show_alert=True)
    elif data.startswith("rps:"):
        choice=data.split(":")[1]; bot_choice=random.choice(["rock","paper","scissors"])
        result="Draw!" if choice==bot_choice else ("You win!" if (choice,bot_choice) in [("rock","scissors"),("paper","rock"),("scissors","paper")] else "Bot wins!")
        if result=="You win!": add_reward(q.message.chat_id,q.from_user.id,10,20)
        await q.edit_message_text(f"✊ You: {choice}\n🤖 Bot: {bot_choice}\n{result}\n{BRAND}")
    elif data.startswith("ttt:"):
        await ttt_callback(q,context,data)

async def callback_admin(q, context):
    try:
        m=await context.bot.get_chat_member(q.message.chat_id,q.from_user.id)
        return m.status in ("administrator","creator")
    except Exception:
        return False

def settings_text(row):
    return "🛠 *WIZARD ADMIN PANEL*\n" + "\n".join(
        f"{label}: {'🟢 ON' if row[key] else '🔴 OFF'}"
        for key,label in [("welcome","Welcome"),("antilink","Anti-Link"),("antispam","Anti-Spam"),("badword","Bad-Word Filter"),("night","Night Mode")]
    ) + f"\n\n{BRAND}"

def settings_keyboard(row):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Welcome {'ON' if row['welcome'] else 'OFF'}",callback_data="setting:welcome")],
        [InlineKeyboardButton(f"Anti-Link {'ON' if row['antilink'] else 'OFF'}",callback_data="setting:antilink")],
        [InlineKeyboardButton(f"Anti-Spam {'ON' if row['antispam'] else 'OFF'}",callback_data="setting:antispam")],
        [InlineKeyboardButton(f"Bad-Word {'ON' if row['badword'] else 'OFF'}",callback_data="setting:badword")],
        [InlineKeyboardButton(f"Night Mode {'ON' if row['night'] else 'OFF'}",callback_data="setting:night")]
    ])

async def settings(update, context):
    if not await admin_required(update,context): return
    c=db(); c.execute("INSERT OR IGNORE INTO settings(chat) VALUES(?)",(update.effective_chat.id,))
    row=c.execute("SELECT * FROM settings WHERE chat=?",(update.effective_chat.id,)).fetchone(); c.commit(); c.close()
    await update.effective_message.reply_text(settings_text(row),parse_mode=ParseMode.MARKDOWN,reply_markup=settings_keyboard(row))

async def member_update(update, context):
    result=update.chat_member
    if not result: return
    old=result.old_chat_member; new=result.new_chat_member
    joined=old.status in ("left","kicked") and new.status in ("member","administrator")
    left=old.status in ("member","administrator") and new.status in ("left","kicked")
    chat=result.chat
    c=db(); c.execute("INSERT OR IGNORE INTO settings(chat) VALUES(?)",(chat.id,))
    row=c.execute("SELECT welcome FROM settings WHERE chat=?",(chat.id,)).fetchone(); c.commit(); c.close()
    if not row or not row["welcome"]: return
    user=new.user if joined else old.user
    count=await context.bot.get_chat_member_count(chat.id)
    if joined:
        msg=(f"╭━━━━━━━━━━━━━━━━━━╮\n"
             f"      ᴡᴇʟᴄᴏᴍᴇ ✨\n"
             f"╰━━━━━━━━━━━━━━━━━━╯\n"
             f"👤 Name: {user.mention_html()}\n"
             f"🔖 Username: @{user.username or 'not set'}\n"
             f"🆔 ID: <code>{user.id}</code>\n"
             f"👥 Members: <b>{count}</b>\n"
             f"🕒 Joined: {now_text()}\n\n{BRAND}")
        kb=InlineKeyboardMarkup([[InlineKeyboardButton("📜 Rules",callback_data="rules_show"),
             InlineKeyboardButton("🎮 Games",callback_data="menu_games"),
             InlineKeyboardButton("🛠 Help Menu",callback_data="menu_home")]])
        await context.bot.send_message(chat.id,msg,parse_mode=ParseMode.HTML,reply_markup=kb)
    elif left:
        await context.bot.send_message(chat.id,f"👋 {user.full_name} left the group.\nMembers: {count}\n{BRAND}")

async def chat_message(update, context):
    msg=update.effective_message
    if not msg or not update.effective_user or update.effective_user.is_bot: return
    chat=update.effective_chat; user=update.effective_user
    ensure_user(chat.id,user.id,user.full_name)
    if group_only(update):
        leveled,level=add_reward(chat.id,user.id,xp=XP_PER_MESSAGE)
        if leveled:
            await msg.reply_text(f"🎉 {user.mention_html()} reached level {level}!\n{BRAND}",parse_mode=ParseMode.HTML)
        c=db(); c.execute("INSERT OR IGNORE INTO settings(chat) VALUES(?)",(chat.id,))
        cfg=c.execute("SELECT * FROM settings WHERE chat=?",(chat.id,)).fetchone()
        if cfg["antilink"] and re.search(r"(https?://|t\.me/|www\.)",msg.text or "",re.I):
            with contextlib.suppress(Exception): await msg.delete()
            c.close(); return
        if cfg["badword"] and any(w in (msg.text or "").lower().split() for w in BAD_WORDS):
            with contextlib.suppress(Exception): await msg.delete()
            c.close(); return
        if cfg["night"] and (msg.photo or msg.sticker or msg.video or re.search(r"https?://",msg.text or "")):
            with contextlib.suppress(Exception): await msg.delete()
            c.close(); return
        if cfg["antispam"]:
            key=f"flood:{chat.id}:{user.id}"
            hist=context.user_data.setdefault(key,[])
            now=time.time(); hist[:]=[t for t in hist if now-t<5]; hist.append(now)
            if len(hist)>7:
                with contextlib.suppress(Exception):
                    await context.bot.restrict_chat_member(chat.id,user.id,ChatPermissions(can_send_messages=False),until_date=int(now+30))
                await msg.reply_text("⚠️ Flood protection: short mute applied.")
        c.close()
        if msg.text:
            c=db(); filters_rows=c.execute("SELECT trigger,reply FROM filters WHERE chat=?",(chat.id,)).fetchall(); c.close()
            text=msg.text.lower()
            for f in filters_rows:
                if f["trigger"].lower() in text:
                    await msg.reply_text(f["reply"]); break
        if msg.reply_to_message and msg.reply_to_message.from_user:
            target=msg.reply_to_message.from_user.id
            row=get_user(chat.id,target)
            if row and row["afk"]:
                await msg.reply_text(f"💤 {row['name']} is AFK: {row['afk']}")
    # Private confession intake
    if chat.type==ChatType.PRIVATE and context.user_data.get("confess_chat"):
        target=context.user_data.pop("confess_chat")
        c=db(); cur=c.execute("INSERT INTO confessions(chat,text) VALUES(?,?)",(target,msg.text or "[media confession]"))
        cid=cur.lastrowid; c.commit(); c.close()
        try:
            admins=await context.bot.get_chat_administrators(target)
            kb=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Approve",callback_data=f"conf:yes:{cid}"),
                                      InlineKeyboardButton("❌ Reject",callback_data=f"conf:no:{cid}")]])
            for a in admins:
                await context.bot.send_message(a.user.id,f"🕵️ Anonymous confession #{cid}\n\n{(msg.text or '[media]')[:3000]}",reply_markup=kb)
            await msg.reply_text("Your confession was sent to group admins for review.")
        except Exception:
            await msg.reply_text("I couldn't reach the group admins. Add me to the linked group and try again.")

async def confession_callback(q,context,data):
    _,decision,cid=data.split(":")
    if not await callback_admin(q,context):
        await q.answer("Only group admins can review this.",show_alert=True); return
    c=db(); row=c.execute("SELECT * FROM confessions WHERE id=?",(int(cid),)).fetchone()
    if not row or row["status"]!="pending":
        c.close(); await q.answer("Already reviewed."); return
    status="approved" if decision=="yes" else "rejected"
    c.execute("UPDATE confessions SET status=? WHERE id=?",(status,int(cid))); c.commit(); c.close()
    if decision=="yes":
        await context.bot.send_message(row["chat"],f"╭─── ✦ ᴀɴᴏɴʏᴍᴏᴜs ✦ ───╮\n\n{row['text']}\n\n╰── {BRAND} ──╯")
    await q.edit_message_text(f"Confession #{cid}: {status}.")

# ---------------- Moderation commands ----------------
async def warn(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: await update.effective_message.reply_text("Reply to a user's message: /warn [reason]"); return
    chat=update.effective_chat.id; uid=target.from_user.id
    ensure_user(chat,uid,target.from_user.full_name)
    c=db(); c.execute("UPDATE users SET warns=warns+1 WHERE chat=? AND user=?",(chat,uid))
    row=c.execute("SELECT warns FROM users WHERE chat=? AND user=?",(chat,uid)).fetchone(); c.commit(); c.close()
    if row["warns"]>=3:
        with contextlib.suppress(Exception):
            await context.bot.restrict_chat_member(chat,uid,ChatPermissions(can_send_messages=False),until_date=int(time.time()+3600))
        await update.effective_message.reply_text(f"⚠️ 3 warnings reached. {target.from_user.full_name} muted for 1 hour.")
    else: await update.effective_message.reply_text(f"⚠️ Warning {row['warns']}/3 issued.")

async def unwarn(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: return
    c=db(); c.execute("UPDATE users SET warns=MAX(0,warns-1) WHERE chat=? AND user=?",(update.effective_chat.id,target.from_user.id)); c.commit(); c.close()
    await update.effective_message.reply_text("Warning removed.")

async def mute(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: await update.effective_message.reply_text("Reply to a user. Optional duration: /mute 10m"); return
    seconds=parse_duration(context.args[0]) if context.args else 3600
    await context.bot.restrict_chat_member(update.effective_chat.id,target.from_user.id,
        ChatPermissions(can_send_messages=False,can_send_audios=False,can_send_documents=False,
                        can_send_photos=False,can_send_videos=False,can_send_video_notes=False,
                        can_send_voice_notes=False),until_date=int(time.time()+seconds))
    await update.effective_message.reply_text("🔇 User muted.")

async def unmute(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: return
    await context.bot.restrict_chat_member(update.effective_chat.id,target.from_user.id,ChatPermissions.all_permissions())
    await update.effective_message.reply_text("🔊 User unmuted.")

async def ban(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: await update.effective_message.reply_text("Reply to a user to ban."); return
    await context.bot.ban_chat_member(update.effective_chat.id,target.from_user.id)
    await update.effective_message.reply_text("🚫 User banned.")

async def kick(update,context):
    if not await admin_required(update,context): return
    target=update.effective_message.reply_to_message
    if not target: return
    await context.bot.ban_chat_member(update.effective_chat.id,target.from_user.id)
    await context.bot.unban_chat_member(update.effective_chat.id,target.from_user.id)
    await update.effective_message.reply_text("👢 User removed.")

async def unban(update,context):
    if not await admin_required(update,context): return
    if not context.args: await update.effective_message.reply_text("Usage: /unban USER_ID"); return
    await context.bot.unban_chat_member(update.effective_chat.id,int(context.args[0]))
    await update.effective_message.reply_text("User unbanned.")

async def purge(update,context):
    if not await admin_required(update,context): return
    msg=update.effective_message
    if not msg.reply_to_message: await msg.reply_text("Reply to the first message to purge from."); return
    start_id=msg.reply_to_message.message_id
    ids=list(range(start_id,msg.message_id+1))
    for i in range(0,len(ids),100):
        with contextlib.suppress(Exception): await context.bot.delete_messages(update.effective_chat.id,ids[i:i+100])
    with contextlib.suppress(Exception): await msg.reply_text("🧹 Purged.")

async def pin(update,context):
    if not await admin_required(update,context): return
    if not update.effective_message.reply_to_message: return
    await update.effective_message.reply_to_message.pin()
    await update.effective_message.reply_text("📌 Pinned.")

async def setrules(update,context):
    if not await admin_required(update,context): return
    rules=" ".join(context.args).strip()
    if not rules: await update.effective_message.reply_text("Usage: /setrules Your group rules"); return
    c=db(); c.execute("INSERT OR IGNORE INTO settings(chat) VALUES(?)",(update.effective_chat.id,))
    c.execute("UPDATE settings SET rules=? WHERE chat=?",(rules,update.effective_chat.id)); c.commit(); c.close()
    await update.effective_message.reply_text("📜 Group rules updated.")

async def rules(update,context):
    c=db(); row=c.execute("SELECT rules FROM settings WHERE chat=?",(update.effective_chat.id,)).fetchone(); c.close()
    await update.effective_message.reply_text((row["rules"] if row and row["rules"] else DEFAULT_RULES)+f"\n\n{BRAND}")

async def filter_add(update,context):
    if not await admin_required(update,context): return
    raw=update.effective_message.text.partition(" ")[2]
    trigger,sep,reply=raw.partition(" ")
    if not sep: await update.effective_message.reply_text("Usage: /filter trigger reply text"); return
    c=db(); c.execute("INSERT OR REPLACE INTO filters(chat,trigger,reply) VALUES(?,?,?)",(update.effective_chat.id,trigger.lower(),reply)); c.commit(); c.close()
    await update.effective_message.reply_text(f"Filter '{trigger}' saved.")

async def filter_stop(update,context):
    if not await admin_required(update,context): return
    if not context.args: return
    c=db(); c.execute("DELETE FROM filters WHERE chat=? AND trigger=?",(update.effective_chat.id,context.args[0].lower())); c.commit(); c.close()
    await update.effective_message.reply_text("Filter removed.")

# ---------------- Economy ----------------
async def profile(update,context):
    u=update.effective_user; chat=update.effective_chat.id
    ensure_user(chat,u.id,u.full_name); row=get_user(chat,u.id)
    await update.effective_message.reply_text(
        f"╭━━━ ✦ ᴘʀᴏғɪʟᴇ ✦ ━━━╮\n👤 {u.full_name}\n⭐ Level: {row['level']}\n✨ XP: {row['xp']}\n🪙 Coins: {row['coins']}\n🏷 Title: {row['title'] or 'Rookie'}\n{BRAND}")

async def daily(update,context):
    chat=update.effective_chat.id; uid=update.effective_user.id
    ensure_user(chat,uid,update.effective_user.full_name)
    c=db(); row=c.execute("SELECT last_daily FROM users WHERE chat=? AND user=?",(chat,uid)).fetchone()
    now=time.time()
    if now-row["last_daily"]<86400:
        wait=int(86400-(now-row["last_daily"])); c.close()
        await update.effective_message.reply_text(f"Daily already claimed. Try in {wait//3600}h {(wait%3600)//60}m."); return
    c.execute("UPDATE users SET last_daily=?,coins=coins+250,xp=xp+30 WHERE chat=? AND user=?",(now,chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text("🎁 Daily reward: +250 coins and +30 XP!")

async def work(update,context):
    chat=update.effective_chat.id; uid=update.effective_user.id
    ensure_user(chat,uid,update.effective_user.full_name)
    c=db(); row=c.execute("SELECT last_work FROM users WHERE chat=? AND user=?",(chat,uid)).fetchone()
    now=time.time()
    if now-row["last_work"]<3600: c.close(); await update.effective_message.reply_text("Work cooldown: one hour."); return
    earned=random.randint(40,120)
    c.execute("UPDATE users SET last_work=?,coins=coins+?,xp=xp+15 WHERE chat=? AND user=?",(now,earned,chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text(f"💼 You completed a task and earned {earned} coins +15 XP.")

async def rob(update,context):
    chat=update.effective_chat.id; uid=update.effective_user.id
    ensure_user(chat,uid,update.effective_user.full_name)
    c=db(); row=c.execute("SELECT last_rob,coins FROM users WHERE chat=? AND user=?",(chat,uid)).fetchone()
    now=time.time()
    if now-row["last_rob"]<1800: c.close(); await update.effective_message.reply_text("Rob cooldown: 30 minutes."); return
    success=random.random()<0.45
    if success:
        amount=random.randint(20,100); delta=amount; text=f"🥷 Successful! You found {amount} coins."
    else:
        amount=min(row["coins"],random.randint(10,50)); delta=-amount; text=f"🚨 Failed! You paid a {amount}-coin fine."
    c.execute("UPDATE users SET last_rob=?,coins=MAX(0,coins+?) WHERE chat=? AND user=?",(now,delta,chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text(text)

async def bet(update,context):
    if not context.args or not context.args[0].isdigit(): await update.effective_message.reply_text("Usage: /bet amount"); return
    amount=int(context.args[0]); chat=update.effective_chat.id; uid=update.effective_user.id
    ensure_user(chat,uid,update.effective_user.full_name); row=get_user(chat,uid)
    if amount<1 or amount>row["coins"]: await update.effective_message.reply_text("Invalid amount or insufficient coins."); return
    won=random.random()<0.48; delta=amount if won else -amount
    c=db(); c.execute("UPDATE users SET coins=coins+? WHERE chat=? AND user=?",(delta,chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text(("🎉 You won " if won else "😅 You lost ")+f"{amount} coins.")

async def pay(update,context):
    msg=update.effective_message
    if not msg.reply_to_message or not context.args or not context.args[0].isdigit():
        await msg.reply_text("Reply to a user: /pay amount"); return
    amount=int(context.args[0]); sender=update.effective_user.id; receiver=msg.reply_to_message.from_user
    chat=update.effective_chat.id
    ensure_user(chat,sender,update.effective_user.full_name); ensure_user(chat,receiver.id,receiver.full_name)
    c=db(); row=c.execute("SELECT coins FROM users WHERE chat=? AND user=?",(chat,sender)).fetchone()
    if amount<1 or row["coins"]<amount: c.close(); await msg.reply_text("Insufficient coins or invalid amount."); return
    c.execute("UPDATE users SET coins=coins-? WHERE chat=? AND user=?",(amount,chat,sender))
    c.execute("UPDATE users SET coins=coins+? WHERE chat=? AND user=?",(amount,chat,receiver.id)); c.commit(); c.close()
    await msg.reply_text(f"💸 Sent {amount} coins to {receiver.full_name}.")

async def shop(update,context):
    await update.effective_message.reply_text("🏪 WIZARD SHOP\n/title wizard — Buy the Wizard title (500 coins)\n/title legend — Buy the Legend title (1000 coins)")

async def title_cmd(update,context):
    if not context.args: return
    title=context.args[0].lower(); costs={"wizard":500,"legend":1000}
    if title not in costs: await update.effective_message.reply_text("Available: wizard, legend"); return
    chat=update.effective_chat.id; uid=update.effective_user.id; ensure_user(chat,uid,update.effective_user.full_name)
    c=db(); row=c.execute("SELECT coins FROM users WHERE chat=? AND user=?",(chat,uid)).fetchone()
    if row["coins"]<costs[title]: c.close(); await update.effective_message.reply_text("Not enough coins."); return
    c.execute("UPDATE users SET coins=coins-?,title=? WHERE chat=? AND user=?",(costs[title],title.title(),chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text(f"🏷 Title unlocked: {title.title()}!")

async def leaderboard(update,context):
    c=db(); rows=c.execute("SELECT name,xp,coins,level FROM users WHERE chat=? ORDER BY xp DESC LIMIT 10",(update.effective_chat.id,)).fetchall(); c.close()
    text="🏆 *TOP XP LEADERBOARD*\n"
    for i,r in enumerate(rows,1): text+=f"{i}. {r['name']} — Lv.{r['level']} | {r['xp']} XP | {r['coins']} coins\n"
    await update.effective_message.reply_text(text,parse_mode=ParseMode.MARKDOWN)

# ---------------- Fun / truth dare ----------------
async def ship(update,context):
    if not update.effective_message.reply_to_message:
        await update.effective_message.reply_text("Reply to someone with /ship"); return
    a=update.effective_user.full_name; b=update.effective_message.reply_to_message.from_user.full_name
    score=random.randint(0,100); bar="🟩"*(score//10)+"⬜"*(10-score//10)
    await update.effective_message.reply_text(f"💞 {a} + {b}\n{bar} {score}%\nJust for fun! {BRAND}")

async def couple(update,context):
    c=db(); rows=c.execute("SELECT user,name FROM users WHERE chat=? ORDER BY RANDOM() LIMIT 2",(update.effective_chat.id,)).fetchall(); c.close()
    if len(rows)<2:
        await update.effective_message.reply_text("Not enough known group members yet. Let people chat first!"); return
    score=random.randint(0,100); bar="💗"*(score//10)+"🤍"*(10-score//10)
    await update.effective_message.reply_text(f"💞 COUPLE OF THE DAY\n{rows[0]['name']} + {rows[1]['name']}\n{bar} {score}%\nJust for fun! {BRAND}")

async def roast(update,context):
    lines=["Your Wi-Fi has more connection than your jokes.","You bring a whole new meaning to loading…","Even autocorrect gave up trying to understand you.","Your alarm clock files a complaint every morning."]
    await update.effective_message.reply_text(random.choice(lines)+" 😄")

async def compliment(update,context):
    lines=["Your energy makes the chat brighter! ✨","You have a talent for making people feel welcome.","Your creativity deserves a spotlight! 🌟","You make teamwork look easy."]
    await update.effective_message.reply_text(random.choice(lines))

async def afk(update,context):
    reason=" ".join(context.args) or "Away for a while"
    chat=update.effective_chat.id; uid=update.effective_user.id
    ensure_user(chat,uid,update.effective_user.full_name)
    c=db(); c.execute("UPDATE users SET afk=? WHERE chat=? AND user=?",(reason,chat,uid)); c.commit(); c.close()
    await update.effective_message.reply_text(f"💤 AFK enabled: {reason}")

async def truth_dare(update,context):
    if not group_only(update): await update.effective_message.reply_text("Use this in a group."); return
    await update.effective_message.reply_text("🎲 TRUTH OR DARE\nChoose your challenge:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💬 Truth",callback_data="td:truth"),
        InlineKeyboardButton("🔥 Dare",callback_data="td:dare")],
        [InlineKeyboardButton("🎲 Random",callback_data="td:random")]]))

async def truth_dare_callback(q,context,data):
    kind=data.split(":")[1]
    if kind=="random": kind=random.choice(["truth","dare"])
    items=TRUTHS if kind=="truth" else DARES
    c=db(); used={r["item"] for r in c.execute("SELECT item FROM used WHERE chat=? AND kind=?",(q.message.chat_id,kind)).fetchall()}
    remaining=[i for i in range(len(items)) if i not in used]
    if not remaining:
        c.execute("DELETE FROM used WHERE chat=? AND kind=?",(q.message.chat_id,kind)); remaining=list(range(len(items)))
    idx=random.choice(remaining); c.execute("INSERT OR IGNORE INTO used(chat,kind,item) VALUES(?,?,?)",(q.message.chat_id,kind,idx)); c.commit(); c.close()
    context.chat_data[f"td:{q.message.chat_id}"]={"user":q.from_user.id,"kind":kind,"idx":idx}
    await q.edit_message_text(f"{'💬 TRUTH' if kind=='truth' else '🔥 DARE'}\n\n{items[idx]}\n\n{BRAND}",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Completed (+50 Coins)",callback_data="td:done"),
        InlineKeyboardButton("⏭ Skip (-30 Coins)",callback_data="td:skip")]]))

async def td_result(update,context):
    q=update.callback_query; await q.answer()
    state=context.chat_data.get(f"td:{q.message.chat_id}")
    if not state or state["user"]!=q.from_user.id:
        await q.answer("This challenge belongs to another player.",show_alert=True); return
    delta=50 if q.data=="td:done" else -30
    add_reward(q.message.chat_id,q.from_user.id,10 if delta>0 else 0,delta)
    await q.edit_message_text("Challenge completed! +50 coins 🎉" if delta>0 else "Challenge skipped. -30 coins.")

async def spin(update,context):
    if not group_only(update): return
    try:
        members=await context.bot.get_chat_administrators(update.effective_chat.id)
        names=[m.user.full_name for m in members if not m.user.is_bot]
        await update.effective_message.reply_text("🍾 Spin result: "+random.choice(names))
    except Exception:
        await update.effective_message.reply_text("I need permission to inspect group members. Try again after granting admin rights.")

async def rps(update,context):
    await update.effective_message.reply_text("Choose your move:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✊ Rock",callback_data="rps:rock"),
        InlineKeyboardButton("✋ Paper",callback_data="rps:paper"),
        InlineKeyboardButton("✌️ Scissors",callback_data="rps:scissors")]]))

# ---------------- Chor Police ----------------
async def chorpolice(update,context):
    if not group_only(update): await update.effective_message.reply_text("Use in a group."); return
    games=context.bot_data.setdefault("chor_games",{})
    key=str(update.effective_chat.id)
    if key in games and games[key].get("active"):
        await update.effective_message.reply_text("A Chor-Police match is already running."); return
    games[key]={"players":{},"active":True,"round":0,"scores":{},"roles":{}}
    kb=InlineKeyboardMarkup([[InlineKeyboardButton("🎮 Join Game",callback_data="cp:join"),
                              InlineKeyboardButton("🚀 Start",callback_data="cp:start")]])
    await update.effective_message.reply_text(f"👑 RAJA MANTRI CHOR SIPAHI\nNeed exactly 4 players. Join the lobby!\n{BRAND}",reply_markup=kb)

async def chor_callback(q,context):
    games=context.bot_data.setdefault("chor_games",{}); key=str(q.message.chat_id); game=games.get(key)
    if not game or not game.get("active"): await q.answer("No active game.",show_alert=True); return
    if q.data=="cp:join":
        game["players"][str(q.from_user.id)]=q.from_user.full_name
        await q.answer(f"Joined! {len(game['players'])}/4")
        await q.edit_message_text(f"👑 CHOR-POLICE LOBBY\nPlayers: {len(game['players'])}/4\n"+"\n".join(game["players"].values()),
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎮 Join Game",callback_data="cp:join"),InlineKeyboardButton("🚀 Start",callback_data="cp:start")]]))
    elif q.data=="cp:start":
        if len(game["players"])!=4: await q.answer("Need exactly 4 players.",show_alert=True); return
        roles=["👑 Raja — 1000 pts","🧠 Mantri — 800 pts","👮 Police/Sipahi — 500 pts","🥷 Chor — 0 pts"]
        ids=list(game["players"]); random.shuffle(ids); game["roles"]=dict(zip(ids,roles))
        for uid in ids: game["scores"].setdefault(uid,0)
        rows=[[InlineKeyboardButton("🔐 Check my secret role",callback_data=f"role:{uid}")] for uid in ids]
        await q.edit_message_text("Roles assigned! Each player taps their own secret-role button.\n\n👑 Raja: "+game["players"][next(uid for uid in ids if "Raja" in game["roles"][uid])] +
            f"\n\n{BRAND}",reply_markup=InlineKeyboardMarkup(rows))
        police=next(uid for uid in ids if "Police" in game["roles"][uid])
        choices=[[InlineKeyboardButton(game["players"][uid],callback_data=f"cp:guess:{uid}")] for uid in ids if uid!=police and "Raja" not in game["roles"][uid]]
        await context.bot.send_message(q.message.chat_id,f"👮 {game['players'][police]}, choose who you think is the Chor!",reply_markup=InlineKeyboardMarkup(choices))
        game["police"]=police

async def chor_guess(q,context):
    game=context.bot_data.get("chor_games",{}).get(str(q.message.chat_id))
    if not game or q.from_user.id!=int(game.get("police",0)):
        await q.answer("Only Police can make the guess.",show_alert=True); return
    target=q.data.split(":")[2]
    if "Chor" in game["roles"].get(target,""):
        game["scores"][str(q.from_user.id)]+=500; text=f"🚨 Chor caught! Police wins the round. +500 points."
        add_reward(q.message.chat_id,q.from_user.id,50,100)
    else:
        game["scores"][target]+=500; text=f"🥷 Wrong guess! The Chor steals Police's points. Savage escape!"
        add_reward(q.message.chat_id,int(target),50,100)
    game["active"]=False
    await q.edit_message_text(text+"\n\n🏆 SCOREBOARD\n"+"\n".join(f"{game['players'][u]}: {s}" for u,s in game["scores"].items())+f"\n{BRAND}")

# ---------------- TTT ----------------
async def ttt(update,context):
    if not group_only(update): return
    board=["⬜"]*9
    context.chat_data["ttt"]={"board":board,"players":[update.effective_user.id],"turn":update.effective_user.id}
    await update.effective_message.reply_text("⭕ Tic-Tac-Toe — another player can join by tapping a square.",
        reply_markup=ttt_keyboard(board))

def ttt_keyboard(board):
    return InlineKeyboardMarkup([[InlineKeyboardButton(board[r*3+c],callback_data=f"ttt:{r*3+c}") for c in range(3)] for r in range(3)])

async def ttt_callback(q,context,data):
    state=context.chat_data.get("ttt")
    if not state: await q.answer("Start with /ttt"); return
    uid=q.from_user.id
    if uid not in state["players"]:
        if len(state["players"])<2: state["players"].append(uid)
        else: await q.answer("This game already has two players.",show_alert=True); return
    if uid!=state["turn"]: await q.answer("Wait for your turn.",show_alert=True); return
    idx=int(data.split(":")[1])
    if state["board"][idx]!="⬜": await q.answer("Square already used."); return
    mark="❌" if state["players"].index(uid)==0 else "⭕"
    state["board"][idx]=mark
    lines=[(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    winner=any(all(state["board"][i]==mark for i in line) for line in lines)
    if winner:
        add_reward(q.message.chat_id,uid,25,50); context.chat_data.pop("ttt",None)
        await q.edit_message_text(f"{mark} wins! +50 coins 🎉"); return
    if all(x!="⬜" for x in state["board"]):
        context.chat_data.pop("ttt",None); await q.edit_message_text("It's a draw!"); return
    state["turn"]=state["players"][1-state["players"].index(uid)] if len(state["players"])==2 else uid
    await q.edit_message_reply_markup(reply_markup=ttt_keyboard(state["board"]))
    await q.answer("Move saved.")

async def wordchain(update,context):
    if not context.args:
        await update.effective_message.reply_text("Start with /wordchain word"); return
    word=context.args[0].lower()
    state=context.chat_data.get("wordchain")
    if state and word[0]!=state[-1]:
        await update.effective_message.reply_text(f"Word must start with '{state[-1]}'."); return
    if state and word in context.chat_data.setdefault("word_used",set()):
        await update.effective_message.reply_text("That word was already used."); return
    context.chat_data["wordchain"]=word[-1]
    context.chat_data.setdefault("word_used",set()).add(word)
    add_reward(update.effective_chat.id,update.effective_user.id,5,10)
    await update.effective_message.reply_text(f"🔗 {word} → next word starts with **{word[-1].upper()}** (+10 coins)",parse_mode=ParseMode.MARKDOWN)

# ---------------- Utilities ----------------
def parse_duration(value):
    m=re.fullmatch(r"(\d+)(s|m|h|d)",value.lower())
    if not m: return 600
    n=int(m.group(1)); return n*{"s":1,"m":60,"h":3600,"d":86400}[m.group(2)]

async def remind(update,context):
    if len(context.args)<2:
        await update.effective_message.reply_text("Usage: /remind 10m drink water"); return
    seconds=parse_duration(context.args[0]); message=" ".join(context.args[1:])
    if seconds>7*86400: await update.effective_message.reply_text("Maximum reminder is 7 days."); return
    chat=update.effective_chat.id; uid=update.effective_user.id
    await update.effective_message.reply_text(f"⏰ Reminder set for {context.args[0]}.")
    async def later():
        await asyncio.sleep(seconds)
        with contextlib.suppress(Exception): await context.bot.send_message(chat,f"⏰ {update.effective_user.mention_html()}: {message}",parse_mode=ParseMode.HTML)
    schedule(later())

async def calc(update,context):
    expr=" ".join(context.args)
    allowed=(ast.Expression,ast.BinOp,ast.UnaryOp,ast.Constant,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,ast.Pow,ast.USub,ast.UAdd,ast.Load)
    try:
        tree=ast.parse(expr,mode="eval")
        nodes=list(ast.walk(tree))
        if len(expr)>150 or len(nodes)>40 or any(not isinstance(n,allowed) for n in nodes): raise ValueError()
        for node in nodes:
            if isinstance(node,ast.Constant) and (not isinstance(node.value,(int,float)) or abs(node.value)>10**12): raise ValueError()
            if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Pow):
                if not isinstance(node.right,ast.Constant) or abs(node.right.value)>100: raise ValueError()
        result=eval(compile(tree,"<calc>","eval"),{"__builtins__":{}},{})
        if isinstance(result,(int,float)) and abs(result)<1e100: await update.effective_message.reply_text(str(result))
        else: raise ValueError()
    except Exception:
        await update.effective_message.reply_text("Invalid or unsafe expression.")

async def password(update,context):
    length=16
    if context.args:
        try: length=max(8,min(64,int(context.args[0])))
        except ValueError: length=16
    chars=string.ascii_letters+string.digits+"!@#$%^&*()-_=+"
    value="".join(secrets.choice(chars) for _ in range(length))
    await update.effective_message.reply_text(f"🔐 <code>{value}</code>",parse_mode=ParseMode.HTML)

async def qr_cmd(update,context):
    if qrcode is None: await update.effective_message.reply_text("Install optional package: pip install qrcode[pil]"); return
    data=" ".join(context.args)
    if not data: await update.effective_message.reply_text("Usage: /qr text"); return
    img=qrcode.make(data); bio=io.BytesIO(); bio.name="wizard_qr.png"; img.save(bio,format="PNG"); bio.seek(0)
    await update.effective_message.reply_photo(photo=bio,caption=BRAND)

async def wiki(update,context):
    if aiohttp is None: await update.effective_message.reply_text("Install aiohttp: pip install aiohttp"); return
    topic=" ".join(context.args)
    if not topic: await update.effective_message.reply_text("Usage: /wiki topic"); return
    url="https://en.wikipedia.org/api/rest_v1/page/summary/"+topic.replace(" ","_")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url,timeout=12) as r: data=await r.json()
        await update.effective_message.reply_text((data.get("extract") or "No summary found.")[:3500])
    except Exception: await update.effective_message.reply_text("Wikipedia lookup failed. Try another topic.")

async def weather(update,context):
    if aiohttp is None: await update.effective_message.reply_text("Install aiohttp: pip install aiohttp"); return
    city=" ".join(context.args)
    if not city: await update.effective_message.reply_text("Usage: /weather city"); return
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get("https://wttr.in/"+city.replace(" ","+")+"?format=j1",timeout=12) as r: d=await r.json()
        cur=d["current_condition"][0]
        await update.effective_message.reply_text(f"🌦 {city}\n🌡 {cur['temp_C']}°C (feels {cur['FeelsLikeC']}°C)\n💧 Humidity: {cur['humidity']}%\n🌬 Wind: {cur['windspeedKmph']} km/h")
    except Exception: await update.effective_message.reply_text("Weather lookup failed. Check the city name.")

async def translate(update,context):
    if GoogleTranslator is None: await update.effective_message.reply_text("Install deep-translator: pip install deep-translator"); return
    if len(context.args)<2: await update.effective_message.reply_text("Usage: /tr hi text to translate"); return
    lang=context.args[0]
    try:
        result=await asyncio.to_thread(GoogleTranslator(source="auto",target=lang).translate," ".join(context.args[1:]))
        await update.effective_message.reply_text(result[:4000])
    except Exception: await update.effective_message.reply_text("Translation failed. Check the language code.")

async def tts(update,context):
    if gTTS is None: await update.effective_message.reply_text("Install gTTS: pip install gTTS"); return
    text=" ".join(context.args)
    if not text: await update.effective_message.reply_text("Usage: /tts Hello world"); return
    try:
        audio=io.BytesIO()
        await asyncio.to_thread(lambda:gTTS(text=text,lang="hi").write_to_fp(audio))
        audio.seek(0); audio.name="wizard.mp3"
        await update.effective_message.reply_voice(audio)
    except Exception: await update.effective_message.reply_text("TTS failed. Check your internet connection.")

async def pomodoro(update,context):
    minutes=25
    if context.args:
        try: minutes=max(1,min(120,int(context.args[0])))
        except ValueError: minutes=25
    await update.effective_message.reply_text(f"🍅 Focus session started: {minutes} minutes. Stay focused!")
    chat=update.effective_chat.id; uid=update.effective_user
    async def finish():
        await asyncio.sleep(minutes*60)
        with contextlib.suppress(Exception): await context.bot.send_message(chat,f"⏰ {uid.mention_html()} Focus session complete! Take a 5-minute break. {BRAND}",parse_mode=ParseMode.HTML)
        await asyncio.sleep(5*60)
        with contextlib.suppress(Exception): await context.bot.send_message(chat,"🌿 Break finished. Ready for another focus session?")
    schedule(finish())

async def todo(update,context):
    uid=update.effective_user.id; args=context.args
    c=db()
    if not args:
        rows=c.execute("SELECT id,text,done FROM tasks WHERE user=? ORDER BY id DESC LIMIT 20",(uid,)).fetchall(); c.close()
        text="\n".join(f"{'✅' if r['done'] else '⬜'} #{r['id']} {r['text']}" for r in rows) or "No tasks yet."
        await update.effective_message.reply_text(text+"\nUse /todo add task or /todo done ID"); return
    if args[0]=="add" and len(args)>1:
        c.execute("INSERT INTO tasks(user,text) VALUES(?,?)",(uid," ".join(args[1:]))); c.commit(); c.close()
        await update.effective_message.reply_text("Task added.")
    elif args[0]=="done" and len(args)>1 and args[1].isdigit():
        c.execute("UPDATE tasks SET done=1 WHERE user=? AND id=?",(uid,int(args[1]))); c.commit(); c.close()
        await update.effective_message.reply_text("Task marked done.")
    else:
        c.close(); await update.effective_message.reply_text("Usage: /todo add task | /todo done ID")

async def note(update,context):
    uid=update.effective_user.id; args=context.args
    if len(args)>=3 and args[0]=="set":
        c=db(); c.execute("INSERT OR REPLACE INTO notes(user,key,value) VALUES(?,?,?)",(uid,args[1]," ".join(args[2:]))); c.commit(); c.close()
        await update.effective_message.reply_text("Note saved.")
    elif len(args)>=2 and args[0]=="get":
        c=db(); row=c.execute("SELECT value FROM notes WHERE user=? AND key=?",(uid,args[1])).fetchone(); c.close()
        await update.effective_message.reply_text(row["value"] if row else "Note not found.")
    else: await update.effective_message.reply_text("Usage: /note set key text | /note get key")

async def whisper_inline(update,context):
    query=update.inline_query
    if not query: return
    raw=query.query.strip()
    m=re.match(r"@([A-Za-z0-9_]{5,})\s+(.+)",raw,re.S)
    if not m:
        await query.answer([],cache_time=1,is_personal=True)
        return
    target,text=m.groups()
    from telegram import InlineQueryResultArticle, InputTextMessageContent
    token=secrets.token_urlsafe(9)
    context.bot_data.setdefault("whispers",{})[token]={"target":target.lower(),"text":text[:1000],"created":time.time()}
    # Keep the secret out of the posted message; only the named recipient can reveal it.
    result=InlineQueryResultArticle(
        id=token,
        title=f"Private whisper to @{target}",
        input_message_content=InputTextMessageContent(f"🔐 A private whisper for @{target}. Only the intended recipient can reveal it.\n{BRAND}"),
        description="The recipient can tap the reveal button.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔐 Reveal whisper",callback_data=f"whisper:{token}")]])
    )
    await query.answer([result],cache_time=0,is_personal=True)

# ---------------- Media conversions ----------------
async def img2pdf(update,context):
    if PdfWriter is None or Image is None:
        await update.effective_message.reply_text("Install: pip install pypdf pillow"); return
    await update.effective_message.reply_text("Send photos one by one, then /makepdf. (Photos are collected only during this chat session.)")
    context.user_data["pdf_images"]=[]

async def collect_photo(update,context):
    if "pdf_images" in context.user_data:
        photo=update.effective_message.photo[-1]
        f=await photo.get_file(); data=await f.download_as_bytearray()
        context.user_data["pdf_images"].append(bytes(data))
        await update.effective_message.reply_text(f"Photo added ({len(context.user_data['pdf_images'])}). Send more or /makepdf.")

async def makepdf(update,context):
    docs=context.user_data.pop("pdf_docs",[])
    if docs:
        try:
            writer=PdfWriter()
            for data in docs: writer.append(PdfReader(io.BytesIO(data)))
            out=io.BytesIO(); out.name="wizard_merged.pdf"; writer.write(out); out.seek(0)
            await update.effective_message.reply_document(out,caption=BRAND)
        except Exception:
            await update.effective_message.reply_text("Could not merge these PDFs. Check that they are valid and not password-protected.")
        return
    items=context.user_data.pop("pdf_images",[])
    if not items: await update.effective_message.reply_text("No files collected. Start with /img2pdf or /mergepdf."); return
    try:
        images=[]
        for data in items:
            im=Image.open(io.BytesIO(data)).convert("RGB"); images.append(im)
        out=io.BytesIO(); out.name="wizard_photos.pdf"
        images[0].save(out,format="PDF",save_all=True,append_images=images[1:])
        out.seek(0); await update.effective_message.reply_document(out,caption=BRAND)
    except Exception: await update.effective_message.reply_text("Could not create PDF. Check the image files.")

async def mergepdf(update,context):
    if PdfWriter is None: await update.effective_message.reply_text("Install pypdf: pip install pypdf"); return
    context.user_data["pdf_docs"]=[]
    await update.effective_message.reply_text("Now send the PDF files one by one, then use /makepdf to merge them.")

async def collect_document(update,context):
    if "pdf_docs" not in context.user_data: return
    doc=update.effective_message.document
    if not doc or (doc.mime_type!="application/pdf" and not (doc.file_name or "").lower().endswith(".pdf")):
        await update.effective_message.reply_text("Please send a PDF document."); return
    file=await doc.get_file()
    raw=io.BytesIO(); await file.download_to_memory(raw)
    context.user_data["pdf_docs"].append(raw.getvalue())
    await update.effective_message.reply_text(f"PDF added ({len(context.user_data['pdf_docs'])}). Send more or /makepdf.")

async def sticker(update,context):
    if Image is None: await update.effective_message.reply_text("Install Pillow: pip install pillow"); return
    msg=update.effective_message.reply_to_message
    if not msg or not msg.photo: await update.effective_message.reply_text("Reply to a photo with /sticker"); return
    f=await msg.photo[-1].get_file(); raw=io.BytesIO(); await f.download_to_memory(raw); raw.seek(0)
    im=Image.open(raw).convert("RGBA"); im.thumbnail((512,512))
    out=io.BytesIO(); out.name="wizard.webp"; im.save(out,format="WEBP"); out.seek(0)
    await update.effective_message.reply_sticker(out)

async def toimg(update,context):
    if Image is None: await update.effective_message.reply_text("Install Pillow: pip install pillow"); return
    msg=update.effective_message.reply_to_message
    if not msg or not msg.sticker: await update.effective_message.reply_text("Reply to a sticker with /toimg"); return
    f=await msg.sticker.get_file(); raw=io.BytesIO(); await f.download_to_memory(raw); raw.seek(0)
    im=Image.open(raw).convert("RGBA"); out=io.BytesIO(); out.name="sticker.png"; im.save(out,format="PNG"); out.seek(0)
    await update.effective_message.reply_document(out)

async def meme(update,context):
    if Image is None or ImageDraw is None:
        await update.effective_message.reply_text("Install Pillow: pip install pillow"); return
    msg=update.effective_message.reply_to_message
    rawtext=" ".join(context.args); top,sep,bottom=rawtext.partition("|")
    if not msg or not msg.photo or not sep:
        await update.effective_message.reply_text("Reply to a photo: /meme TOP TEXT | BOTTOM TEXT"); return
    f=await msg.photo[-1].get_file(); raw=io.BytesIO(); await f.download_to_memory(raw); raw.seek(0)
    im=Image.open(raw).convert("RGB"); draw=ImageDraw.Draw(im)
    font=ImageFont.load_default()
    draw.text((10,10),top.upper(),fill="white",stroke_width=2,stroke_fill="black",font=font)
    draw.text((10,im.height-25),bottom.upper(),fill="white",stroke_width=2,stroke_fill="black",font=font)
    out=io.BytesIO(); out.name="wizard_meme.jpg"; im.save(out,format="JPEG"); out.seek(0)
    await update.effective_message.reply_photo(out,caption=BRAND)

# ---------------- Giveaway / owner ----------------
async def giveaway(update,context):
    if not await admin_required(update,context): return
    if len(context.args)<2: await update.effective_message.reply_text("Usage: /giveaway 10m prize"); return
    duration=parse_duration(context.args[0]); prize=" ".join(context.args[1:])
    c=db(); cur=c.execute("INSERT INTO giveaways(chat,prize,ends) VALUES(?,?,?)",(update.effective_chat.id,prize,time.time()+duration)); gid=cur.lastrowid; c.commit(); c.close()
    sent=await update.effective_message.reply_text(f"🎉 WIZARD GIVEAWAY\n🎁 Prize: {prize}\n⏳ Ends in {context.args[0]}\n{BRAND}",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎉 Join Giveaway",callback_data=f"give:{gid}")]]))
    c=db(); c.execute("UPDATE giveaways SET msg=? WHERE id=?",(sent.message_id,gid)); c.commit(); c.close()
    async def finish():
        await asyncio.sleep(duration)
        c=db(); users=c.execute("SELECT user FROM giveaway_users WHERE gid=?",(gid,)).fetchall()
        c.execute("UPDATE giveaways SET active=0 WHERE id=?",(gid,)); c.commit(); c.close()
        if users:
            winner=random.choice(users)["user"]
            try:
                member=await context.bot.get_chat_member(update.effective_chat.id,winner)
                name=member.user.mention_html()
                await context.bot.send_message(update.effective_chat.id,f"🏆 Giveaway winner: {name}\nPrize: {prize}\n{BRAND}",parse_mode=ParseMode.HTML)
            except Exception: await context.bot.send_message(update.effective_chat.id,f"🏆 Winner ID: {winner}\nPrize: {prize}\n{BRAND}")
        else: await context.bot.send_message(update.effective_chat.id,"Giveaway ended with no participants.")
    schedule(finish())

async def confess(update,context):
    if update.effective_chat.type!=ChatType.PRIVATE:
        await update.effective_message.reply_text("DM me /confess first, then send your confession."); return
    if not context.args:
        await update.effective_message.reply_text("Usage: /confess GROUP_ID, then send your confession in the next message."); return
    try: target=int(context.args[0])
    except ValueError: await update.effective_message.reply_text("Use the numeric linked group ID."); return
    context.user_data["confess_chat"]=target
    await update.effective_message.reply_text("Send your confession in your next message. Admins will review it anonymously.")

async def broadcast(update,context):
    if not OWNER_ID or update.effective_user.id!=OWNER_ID:
        await update.effective_message.reply_text("Owner only. Set OWNER_ID at the top of the file first."); return
    text=" ".join(context.args)
    if not text: await update.effective_message.reply_text("Usage: /broadcast message"); return
    c=db(); chats=[r["chat"] for r in c.execute("SELECT DISTINCT chat FROM users").fetchall()]; c.close()
    sent=0
    for chat in chats:
        try: await context.bot.send_message(chat,text); sent+=1
        except Exception: continue
    await update.effective_message.reply_text(f"Broadcast delivered to {sent} chats.")

async def stats(update,context):
    if not OWNER_ID or update.effective_user.id!=OWNER_ID:
        await update.effective_message.reply_text("Owner only. Set OWNER_ID at the top of the file first."); return
    c=db(); users=c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]; groups=c.execute("SELECT COUNT(DISTINCT chat) n FROM settings").fetchone()["n"]; c.close()
    await update.effective_message.reply_text(f"📊 Users: {users}\nGroups: {groups}\n{BRAND}")

async def error_handler(update,context):
    log.exception("Unhandled exception",exc_info=context.error)
    if update and update.effective_message:
        with contextlib.suppress(Exception):
            await update.effective_message.reply_text("⚠️ Something went wrong. Please try again.")

def register(app):
    commands={
        "start":start,"help":help_cmd,"settings":settings,
        "warn":warn,"unwarn":unwarn,"mute":mute,"unmute":unmute,"ban":ban,"kick":kick,"unban":unban,"purge":purge,"pin":pin,
        "rules":rules,"setrules":setrules,"filter":filter_add,"stop":filter_stop,
        "profile":profile,"daily":daily,"work":work,"rob":rob,"bet":bet,"pay":pay,"shop":shop,"title":title_cmd,"leaderboard":leaderboard,
        "ship":ship,"couple":couple,"roast":roast,"compliment":compliment,"afk":afk,"td":truth_dare,"truth":truth_dare,"dare":truth_dare,"spin":spin,
        "chorpolice":chorpolice,"ttt":ttt,"rps":rps,"wordchain":wordchain,
        "remind":remind,"calc":calc,"pass":password,"qr":qr_cmd,"wiki":wiki,"weather":weather,"tr":translate,"tts":tts,
        "pomodoro":pomodoro,"todo":todo,"note":note,"img2pdf":img2pdf,"makepdf":makepdf,"mergepdf":mergepdf,
        "sticker":sticker,"toimg":toimg,"meme":meme,"giveaway":giveaway,"confess":confess,"broadcast":broadcast,"stats":stats
    }
    for name,func in commands.items(): app.add_handler(CommandHandler(name,func))
    app.add_handler(CallbackQueryHandler(callbacks,pattern=r"^(menu_|rules_show|setting:|role:|td:(truth|dare|random)$|give:|conf:|whisper:|rps:|ttt:)"))
    app.add_handler(CallbackQueryHandler(chor_callback,pattern=r"^cp:(join|start)$"))
    app.add_handler(CallbackQueryHandler(chor_guess,pattern=r"^cp:guess:"))
    app.add_handler(CallbackQueryHandler(td_result,pattern=r"^td:(done|skip)$"))
    app.add_handler(ChatMemberHandler(member_update,ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(MessageHandler(filters.PHOTO & ~filters.COMMAND,collect_photo))
    app.add_handler(MessageHandler(filters.Document.ALL & ~filters.COMMAND,collect_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,chat_message))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS,chat_message))
    app.add_handler(InlineQueryHandler(whisper_inline))
    app.add_error_handler(error_handler)

def main():
    if not BOT_TOKEN or BOT_TOKEN=="PASTE_YOUR_BOT_TOKEN_HERE":
        raise SystemExit("Set BOT_TOKEN at the top of wizard_mega_bot.py before running.")
    init_db()
    app=Application.builder().token(BOT_TOKEN).build()
    register(app)
    log.info("WIZARD MEGA BOT starting…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__=="__main__":
    main()
