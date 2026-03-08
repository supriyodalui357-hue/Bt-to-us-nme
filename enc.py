import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
import requests
import re
from datetime import datetime

# Your bot token here (get from @BotFather)
BOT_TOKEN = "8035468304:AAH3c8ePZ50cL4AYZt17jsD3fww5Yy2WMyQ"

# Admin user IDs - comma separated list of Telegram User IDs
ADMIN_USER_IDS = "8137727084, 8076328865"  # Add multiple IDs separated by comma

# Convert to list of integers
ADMIN_IDS = [int(id.strip()) for id in ADMIN_USER_IDS.split(',') if id.strip().isdigit()]

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def is_admin(user_id):
    """Check if user is admin"""
    return user_id in ADMIN_IDS

async def notify_admins(context, unauthorized_user, message_type="attempt"):
    """Send notification to all admins when someone tries to use bot"""
    try:
        if message_type == "attempt":
            message = f"""🚨 Unauthorized Access Attempt

👤 User Info:
ID: {unauthorized_user.id}
Username: @{unauthorized_user.username if unauthorized_user.username else 'No username'}
Name: {unauthorized_user.first_name if unauthorized_user.first_name else 'No name'}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

⚠️ This user tried to access your private bot."""
        else:
            message = f"""📊 Bot Checked by Admin

👤 Admin Info:
ID: {unauthorized_user.id}
Username: @{unauthorized_user.username if unauthorized_user.username else 'No username'}

🔍 Checked at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        # Send to all admins
        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=message
                )
            except:
                continue
    except Exception as e:
        logger.error(f"Error notifying admins: {e}")

def is_valid_token(token):
    """Check if token looks valid"""
    # Telegram bot token pattern
    pattern = r'^\d{8,11}:[A-Za-z0-9_-]{35}$'
    return bool(re.match(pattern, token))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await notify_admins(context, user, "attempt")
        await update.message.reply_text(
            f"❌ Access Denied\n\n"
            f"This is a private bot.\n"
            f"Your ID: {user.id}\n"
            f"Admins have been notified."
        )
        return
    
    # Notify other admins
    await notify_admins(context, user, "admin_activity")
    
    admin_list = ', '.join([str(id) for id in ADMIN_IDS])
    welcome_msg = f"""✅ Welcome Admin {user.first_name}

🤖 Private Bot Checker

👑 Admins: {admin_list}

📋 How to use:
Send any bot token to check it.

💡 Example token:
1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

🔒 Security:
• Multiple admins supported
• Instant notifications
• Private access only"""
    
    await update.message.reply_text(welcome_msg)

async def check_bot_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check bot token from any message"""
    user = update.effective_user
    
    # Check if user is admin
    if not is_admin(user.id):
        await notify_admins(context, user, "attempt")
        await update.message.reply_text(
            f"❌ Private Bot\n\n"
            f"Admins have been notified of your attempt.\n"
            f"Your ID: {user.id}"
        )
        return
    
    # Get the message text
    token = update.message.text.strip()
    
    # Check if it's a command
    if token.startswith('/'):
        if token == '/start':
            await start(update, context)
        elif token == '/help':
            await help_command(update, context)
        elif token == '/about':
            await about_command(update, context)
        elif token == '/admins':
            await admins_command(update, context)
        else:
            await update.message.reply_text(
                "❌ Unknown command.\n"
                "Send a bot token to check it."
            )
        return
    
    # Check if it looks like a bot token
    if not is_valid_token(token):
        await update.message.reply_text(
            "❌ Invalid token format.\n\n"
            "✅ Correct format:\n"
            "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz\n\n"
            "❌ Wrong format:\n"
            "/search 123456...\n"
            "Other text\n\n"
            "💡 Get tokens from @BotFather"
        )
        return
    
    # Show typing indicator
    await update.message.chat.send_action(action="typing")
    
    try:
        # Call Telegram API
        api_url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(api_url, timeout=10)
        data = response.json()
        
        if data.get('ok'):
            bot_info = data['result']
            
            # Get bot information
            username = bot_info.get('username', 'N/A')
            bot_id = bot_info.get('id', 'N/A')
            bot_name = bot_info.get('first_name', 'N/A')
            
            # Format capabilities
            can_join = "✅ Yes" if bot_info.get('can_join_groups') else "❌ No"
            can_read = "✅ Yes" if bot_info.get('can_read_all_group_messages') else "❌ No"
            can_inline = "✅ Yes" if bot_info.get('supports_inline_queries') else "❌ No"
            
            # Create single result message - NO MARKDOWN, just plain text
            result = f"""🤖 BOT INFORMATION FOUND

📛 Username: @{username}
🆔 Bot ID: {bot_id}
📝 Bot Name: {bot_name}
✅ Is Bot: Yes

📊 CAPABILITIES:
• Can Join Groups: {can_join}
• Read All Messages: {can_read}
• Inline Queries: {can_inline}

🔑 Token Preview: {token[:10]}...
🕒 Checked At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
            
            # Send only ONE message with the result
            await update.message.reply_text(result)
            
        else:
            error = data.get('description', 'Unknown error')
            await update.message.reply_text(
                f"❌ API Error\n\n"
                f"{error}\n\n"
                f"Please check the token and try again."
            )
            
    except requests.exceptions.ConnectionError:
        await update.message.reply_text("❌ Connection error. Check internet.")
    except requests.exceptions.Timeout:
        await update.message.reply_text("⏰ Timeout. Try again.")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command handler"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await notify_admins(context, user, "attempt")
        await update.message.reply_text("❌ Access denied")
        return
    
    help_msg = """📖 HELP GUIDE

HOW TO USE:
Simply send a bot token.

✅ TOKEN FORMAT:
1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

📋 COMMANDS:
/start - Start bot
/help - This help
/about - Bot info
/admins - List admins

💡 EXAMPLE TOKEN:
1234567890:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw

🔑 Get tokens from @BotFather"""
    
    await update.message.reply_text(help_msg)

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """About command handler"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await update.message.reply_text("❌ Unauthorized")
        return
    
    admin_count = len(ADMIN_IDS)
    admin_list = ', '.join([str(id) for id in ADMIN_IDS])
    
    about_msg = f"""🤖 PRIVATE BOT CHECKER

Version: 3.0
Admins: {admin_count} user{'s' if admin_count > 1 else ''}

FEATURES:
• Multiple admin support
• Instant token checking
• Admin notifications
• Shows exact usernames
• Single message result

ADMIN IDs: {admin_list}"""
    
    await update.message.reply_text(about_msg)

async def admins_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin list"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await update.message.reply_text("❌ Admin only command")
        return
    
    admin_list = '\n'.join([f"• {admin_id}" for admin_id in ADMIN_IDS])
    
    admins_msg = f"""👑 ADMIN LIST

{admin_list}

Total: {len(ADMIN_IDS)} admin{'s' if len(ADMIN_IDS) > 1 else ''}"""
    
    await update.message.reply_text(admins_msg)

def main():
    """Start the bot"""
    # Check if bot token is set
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ ERROR: Set your bot token first!")
        return
    
    # Create bot application
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Add command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(CommandHandler("admins", admins_command))
    
    # Handle ALL text messages
    app.add_handler(MessageHandler(filters.TEXT, check_bot_token))
    
    # Start bot
    print("=" * 50)
    print("🤖 BOT CHECKER PRO")
    print("=" * 50)
    print(f"🔑 Bot Token: {BOT_TOKEN[:10]}...")
    print(f"👑 Admins: {len(ADMIN_IDS)} user(s)")
    print(f"📋 Admin IDs: {ADMIN_IDS}")
    print("🔔 Notifications: ON")
    print("📝 Result: Single message only")
    print("🚀 Starting bot...")
    print("=" * 50)
    
    # Run bot
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Bot stopped")
    except Exception as e:
        print(f"\n❌ Error: {e}")
