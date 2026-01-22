#!/usr/bin/env python3
import os
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4
from dotenv import load_dotenv

from telegram import (
    Update, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardRemove, BotCommand
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, ContextTypes,
    filters
)

from supabase import create_client, Client

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_IDS", "").split(",") if id.strip()]
BANK_INFO = os.getenv("BANK_INFO", "Bank: Opay\nAcc: 8067784193\nName: Ebube Daniel Iwuchukwu")
GROUP_LINK = os.getenv("GROUP_LINK", "https://chat.whatsapp.com/J9OxjN8ariJF1Vf3ypH3XU")
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "https://t.me/HITMAN_LIKES_BOT_GROUP")
WHATSAPP_LINK = os.getenv("WHATSAPP_LINK", "https://wa.me/2348067784193")
SUPPORT_BOT = os.getenv("SUPPORT_BOT", "@HITMAN_SUPPORT_bot")

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

(
    MAIN_MENU, BUYER_PRIME_LEVEL, BUYER_SELECT_ACCOUNT, BUYER_CONFIRM_PURCHASE,
    BUYER_PAYMENT, WAITING_RECEIPT, SELLER_PRIME_LEVEL, SELLER_ACCOUNT_SCREEN,
    SELLER_OTHER_IMAGES, SELLER_PLATFORM, SELLER_LOGIN, SELLER_PRICE,
    SELLER_BANK_NAME, SELLER_ACCOUNT_NAME, SELLER_ACCOUNT_NUMBER,
    SELLER_CONFIRM_DETAILS, ADMIN_EDIT_PRICE, ADMIN_PRICE_ACTION,
    WAITING_ADMIN_RECEIPT, ADMIN_SEARCH_CHOICE, ADMIN_SEARCH_ACCOUNT,
    ADMIN_SEARCH_TRANSACTION
) = range(22)

def get_welcome_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("📱 Join WhatsApp Group", url=WHATSAPP_LINK),
            InlineKeyboardButton("📢 Join Telegram Channel", url=CHANNEL_LINK)
        ],
        [InlineKeyboardButton("🆘 Contact Support", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")],
        [
            InlineKeyboardButton("🛒 BUY ACCOUNT", callback_data="buyer"),
            InlineKeyboardButton("💰 SELL ACCOUNT", callback_data="seller")
        ],
        [InlineKeyboardButton("ℹ️ HELP / MENU", callback_data="help")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("🛒 BUY ACCOUNT", callback_data="buyer")],
        [InlineKeyboardButton("💰 SELL ACCOUNT", callback_data="seller")],
        [InlineKeyboardButton("ℹ️ HELP / MENU", callback_data="help")],
        [InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_prime_level_keyboard():
    keyboard = []
    for i in range(0, 8, 4):
        row = []
        for j in range(1, 5):
            level = i + j
            if level <= 8:
                row.append(InlineKeyboardButton(f"PRIME {level} ⭐", callback_data=f"prime_{level}"))
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)

def get_accounts_keyboard(accounts: List[dict], offset: int, prime_level: int):
    keyboard = []
    for i, account in enumerate(accounts, 1):
        keyboard.append([
            InlineKeyboardButton(
                f"{i}️⃣ | ₦{account['selling_price']:,.0f} | ID: {account['id']}",
                callback_data=f"select_acc_{account['id']}"
            )
        ])
    nav_buttons = []
    if offset > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ PREV", callback_data=f"prev_{prime_level}_{offset}"))
    if len(accounts) == 5:
        nav_buttons.append(InlineKeyboardButton("NEXT ➡️", callback_data=f"next_{prime_level}_{offset}"))
    if nav_buttons:
        keyboard.append(nav_buttons)
    keyboard.append([InlineKeyboardButton("🔙 BACK TO PRIME LEVELS", callback_data="back_to_prime")])
    return InlineKeyboardMarkup(keyboard)

def get_buy_confirmation_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ YES, BUY NOW", callback_data="confirm_buy"),
            InlineKeyboardButton("❌ NO, CANCEL", callback_data="cancel_buy")
        ]
    ])

def get_payment_keyboard(transaction_id: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ I HAVE PAID", callback_data=f"paid_{transaction_id}")],
        [InlineKeyboardButton("❌ CANCEL TRANSACTION", callback_data=f"cancel_{transaction_id}")]
    ])

def get_admin_transaction_actions(transaction_id: str):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ CONFIRM PURCHASE", callback_data=f"admin_confirm_{transaction_id}"),
            InlineKeyboardButton("❌ REJECT PAYMENT", callback_data=f"admin_reject_pay_{transaction_id}")
        ]
    ])

def get_platform_keyboard():
    platforms = [
        ["Google", "Facebook"],
        ["VK", "Twitter"],
        ["Guest Account", "Other"]
    ]
    keyboard = []
    for row in platforms:
        keyboard_row = []
        for platform in row:
            keyboard_row.append(InlineKeyboardButton(platform, callback_data=f"platform_{platform}"))
        keyboard.append(keyboard_row)
    keyboard.append([InlineKeyboardButton("🔙 CANCEL", callback_data="cancel_sell")])
    return InlineKeyboardMarkup(keyboard)

def get_admin_account_actions(account_id: str):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ APPROVE", callback_data=f"admin_approve_{account_id}"),
            InlineKeyboardButton("✏️ EDIT PRICE", callback_data=f"admin_edit_{account_id}"),
            InlineKeyboardButton("❌ REJECT", callback_data=f"admin_reject_{account_id}")
        ]
    ])

def get_admin_price_actions(account_id: str):
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("❌ CANCEL", callback_data=f"price_cancel_{account_id}"),
            InlineKeyboardButton("✅ APPROVE & POST LIVE", callback_data=f"price_approve_{account_id}")
        ]
    ])

def get_admin_panel_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 PENDING ACCOUNTS", callback_data="admin_pending_accounts")],
        [InlineKeyboardButton("💰 PENDING TRANSACTIONS", callback_data="admin_pending_transactions")],
        [InlineKeyboardButton("💸 PENDING SELLER PAYMENTS", callback_data="admin_pending_payments")],
        [InlineKeyboardButton("🔍 SEARCH", callback_data="admin_search")],
        [InlineKeyboardButton("🔙 MAIN MENU", callback_data="back_to_main")]
    ])

def get_admin_search_choice_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 SEARCH ACCOUNTS", callback_data="admin_search_accounts")],
        [InlineKeyboardButton("💰 SEARCH TRANSACTIONS", callback_data="admin_search_transactions")],
        [InlineKeyboardButton("🔙 BACK", callback_data="admin_back")]
    ])

def get_admin_payment_action_keyboard(payment_id: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ I'VE TRANSFERRED - UPLOAD RECEIPT", callback_data=f"pay_done_{payment_id}")],
        [InlineKeyboardButton("⏳ REMIND ME LATER", callback_data=f"pay_later_{payment_id}")]
    ])

def get_seller_payment_confirm_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ YES, CORRECT", callback_data="confirm_payment_details"),
            InlineKeyboardButton("✏️ NO, EDIT", callback_data="edit_payment_details")
        ]
    ])

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Exception while handling an update:", exc_info=context.error)
    error_msg = f"⚠️ ERROR OCCURRED:\n\n{str(context.error)[:500]}"
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(chat_id=admin_id, text=error_msg)
        except Exception as e:
            logger.error(f"Error sending error message to admin: {e}")
    return ConversationHandler.END

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_message = f"""
🌟 *WELCOME TO HITMAN MARKETPLACE* 🌟

👋 Hello *{user.first_name}*!

🎮 *Your Trusted Free Fire Account Marketplace*
⚡ Fast Transactions | ✅ Verified Accounts | 🛡️ No Scam Zone

*Connect with us:* 👇
    """
    await update.message.reply_text(
        welcome_message,
        reply_markup=get_welcome_keyboard(),
        parse_mode='Markdown'
    )
    return MAIN_MENU

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_message = f"""
🆘 *HELP & COMMANDS* 🆘

*Available Commands:*
├ /start - Start the bot
├ /help - Show this help menu
├ /admin - Admin panel (Admins only)
└ /menu - Show main menu

*How to Buy:*
1️⃣ Select BUY ACCOUNT
2️⃣ Choose Prime Level (1-8)
3️⃣ Browse available accounts
4️⃣ Select account and confirm purchase
5️⃣ Make payment
6️⃣ Send payment receipt/screenshot
7️⃣ Wait for admin approval (15-30 mins)
8️⃣ Receive account details

*How to Sell:*
1️⃣ Select SELL ACCOUNT
2️⃣ Follow step-by-step instructions
3️⃣ Upload required images
4️⃣ Provide account details
5️⃣ Set your price
6️⃣ Provide bank account details
7️⃣ Wait for admin approval

*Safety Features:*
🔒 No Scam Zone - Sellers get paid before buyer gets account
✅ All accounts verified by admin
🛡️ Secure transaction system
📝 Transaction IDs for tracking

*Need Help?*
Contact support: {SUPPORT_BOT}
    """
    keyboard = [[InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]]
    if update.message:
        await update.message.reply_text(help_message, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    else:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(help_message, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    return MAIN_MENU

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ *Access Denied!* This command is for admins only.", parse_mode='Markdown')
        return

    pending_accounts = supabase.table("accounts").select("*").eq("status", "pending").execute()
    pending_transactions = supabase.table("transactions").select("*").in_("status", ["pending_receipt", "pending_approval"]).execute()
    pending_payments = supabase.table("seller_payments").select("*").eq("status", "pending").execute()

    message = f"""
👑 *ADMIN PANEL*

📊 *Dashboard:*
├ 📋 Pending Accounts: *{len(pending_accounts.data)}*
├ 💰 Pending Transactions: *{len(pending_transactions.data)}*
├ 💸 Pending Seller Payments: *{len(pending_payments.data)}*
└ ⚙️ Admin ID: *{user_id}*

*Select an option:* ⬇️
    """
    await update.message.reply_text(message, reply_markup=get_admin_panel_keyboard(), parse_mode='Markdown')
    return MAIN_MENU

async def buyer_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    message = """
�� *BUY ACCOUNT*

🎮 Choose your desired *PRIME LEVEL*:

*Prime Levels Explained:*
⭐ Prime 1-2: Basic accounts
⭐⭐ Prime 3-4: Mid-range accounts
⭐⭐⭐ Prime 5-6: High-level accounts
⭐⭐⭐⭐ Prime 7-8: Elite accounts

*Select Prime Level:* ⬇️
    """
    await query.edit_message_text(message, reply_markup=get_prime_level_keyboard(), parse_mode='Markdown')
    return BUYER_PRIME_LEVEL

async def select_prime_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    prime_level = int(query.data.split("_")[1])
    context.user_data['prime_level'] = prime_level
    context.user_data['offset'] = 0

    result = supabase.table("accounts").select("*").eq("prime_level", prime_level).eq("status", "approved").range(0, 4).execute()
    accounts = result.data

    if not accounts:
        message = f"""
❌ *NO ACCOUNTS AVAILABLE*

Sorry, there are no Prime {prime_level} accounts available at the moment.

*Please try:*
1. 🔄 Check back later
2. 📱 Contact support for special requests
3. ⭐ Try a different Prime level
        """
        keyboard = [
            [InlineKeyboardButton("🔙 TRY ANOTHER LEVEL", callback_data="back_to_prime")],
            [InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]
        ]
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        return BUYER_PRIME_LEVEL

    message = f"""
⭐ *PRIME {prime_level} ACCOUNTS* ⭐

📋 *Available Accounts (Page 1):*

*Select an account by clicking the button below it:* ⬇️

🔢 Each number represents an account with its price
🔄 Use NEXT button to see more accounts
    """
    await query.edit_message_text(message, reply_markup=get_accounts_keyboard(accounts, 0, prime_level), parse_mode='Markdown')
    return BUYER_SELECT_ACCOUNT

async def select_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    account_id = query.data.split("_")[2]

    result = supabase.table("accounts").select("*").eq("id", account_id).maybeSingle().execute()
    account = result.data

    if not account or account['status'] != 'approved':
        await query.answer("❌ This account is no longer available!", show_alert=True)
        return BUYER_SELECT_ACCOUNT

    context.user_data['selected_account'] = account

    try:
        if account['account_screen_image']:
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=account['account_screen_image'],
                caption="📱 *Account Screen*",
                parse_mode='Markdown'
            )
        images = [
            ("⭐ *Prime Level*", account['prime_image']),
            ("💰 *Vault*", account['vault_image']),
            ("🎮 *Lobby*", account['lobby_image'])
        ]
        for caption, image_id in images:
            if image_id:
                await context.bot.send_photo(
                    chat_id=update.effective_chat.id,
                    photo=image_id,
                    caption=caption,
                    parse_mode='Markdown'
                )
    except Exception as e:
        logger.error(f"Error sending images: {e}")

    message = f"""
🛒 *ACCOUNT DETAILS*

📝 *Account ID:* `{account['id']}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Price:* ₦{account['selling_price']:,.0f}
🔗 *Platform:* {account['platform']}

⚠️ *Please confirm you want to buy this account:*
    """
    await query.message.reply_text(message, reply_markup=get_buy_confirmation_keyboard(), parse_mode='Markdown')
    return BUYER_CONFIRM_PURCHASE

async def confirm_purchase(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    account = context.user_data['selected_account']
    user = update.effective_user

    transaction_id = str(uuid4())[:8]
    transaction_data = {
        "id": transaction_id,
        "account_id": account['id'],
        "account_prime_level": account['prime_level'],
        "account_platform": account['platform'],
        "buyer_id": user.id,
        "buyer_name": user.first_name,
        "amount": account['selling_price'],
        "status": "pending_receipt"
    }
    supabase.table("transactions").insert(transaction_data).execute()
    context.user_data['transaction_id'] = transaction_id

    payment_message = f"""
💳 *PAYMENT DETAILS*

📝 *Transaction ID:* `{transaction_id}`
🛒 *Account ID:* `{account['id']}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Amount:* ₦{account['selling_price']:,.0f}
👤 *Buyer:* {user.first_name}

{BANK_INFO}

📋 *Payment Instructions:*
1️⃣ Send *EXACTLY* ₦{account['selling_price']:,.0f} to the account above
2️⃣ Use Transaction ID as reference: `{transaction_id}`
3️⃣ Click ✅ *I HAVE PAID* button below
4️⃣ You'll be asked to send payment receipt/screenshot
5️⃣ Wait for admin approval (15-30 minutes)

⚠️ *Important:*
• Payment must be exact amount
• Keep transaction proof/screenshot
• Don't share payment details with anyone
• Admin will verify your payment
    """
    await query.edit_message_text(payment_message, reply_markup=get_payment_keyboard(transaction_id), parse_mode='Markdown')
    return BUYER_PAYMENT

async def handle_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data.split("_")
    action = data[0]
    transaction_id = data[1]

    if action == "paid":
        context.user_data['waiting_receipt_for'] = transaction_id
        message = """
📸 *PAYMENT RECEIPT REQUIRED*

✅ Payment marked as sent!

*Now please send me:*
📱 A clear screenshot of your payment receipt

*Requirements:*
• Show transaction details clearly
• Show amount and reference number
• Must be full screen capture
• No edits or filters
• Good quality image

*Send the receipt screenshot now:* ⬇️
        """
        await query.edit_message_text(message, parse_mode='Markdown')
        return WAITING_RECEIPT
    else:
        supabase.table("transactions").update({"status": "cancelled"}).eq("id", transaction_id).execute()
        await query.edit_message_text("❌ *TRANSACTION CANCELLED*\n\nReturning to main menu...", reply_markup=get_main_menu_keyboard(), parse_mode='Markdown')
        return MAIN_MENU

async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image! Send a clear screenshot of your payment receipt.")
        return WAITING_RECEIPT

    transaction_id = context.user_data.get('waiting_receipt_for')
    if not transaction_id:
        await update.message.reply_text("❌ Error: No transaction found. Please start over.")
        return MAIN_MENU

    photo = update.message.photo[-1]
    file_id = photo.file_id

    supabase.table("transactions").update({
        "receipt_image": file_id,
        "status": "pending_approval"
    }).eq("id", transaction_id).execute()

    result = supabase.table("transactions").select("*").eq("id", transaction_id).maybeSingle().execute()
    transaction = result.data

    message = f"""
✅ *RECEIPT RECEIVED!*

📝 *Transaction ID:* `{transaction_id}`
⏰ *Status:* Awaiting Admin Approval
🕒 *Estimated Time:* 15-30 minutes

👨‍💼 *What happens next:*
1. Admin will verify your payment
2. You'll receive account details via DM
3. Confirm receipt of account

📞 *If you need urgent assistance:*
Contact support below.

Thank you for shopping with us! 🎮✨
    """
    await update.message.reply_text(message, reply_markup=get_main_menu_keyboard(), parse_mode='Markdown')

    await notify_admin_with_receipt(context, transaction_id, transaction, file_id)
    context.user_data.pop('waiting_receipt_for', None)
    return MAIN_MENU

async def notify_admin_with_receipt(context: ContextTypes.DEFAULT_TYPE, transaction_id: str, transaction: dict, receipt_file_id: str):
    result = supabase.table("accounts").select("*").eq("id", transaction['account_id']).maybeSingle().execute()
    account = result.data

    admin_message = f"""
💰 *PAYMENT RECEIPT RECEIVED - NEED APPROVAL*

📝 *Transaction ID:* `{transaction_id}`
👤 *Buyer:* {transaction['buyer_name']} (ID: {transaction['buyer_id']})
📦 *Account ID:* `{transaction['account_id']}`
⭐ *Prime Level:* {transaction.get('account_prime_level', 'N/A')}
💵 *Amount:* ₦{transaction['amount']:,.0f}
👤 *Seller ID:* {account['seller_id'] if account else 'N/A'}

*Review the receipt and confirm or reject the payment:* ⬇️
    """
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=receipt_file_id,
                caption="📱 *Payment Receipt*",
                parse_mode='Markdown'
            )
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_message,
                reply_markup=get_admin_transaction_actions(transaction_id),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error notifying admin {admin_id}: {e}")

async def seller_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.pop('seller_data', None)
    context.user_data['seller_data'] = {}

    message = """
💰 *SELL ACCOUNT*

🎮 Let's list your Free Fire account for sale!

📋 *You'll need to provide:*
1️⃣ Account screen image
2️⃣ Prime level proof image
3️⃣ Vault contents image
4️⃣ Lobby view image
5️⃣ Linked platform
6️⃣ Login details
7️⃣ Your asking price
8️⃣ Bank account details (for payment)

🛡️ *No Scam Zone:*
We protect both buyers and sellers!
• Buyers pay first
• Sellers get paid before releasing account
• Admin mediates all transactions

*Ready to proceed?* Click PRIME LEVEL to begin! ⬇️
    """
    await query.edit_message_text(message, reply_markup=get_prime_level_keyboard(), parse_mode='Markdown')
    return SELLER_PRIME_LEVEL

async def seller_prime_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    prime_level = int(query.data.split("_")[1])
    context.user_data['seller_data']['prime_level'] = prime_level

    message = f"""
📸 *STEP 1: ACCOUNT SCREEN*

⭐ Prime Level Selected: *{prime_level}*

*Now please send me:*
📱 A clear screenshot of your account screen

*Requirements:*
• Show account name/ID clearly
• Must be full screen capture
• No edits or filters
• Good quality image

*Send the image now:* ⬇️
    """
    await query.edit_message_text(message, parse_mode='Markdown')
    return SELLER_ACCOUNT_SCREEN

async def handle_account_screen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image! Send a clear screenshot of your account screen.")
        return SELLER_ACCOUNT_SCREEN

    photo = update.message.photo[-1]
    file_id = photo.file_id
    context.user_data['seller_data']['account_screen'] = file_id

    message = """
📸 *STEP 2: ADDITIONAL IMAGES*

Great! Now please send *3 more images* in this order:

1️⃣ *Prime Level Proof*
   - Show prime level clearly

2️⃣ *Vault Contents*
   - Show all items in vault

3️⃣ *Lobby View*
   - Show current lobby/character

*Please send the first image (Prime Level Proof):* ⬇️
    """
    await update.message.reply_text(message, parse_mode='Markdown')
    return SELLER_OTHER_IMAGES

async def handle_other_images(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image!")
        return SELLER_OTHER_IMAGES

    seller_data = context.user_data['seller_data']
    photo = update.message.photo[-1]
    file_id = photo.file_id

    if 'prime_image' not in seller_data:
        seller_data['prime_image'] = file_id
        await update.message.reply_text("✅ Prime Level Proof received!\n\n*Now send Vault Contents image:* ⬇️", parse_mode='Markdown')
        return SELLER_OTHER_IMAGES
    elif 'vault_image' not in seller_data:
        seller_data['vault_image'] = file_id
        await update.message.reply_text("✅ Vault Contents received!\n\n*Now send Lobby View image:* ⬇️", parse_mode='Markdown')
        return SELLER_OTHER_IMAGES
    elif 'lobby_image' not in seller_data:
        seller_data['lobby_image'] = file_id
        message = """
✅ *ALL IMAGES RECEIVED!*

📸 *STEP 3: LINKED PLATFORM*

🔗 *Select how the account is linked:*

*Choose the platform:* ⬇️
        """
        await update.message.reply_text(message, reply_markup=get_platform_keyboard(), parse_mode='Markdown')
        return SELLER_PLATFORM

async def handle_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    platform = query.data.split("_")[1]
    context.user_data['seller_data']['platform'] = platform

    message = f"""
🔗 *Platform Selected:* {platform}

📝 *STEP 4: LOGIN DETAILS*

Please send the login details for this account.

*Format:*
```
Email/Username: your_email@example.com
Password: your_password
Recovery Info: recovery_email@example.com
```

🛡️ *SECURITY NOTICE:*
We operate a **NO SCAM ZONE**!
• Login details are ONLY used to verify account authenticity
• When a buyer pays, YOU get your money FIRST
• Only AFTER you confirm payment, buyer gets login details
• Admin mediates the entire process

*This protects both buyers and sellers!*

*Send login details now:* ⬇️
    """
    await query.edit_message_text(message, parse_mode='Markdown')
    return SELLER_LOGIN

async def handle_login_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    login_details = update.message.text
    context.user_data['seller_data']['login'] = login_details

    message = """
💰 *STEP 5: SET YOUR PRICE*

💵 *Enter your asking price in Naira:*

*Examples:*
• 5000
• 10000
• 15000
• 20000

*Note:* Admin may adjust price for market competitiveness.
You'll receive notification if price is changed.

*Enter your price now:* ⬇️
    """
    await update.message.reply_text(message, parse_mode='Markdown')
    return SELLER_PRICE

async def handle_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text)
        if price < 1000:
            await update.message.reply_text("❌ Price must be at least ₦1000. Please enter a valid price:")
            return SELLER_PRICE
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid number for the price:")
        return SELLER_PRICE

    context.user_data['seller_data']['original_price'] = price

    message = """
🏦 *STEP 6: BANK DETAILS*

Now please provide your bank account details where you want to receive payment when your account sells.

*Send your BANK NAME:*
(Example: Opay, GTBank, Access Bank, etc.)

*Send the bank name now:* ⬇️
    """
    await update.message.reply_text(message, parse_mode='Markdown')
    return SELLER_BANK_NAME

async def handle_bank_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    bank_name = update.message.text
    context.user_data['seller_data']['bank_name'] = bank_name

    message = """
👤 *ACCOUNT NAME*

*Send your ACCOUNT NAME:*
(The name on your bank account)

*Send the account name now:* ⬇️
    """
    await update.message.reply_text(message, parse_mode='Markdown')
    return SELLER_ACCOUNT_NAME

async def handle_account_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    account_name = update.message.text
    context.user_data['seller_data']['account_name'] = account_name

    message = """
🔢 *ACCOUNT NUMBER*

*Send your ACCOUNT NUMBER:*
(Your bank account number)

*Send the account number now:* ⬇️
    """
    await update.message.reply_text(message, parse_mode='Markdown')
    return SELLER_ACCOUNT_NUMBER

async def handle_account_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    account_number = update.message.text
    seller_data = context.user_data['seller_data']
    seller_data['account_number'] = account_number

    message = f"""
✅ *CONFIRM YOUR PAYMENT DETAILS*

Please verify the bank account details below are correct.
Your payment will be sent to this account when your account sells.

🏦 *Bank Name:* {seller_data['bank_name']}
👤 *Account Name:* {seller_data['account_name']}
🔢 *Account Number:* {seller_data['account_number']}

⚠️ *Important:* Make sure these details are 100% correct!
Once submitted, you cannot change them.

*Are these details correct?*
    """
    await update.message.reply_text(message, reply_markup=get_seller_payment_confirm_keyboard(), parse_mode='Markdown')
    return SELLER_CONFIRM_DETAILS

async def handle_confirm_payment_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "edit_payment_details":
        await query.edit_message_text("""
✏️ *EDIT BANK DETAILS*

Let's start over with your bank details.

*Send your BANK NAME:*
(Example: Opay, GTBank, Access Bank, etc.)

*Send the bank name now:* ⬇️
        """, parse_mode='Markdown')
        return SELLER_BANK_NAME

    seller_data = context.user_data['seller_data']
    seller_data['seller_id'] = update.effective_user.id
    seller_data['seller_name'] = update.effective_user.first_name

    account_id = str(uuid4())[:8]
    account_data = {
        "id": account_id,
        "prime_level": seller_data['prime_level'],
        "account_screen_image": seller_data['account_screen'],
        "prime_image": seller_data['prime_image'],
        "vault_image": seller_data['vault_image'],
        "lobby_image": seller_data['lobby_image'],
        "platform": seller_data['platform'],
        "login_details": seller_data['login'],
        "original_price": seller_data['original_price'],
        "selling_price": seller_data['original_price'],
        "seller_id": seller_data['seller_id'],
        "seller_name": seller_data['seller_name'],
        "seller_bank_name": seller_data['bank_name'],
        "seller_account_name": seller_data['account_name'],
        "seller_account_number": seller_data['account_number'],
        "status": "pending"
    }
    supabase.table("accounts").insert(account_data).execute()

    message = f"""
✅ *ACCOUNT SUBMITTED FOR APPROVAL!*

🎉 Your account has been submitted successfully!

📝 *Submission Details:*
├ 📦 Account ID: `{account_id}`
├ ⭐ Prime Level: {seller_data['prime_level']}
├ 🔗 Platform: {seller_data['platform']}
├ 💰 Your Price: ₦{seller_data['original_price']:,.0f}
├ 🏦 Bank: {seller_data['bank_name']}
├ 👤 Account Name: {seller_data['account_name']}
├ 🔢 Account Number: {seller_data['account_number']}
└ ⏳ Status: *Pending Admin Approval*

👨‍💼 *What happens next:*
1. Admin will review your submission (usually within 24 hours)
2. You'll be notified when account is approved
3. When someone buys your account, you'll get payment to your bank account
4. You get paid BEFORE buyer receives account

📞 *Need to make changes?* Contact support.

Thank you for choosing our marketplace! 🎮✨
    """
    await query.edit_message_text(message, reply_markup=get_main_menu_keyboard(), parse_mode='Markdown')

    await notify_admin_new_account(context, account_id, seller_data)
    context.user_data.pop('seller_data', None)
    return MAIN_MENU

async def notify_admin_new_account(context: ContextTypes.DEFAULT_TYPE, account_id: str, seller_data: dict):
    result = supabase.table("accounts").select("*").eq("id", account_id).maybeSingle().execute()
    account = result.data

    if not account:
        return

    admin_message = f"""
🆕 *NEW ACCOUNT SUBMISSION*

📦 *Account ID:* `{account_id}`
👤 *Seller:* {seller_data['seller_name']} (ID: {seller_data['seller_id']})
⭐ *Prime Level:* {seller_data['prime_level']}
💰 *Asking Price:* ₦{seller_data['original_price']:,.0f}
🔗 *Platform:* {seller_data['platform']}

💳 *SELLER PAYMENT DETAILS:*
🏦 Bank: {seller_data['bank_name']}
👤 Account Name: {seller_data['account_name']}
🔢 Account Number: {seller_data['account_number']}

📝 *Login Details:*
```
{seller_data['login']}
```

*Select an action:* ⬇️
    """

    for admin_id in ADMIN_IDS:
        try:
            if account['account_screen_image']:
                await context.bot.send_photo(
                    chat_id=admin_id,
                    photo=account['account_screen_image'],
                    caption="📱 *Account Screen*",
                    parse_mode='Markdown'
                )
            images = [
                ("⭐ *Prime Level*", account['prime_image']),
                ("💰 *Vault*", account['vault_image']),
                ("🎮 *Lobby*", account['lobby_image'])
            ]
            for caption, image_id in images:
                if image_id:
                    await context.bot.send_photo(
                        chat_id=admin_id,
                        photo=image_id,
                        caption=caption,
                        parse_mode='Markdown'
                    )
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_message,
                reply_markup=get_admin_account_actions(account_id),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error notifying admin {admin_id}: {e}")

async def handle_admin_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id

    if user_id not in ADMIN_IDS:
        await query.answer("⛔ Access denied!", show_alert=True)
        return MAIN_MENU

    data = query.data

    if data == "admin_pending_accounts":
        result = supabase.table("accounts").select("*").eq("status", "pending").execute()
        if not result.data:
            await query.edit_message_text("✅ *No pending accounts to review.*", parse_mode='Markdown')
            return MAIN_MENU
        for account in result.data:
            await show_account_to_admin(context, update.effective_chat.id, account)
        return MAIN_MENU

    elif data == "admin_pending_transactions":
        result = supabase.table("transactions").select("*").in_("status", ["pending_receipt", "pending_approval"]).execute()
        if not result.data:
            await query.edit_message_text("✅ *No pending transactions to review.*", parse_mode='Markdown')
            return MAIN_MENU
        for transaction in result.data:
            await show_transaction_to_admin(context, update.effective_chat.id, transaction)
        return MAIN_MENU

    elif data == "admin_pending_payments":
        result = supabase.table("seller_payments").select("*").eq("status", "pending").execute()
        if not result.data:
            await query.edit_message_text("✅ *No pending seller payments.*", parse_mode='Markdown')
            return MAIN_MENU
        for payment in result.data:
            await show_seller_payment_to_admin(context, update.effective_chat.id, payment)
        return MAIN_MENU

    elif data.startswith("admin_approve_"):
        account_id = data.split("_")[2]
        await approve_account(update, context, account_id)
        return MAIN_MENU

    elif data.startswith("admin_reject_"):
        if "pay" in data:
            transaction_id = data.split("_")[3]
            await reject_payment(update, context, transaction_id)
        else:
            account_id = data.split("_")[2]
            await reject_account(update, context, account_id)
        return MAIN_MENU

    elif data.startswith("admin_confirm_"):
        transaction_id = data.split("_")[2]
        await confirm_payment(update, context, transaction_id)
        return MAIN_MENU

    elif data.startswith("pay_done_"):
        payment_id = data.split("_")[2]
        context.user_data['payment_id_for_receipt'] = payment_id
        await query.edit_message_text("""
📸 *UPLOAD PAYMENT RECEIPT*

Please send a clear screenshot showing the transfer to the seller.

*Send the payment receipt now:* ⬇️
        """, parse_mode='Markdown')
        return WAITING_ADMIN_RECEIPT

    elif data.startswith("pay_later_"):
        await query.answer("⏳ You'll be reminded later.", show_alert=True)
        return MAIN_MENU

    return MAIN_MENU

async def show_account_to_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, account: dict):
    message = f"""
👨‍💼 *ACCOUNT DETAILS - ADMIN VIEW*

📝 *Account ID:* `{account['id']}`
👤 *Seller:* {account['seller_name']} (ID: {account['seller_id']})
⭐ *Prime Level:* {account['prime_level']}
💰 *Original Price:* ₦{account['original_price']:,.0f}
💰 *Selling Price:* ₦{account['selling_price']:,.0f}
🔗 *Platform:* {account['platform']}

💳 *SELLER PAYMENT DETAILS:*
🏦 Bank: {account.get('seller_bank_name', 'N/A')}
👤 Account Name: {account.get('seller_account_name', 'N/A')}
🔢 Account Number: {account.get('seller_account_number', 'N/A')}

📝 *Login Details:*
```
{account['login_details']}
```

*Select an action:* ⬇️
    """
    try:
        if account['account_screen_image']:
            await context.bot.send_photo(chat_id=chat_id, photo=account['account_screen_image'], caption="📱 *Account Screen*", parse_mode='Markdown')
        images = [
            ("⭐ *Prime Level*", account['prime_image']),
            ("💰 *Vault*", account['vault_image']),
            ("🎮 *Lobby*", account['lobby_image'])
        ]
        for caption, image_id in images:
            if image_id:
                await context.bot.send_photo(chat_id=chat_id, photo=image_id, caption=caption, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error sending images: {e}")

    await context.bot.send_message(chat_id=chat_id, text=message, reply_markup=get_admin_account_actions(account['id']), parse_mode='Markdown')

async def show_transaction_to_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, transaction: dict):
    result = supabase.table("accounts").select("*").eq("id", transaction['account_id']).maybeSingle().execute()
    account = result.data

    message = f"""
💰 *PENDING TRANSACTION - NEED APPROVAL*

📝 *Transaction ID:* `{transaction['id']}`
👤 *Buyer:* {transaction['buyer_name']} (ID: {transaction['buyer_id']})
📦 *Account ID:* `{transaction.get('account_id', 'N/A')}`
⭐ *Prime Level:* {transaction.get('account_prime_level', 'N/A')}
💵 *Amount:* ₦{transaction['amount']:,.0f}
👤 *Seller ID:* {account['seller_id'] if account else 'N/A'}

*Review the receipt and confirm or reject the payment:* ⬇️
    """
    try:
        if transaction.get('receipt_image'):
            await context.bot.send_photo(chat_id=chat_id, photo=transaction['receipt_image'], caption="📱 *Payment Receipt*", parse_mode='Markdown')
        await context.bot.send_message(chat_id=chat_id, text=message, reply_markup=get_admin_transaction_actions(transaction['id']), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error showing transaction to admin: {e}")

async def show_seller_payment_to_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, payment: dict):
    message = f"""
💸 *SELLER PAYMENT REMINDER*

📝 *Payment ID:* `{payment['id']}`
👤 *Seller ID:* {payment['seller_id']}
💵 *Amount:* ₦{payment['amount']:,.0f}

💳 *PAYMENT DETAILS:*
🏦 Bank: {payment.get('bank_name', 'N/A')}
👤 Account Name: {payment.get('account_name', 'N/A')}
🔢 Account Number: {payment.get('account_number', 'N/A')}

⚠️ *ACTION REQUIRED:*
Please transfer ₦{payment['amount']:,.0f} to the seller's account above.

*After transferring, click the button below to upload the receipt:*
    """
    try:
        await context.bot.send_message(chat_id=chat_id, text=message, reply_markup=get_admin_payment_action_keyboard(payment['id']), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error showing seller payment to admin: {e}")

async def handle_admin_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image!")
        return WAITING_ADMIN_RECEIPT

    payment_id = context.user_data.get('payment_id_for_receipt')
    if not payment_id:
        await update.message.reply_text("❌ Error: No payment found.")
        return MAIN_MENU

    photo = update.message.photo[-1]
    file_id = photo.file_id

    supabase.table("seller_payments").update({
        "admin_receipt_image": file_id,
        "status": "paid",
        "paid_at": datetime.now().isoformat()
    }).eq("id", payment_id).execute()

    result = supabase.table("seller_payments").select("*").eq("id", payment_id).maybeSingle().execute()
    payment = result.data

    if payment:
        try:
            await context.bot.send_photo(
                chat_id=payment['seller_id'],
                photo=file_id,
                caption=f"""
✅ *ACCOUNT SOLD - PAYMENT RECEIVED!*

🎉 Great news! Your account has been sold successfully!

📝 *Account ID:* `{payment['account_id']}`
💰 *Amount:* ₦{payment['amount']:,.0f}

💳 *Payment has been sent to:*
🏦 {payment.get('bank_name', 'Your bank')}
👤 {payment.get('account_name', 'Your account')}
🔢 {payment.get('account_number', 'Your number')}

Above is the payment receipt. Please check your account.

Thank you for using our marketplace! 🎮✨
                """,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error notifying seller: {e}")

    await update.message.reply_text(f"""
✅ *PAYMENT COMPLETED!*

Payment ID: `{payment_id}`

Seller has been notified and received the receipt.
    """, reply_markup=get_main_menu_keyboard(), parse_mode='Markdown')

    context.user_data.pop('payment_id_for_receipt', None)
    return MAIN_MENU

async def approve_account(update: Update, context: ContextTypes.DEFAULT_TYPE, account_id: str):
    query = update.callback_query
    result = supabase.table("accounts").select("*").eq("id", account_id).maybeSingle().execute()
    account = result.data

    if not account:
        await query.answer("Account not found!", show_alert=True)
        return

    supabase.table("accounts").update({"status": "approved"}).eq("id", account_id).execute()

    try:
        await context.bot.send_message(
            chat_id=account['seller_id'],
            text=f"""
✅ *ACCOUNT APPROVED!*

Great news! Your account has been approved and listed for sale.

📦 *Account ID:* `{account_id}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Listing Price:* ₦{account['selling_price']:,.0f}

🎯 Your account is now visible to buyers!
You'll be notified when someone purchases it.

Thank you for using our marketplace! 🎮
            """,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error notifying seller: {e}")

    await query.edit_message_text(f"✅ *Account* `{account_id}` *approved and listed!*\n\nSeller has been notified.", parse_mode='Markdown')

async def reject_account(update: Update, context: ContextTypes.DEFAULT_TYPE, account_id: str):
    query = update.callback_query
    result = supabase.table("accounts").select("*").eq("id", account_id).maybeSingle().execute()
    account = result.data

    if not account:
        await query.answer("Account not found!", show_alert=True)
        return

    supabase.table("accounts").update({"status": "rejected"}).eq("id", account_id).execute()

    try:
        await context.bot.send_message(
            chat_id=account['seller_id'],
            text=f"""
❌ *ACCOUNT REJECTED*

Your account submission was rejected by admin.

📦 *Account ID:* `{account_id}`

*Possible reasons:*
• Images unclear or missing
• Suspicious account details
• Price unreasonable
• Policy violation

📞 Contact support for more details or to resubmit.
            """,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error notifying seller: {e}")

    await query.edit_message_text(f"❌ *Account* `{account_id}` *rejected.*\n\nSeller has been notified.", parse_mode='Markdown')

async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, transaction_id: str):
    query = update.callback_query

    result = supabase.table("transactions").select("*").eq("id", transaction_id).maybeSingle().execute()
    transaction = result.data
    if not transaction:
        await query.answer("Transaction not found!", show_alert=True)
        return

    result = supabase.table("accounts").select("*").eq("id", transaction['account_id']).maybeSingle().execute()
    account = result.data
    if not account:
        await query.answer("Account not found!", show_alert=True)
        return

    supabase.table("transactions").update({
        "status": "completed",
        "admin_approved": True,
        "admin_approved_at": datetime.now().isoformat()
    }).eq("id", transaction_id).execute()

    archive_data = {
        "id": str(uuid4())[:8],
        "account_id": account['id'],
        "prime_level": account['prime_level'],
        "platform": account['platform'],
        "selling_price": account['selling_price'],
        "seller_id": account['seller_id'],
        "seller_name": account['seller_name'],
        "buyer_id": transaction['buyer_id'],
        "buyer_name": transaction['buyer_name']
    }
    supabase.table("sold_accounts_archive").insert(archive_data).execute()
    supabase.table("accounts").delete().eq("id", account['id']).execute()

    payment_id = str(uuid4())[:8]
    payment_data = {
        "id": payment_id,
        "transaction_id": transaction_id,
        "seller_id": account['seller_id'],
        "account_id": account['id'],
        "bank_name": account.get('seller_bank_name'),
        "account_name": account.get('seller_account_name'),
        "account_number": account.get('seller_account_number'),
        "amount": account['selling_price'],
        "status": "pending"
    }
    supabase.table("seller_payments").insert(payment_data).execute()

    try:
        await context.bot.send_message(
            chat_id=transaction['buyer_id'],
            text=f"""
✅ *PURCHASE CONFIRMED!*

🎉 Your purchase has been confirmed by admin!

📝 *Transaction ID:* `{transaction_id}`
📦 *Account ID:* `{account['id']}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Amount Paid:* ₦{transaction['amount']:,.0f}

🔐 *ACCOUNT DETAILS:*
```
{account['login_details']}
```

⚠️ *Important:*
• Change password immediately
• Enable 2FA if available
• Contact support if you have issues

Thank you for shopping with us! 🎮✨
            """,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error notifying buyer: {e}")

    await show_seller_payment_to_admin(context, query.message.chat_id, payment_data)

    await query.edit_message_text(f"""
✅ *Transaction* `{transaction_id}` *confirmed!*

📦 Account `{account['id']}` marked as sold and archived.
👤 Buyer notified with account details.
💰 Seller payment pending - reminder sent.

*Transaction completed successfully!* 🎉
        """, parse_mode='Markdown')

async def reject_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, transaction_id: str):
    query = update.callback_query
    result = supabase.table("transactions").select("*").eq("id", transaction_id).maybeSingle().execute()
    transaction = result.data

    if not transaction:
        await query.answer("Transaction not found!", show_alert=True)
        return

    supabase.table("transactions").update({"status": "rejected"}).eq("id", transaction_id).execute()

    result = supabase.table("accounts").select("*").eq("id", transaction['account_id']).maybeSingle().execute()
    if result.data:
        supabase.table("accounts").update({"status": "approved"}).eq("id", transaction['account_id']).execute()

    try:
        await context.bot.send_message(
            chat_id=transaction['buyer_id'],
            text=f"""
❌ *PAYMENT REJECTED*

Your payment has been rejected by admin.

📝 *Transaction ID:* `{transaction_id}`

*Possible reasons:*
• Payment receipt unclear
• Amount mismatch
• Suspicious transaction
• Payment not received

📞 Contact support for more details.

Your funds will be refunded according to our refund policy.
            """,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error notifying buyer: {e}")

    await query.edit_message_text(f"❌ *Transaction* `{transaction_id}` *rejected.*\n\nBuyer has been notified.", parse_mode='Markdown')

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Operation cancelled. Returning to main menu.", reply_markup=get_main_menu_keyboard())
    return ConversationHandler.END

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "help":
        return await help_command(update, context)
    elif data in ["back_to_main", "cancel_buy", "cancel_sell"]:
        await query.edit_message_text("Returning to main menu...", reply_markup=get_main_menu_keyboard())
        return MAIN_MENU
    elif data == "back_to_prime":
        return await buyer_start(update, context)
    return MAIN_MENU

def main():
    application = Application.builder().token(BOT_TOKEN).build()

    buyer_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(buyer_start, pattern="^buyer$")],
        states={
            BUYER_PRIME_LEVEL: [CallbackQueryHandler(select_prime_level, pattern="^prime_[1-8]$")],
            BUYER_SELECT_ACCOUNT: [CallbackQueryHandler(select_account, pattern="^select_acc_")],
            BUYER_CONFIRM_PURCHASE: [CallbackQueryHandler(confirm_purchase, pattern="^confirm_buy$"), CallbackQueryHandler(handle_callback, pattern="^cancel_buy$")],
            BUYER_PAYMENT: [CallbackQueryHandler(handle_payment, pattern="^(paid|cancel)_")],
            WAITING_RECEIPT: [MessageHandler(filters.PHOTO, handle_receipt)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        map_to_parent={MAIN_MENU: MAIN_MENU}
    )

    seller_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(seller_start, pattern="^seller$")],
        states={
            SELLER_PRIME_LEVEL: [CallbackQueryHandler(seller_prime_level, pattern="^prime_[1-8]$")],
            SELLER_ACCOUNT_SCREEN: [MessageHandler(filters.PHOTO, handle_account_screen)],
            SELLER_OTHER_IMAGES: [MessageHandler(filters.PHOTO, handle_other_images)],
            SELLER_PLATFORM: [CallbackQueryHandler(handle_platform, pattern="^platform_"), CallbackQueryHandler(handle_callback, pattern="^cancel_sell$")],
            SELLER_LOGIN: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_login_details)],
            SELLER_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_price)],
            SELLER_BANK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_bank_name)],
            SELLER_ACCOUNT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_account_name)],
            SELLER_ACCOUNT_NUMBER: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_account_number)],
            SELLER_CONFIRM_DETAILS: [CallbackQueryHandler(handle_confirm_payment_details, pattern="^(confirm|edit)_payment_details$")],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        map_to_parent={MAIN_MENU: MAIN_MENU}
    )

    admin_conv = ConversationHandler(
        entry_points=[
            CommandHandler("admin", admin_command),
            CallbackQueryHandler(handle_admin_actions, pattern="^admin_"),
            CallbackQueryHandler(handle_admin_actions, pattern="^(pay_done|pay_later)_")
        ],
        states={
            MAIN_MENU: [CallbackQueryHandler(handle_admin_actions, pattern="^admin_")],
            WAITING_ADMIN_RECEIPT: [MessageHandler(filters.PHOTO, handle_admin_receipt)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        map_to_parent={MAIN_MENU: MAIN_MENU}
    )

    main_conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU: [
                buyer_conv,
                seller_conv,
                admin_conv,
                CallbackQueryHandler(handle_callback, pattern="^(help|back_to_main)$"),
            ],
        },
        fallbacks=[CommandHandler("start", start), CommandHandler("help", help_command), CommandHandler("cancel", cancel)],
    )

    application.add_handler(main_conv)
    application.add_handler(CommandHandler("help", help_command))
    application.add_error_handler(error_handler)

    print("=" * 50)
    print("🤖 HITMAN MARKETPLACE BOT")
    print("=" * 50)
    print(f"✅ Bot Token: {BOT_TOKEN[:10]}...")
    print(f"👑 Admin IDs: {ADMIN_IDS}")
    print(f"💾 Database: Supabase")
    print(f"📞 Support: {SUPPORT_BOT}")
    print("=" * 50)
    print("🚀 Bot is running... Press Ctrl+C to stop.")
    print("=" * 50)

    application.run_polling()

if __name__ == '__main__':
    main()
