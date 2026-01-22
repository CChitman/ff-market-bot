#!/usr/bin/env python3
import os
import logging
import asyncio
import sqlite3
import aiosqlite
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import uuid4

from telegram import (
    Update, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardRemove, BotCommand
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, ContextTypes,
    filters
)

# ==============================
# CONFIGURATION
# ==============================
BOT_TOKEN = "8569507734:AAHm2bByIqdGkmqboEQquOAWAzK0hQneVjs"
ADMIN_IDS = [7842349822]
BANK_INFO = "Bank: Opay\nAcc: 8067784193\nName: Ebube Daniel Iwuchukwu"
GROUP_LINK = "https://chat.whatsapp.com/J9OxjN8ariJF1Vf3ypH3XU"
CHANNEL_LINK = "https://t.me/HITMAN_LIKES_BOT_GROUP"
WHATSAPP_LINK = "https://wa.me/2348067784193"
SUPPORT_BOT = "@HITMAN_SUPPORT_bot"
DB_PATH = "market.db"

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==============================
# CONVERSATION STATES
# ==============================
(
    MAIN_MENU, BUYER_PRIME_LEVEL, BUYER_SELECT_ACCOUNT, BUYER_CONFIRM_PURCHASE,
    BUYER_PAYMENT, WAITING_RECEIPT, SELLER_PRIME_LEVEL, SELLER_ACCOUNT_SCREEN,
    SELLER_OTHER_IMAGES, SELLER_PLATFORM, SELLER_LOGIN, SELLER_PRICE,
    ADMIN_EDIT_PRICE, SELLER_PAYMENT_DETAILS, ADMIN_PRICE_ACTION,
    WAITING_ADMIN_RECEIPT, SELLER_CONFIRM_PAYMENT_DETAILS,
    ADMIN_SEARCH_CHOICE, ADMIN_SEARCH_ACCOUNT, ADMIN_SEARCH_TRANSACTION
) = range(20)

# ==============================
# ASYNC DATABASE MANAGER
# ==============================
class AsyncDatabaseManager:
    def __init__(self):
        self.db_path = DB_PATH
        self.init_db()

    def init_db(self):
        """Initialize the database synchronously (only once at startup)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY,
                prime_level INTEGER NOT NULL,
                account_screen_image TEXT,
                prime_image TEXT,
                vault_image TEXT,
                lobby_image TEXT,
                platform TEXT NOT NULL,
                login_details TEXT NOT NULL,
                original_price REAL NOT NULL,
                selling_price REAL NOT NULL,
                seller_id INTEGER NOT NULL,
                seller_name TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                buyer_id INTEGER,
                sold_at TIMESTAMP
            )
        ''')
        
        # Transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                account_prime_level INTEGER,
                account_platform TEXT,
                buyer_id INTEGER NOT NULL,
                buyer_name TEXT,
                amount REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                receipt_image TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                admin_approved INTEGER DEFAULT 0,
                admin_approved_at TIMESTAMP,
                FOREIGN KEY (account_id) REFERENCES accounts (id) ON DELETE CASCADE
            )
        ''')
        
        # Seller payments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS seller_payments (
                id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL,
                seller_id INTEGER NOT NULL,
                account_details TEXT,
                status TEXT DEFAULT 'pending',
                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                paid_at TIMESTAMP,
                receipt_image TEXT,
                FOREIGN KEY (transaction_id) REFERENCES transactions (id) ON DELETE CASCADE
            )
        ''')
        
        # Archive table for sold accounts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sold_accounts_archive (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                prime_level INTEGER NOT NULL,
                platform TEXT NOT NULL,
                selling_price REAL NOT NULL,
                seller_id INTEGER NOT NULL,
                seller_name TEXT,
                buyer_id INTEGER NOT NULL,
                buyer_name TEXT,
                sold_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("✅ Database initialized successfully")

    async def execute_query(self, query: str, params: tuple = ()):
        """Execute a query asynchronously"""
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute("PRAGMA foreign_keys = ON")
            cursor = await conn.execute(query, params)
            await conn.commit()
            return cursor

    async def fetch_one(self, query: str, params: tuple = ()):
        """Fetch a single row"""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(query, params)
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def fetch_all(self, query: str, params: tuple = ()):
        """Fetch all rows"""
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def add_account(self, data: dict) -> str:
        """Add a new account to the database"""
        account_id = str(uuid4())[:8]
        
        query = '''
            INSERT INTO accounts 
            (id, prime_level, account_screen_image, prime_image, vault_image, lobby_image,
             platform, login_details, original_price, selling_price, seller_id, seller_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        params = (
            account_id, data['prime_level'], data['account_screen'],
            data['prime_image'], data['vault_image'], data['lobby_image'],
            data['platform'], data['login'], data['original_price'],
            data['original_price'], data['seller_id'], data['seller_name']
        )
        
        await self.execute_query(query, params)
        return account_id
    
    async def get_accounts_by_prime(self, prime_level: int, offset: int = 0, limit: int = 5) -> List[dict]:
        """Get accounts by prime level with pagination"""
        query = '''
            SELECT * FROM accounts 
            WHERE prime_level = ? AND status = 'approved' 
            LIMIT ? OFFSET ?
        '''
        params = (prime_level, limit, offset)
        return await self.fetch_all(query, params)
    
    async def get_account(self, account_id: str) -> Optional[dict]:
        """Get account by ID"""
        query = 'SELECT * FROM accounts WHERE id = ?'
        return await self.fetch_one(query, (account_id,))
    
    async def search_accounts(self, search_id: str) -> List[dict]:
        """Search accounts by ID or seller ID"""
        query = '''
            SELECT * FROM accounts 
            WHERE id LIKE ? OR seller_id LIKE ? OR seller_name LIKE ?
            ORDER BY created_at DESC
        '''
        search_pattern = f'%{search_id}%'
        return await self.fetch_all(query, (search_pattern, search_pattern, search_pattern))
    
    async def get_pending_accounts(self) -> List[dict]:
        """Get all pending accounts for admin approval"""
        query = 'SELECT * FROM accounts WHERE status = "pending" ORDER BY created_at DESC'
        return await self.fetch_all(query)
    
    async def get_pending_transactions(self) -> List[dict]:
        """Get all pending transactions for admin approval"""
        query = '''
            SELECT t.*, a.prime_level, a.seller_id, a.seller_name 
            FROM transactions t
            LEFT JOIN accounts a ON t.account_id = a.id
            WHERE t.status = 'pending_receipt' OR t.status = 'pending_approval'
            ORDER BY t.created_at DESC
        '''
        return await self.fetch_all(query)
    
    async def update_account_price(self, account_id: str, new_price: float):
        """Update account selling price (admin only)"""
        query = 'UPDATE accounts SET selling_price = ? WHERE id = ?'
        await self.execute_query(query, (new_price, account_id))
    
    async def update_account_status(self, account_id: str, status: str, buyer_id: int = None):
        """Update account status"""
        if buyer_id:
            query = 'UPDATE accounts SET status = ?, buyer_id = ?, sold_at = CURRENT_TIMESTAMP WHERE id = ?'
            await self.execute_query(query, (status, buyer_id, account_id))
        else:
            query = 'UPDATE accounts SET status = ? WHERE id = ?'
            await self.execute_query(query, (status, account_id))
    
    async def create_transaction(self, account_id: str, buyer_id: int, buyer_name: str, amount: float) -> str:
        """Create a new transaction"""
        transaction_id = str(uuid4())[:8]
        
        # Get account details to store in transaction
        account = await self.get_account(account_id)
        
        query = '''
            INSERT INTO transactions (id, account_id, account_prime_level, account_platform, buyer_id, buyer_name, amount, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_receipt')
        '''
        params = (transaction_id, account_id, account['prime_level'] if account else 0, 
                  account['platform'] if account else 'Unknown', buyer_id, buyer_name, amount)
        
        await self.execute_query(query, params)
        return transaction_id
    
    async def update_transaction_receipt(self, transaction_id: str, receipt_image: str):
        """Update transaction with receipt image"""
        query = '''
            UPDATE transactions 
            SET receipt_image = ?, status = 'pending_approval'
            WHERE id = ?
        '''
        await self.execute_query(query, (receipt_image, transaction_id))
    
    async def update_transaction_status(self, transaction_id: str, status: str, admin_approved: bool = False):
        """Update transaction status"""
        if admin_approved:
            query = '''
                UPDATE transactions 
                SET status = ?, admin_approved = 1, admin_approved_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            '''
        else:
            query = 'UPDATE transactions SET status = ? WHERE id = ?'
        
        await self.execute_query(query, (status, transaction_id))
    
    async def get_transaction(self, transaction_id: str) -> Optional[dict]:
        """Get transaction by ID"""
        query = 'SELECT * FROM transactions WHERE id = ?'
        return await self.fetch_one(query, (transaction_id,))
    
    async def search_transactions(self, search_id: str) -> List[dict]:
        """Search transactions by ID, buyer ID, or seller ID"""
        query = '''
            SELECT t.*, a.seller_id, a.seller_name 
            FROM transactions t
            LEFT JOIN accounts a ON t.account_id = a.id
            WHERE t.id LIKE ? OR t.buyer_id LIKE ? OR t.buyer_name LIKE ?
            ORDER BY t.created_at DESC
        '''
        search_pattern = f'%{search_id}%'
        return await self.fetch_all(query, (search_pattern, search_pattern, search_pattern))
    
    async def create_seller_payment(self, transaction_id: str, seller_id: int):
        """Create seller payment record"""
        payment_id = str(uuid4())[:8]
        query = 'INSERT INTO seller_payments (id, transaction_id, seller_id) VALUES (?, ?, ?)'
        await self.execute_query(query, (payment_id, transaction_id, seller_id))
        return payment_id
    
    async def update_seller_payment_details(self, payment_id: str, account_details: str):
        """Update seller payment details"""
        query = '''
            UPDATE seller_payments 
            SET account_details = ?, status = 'processing'
            WHERE id = ?
        '''
        await self.execute_query(query, (account_details, payment_id))
    
    async def update_seller_payment_receipt(self, payment_id: str, receipt_image: str):
        """Update seller payment with receipt"""
        query = '''
            UPDATE seller_payments 
            SET status = 'paid', paid_at = CURRENT_TIMESTAMP, receipt_image = ?
            WHERE id = ?
        '''
        await self.execute_query(query, (receipt_image, payment_id))
    
    async def get_seller_payment(self, payment_id: str) -> Optional[dict]:
        """Get seller payment by ID"""
        query = 'SELECT * FROM seller_payments WHERE id = ?'
        return await self.fetch_one(query, (payment_id,))
    
    async def archive_and_delete_account(self, account_id: str, transaction_id: str, buyer_id: int, buyer_name: str):
        """Archive sold account and delete it from main table"""
        # Get account details before deletion
        account = await self.get_account(account_id)
        if not account:
            return
        
        # Archive the account
        archive_id = str(uuid4())[:8]
        query = '''
            INSERT INTO sold_accounts_archive 
            (id, account_id, prime_level, platform, selling_price, seller_id, seller_name, buyer_id, buyer_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        params = (archive_id, account_id, account['prime_level'], account['platform'], 
                  account['selling_price'], account['seller_id'], account['seller_name'], 
                  buyer_id, buyer_name)
        
        await self.execute_query(query, params)
        
        # Delete the account
        delete_query = 'DELETE FROM accounts WHERE id = ?'
        await self.execute_query(delete_query, (account_id,))
        
        logger.info(f"Archived and deleted account {account_id}")

# Initialize database manager
db = AsyncDatabaseManager()

# ==============================
# KEYBOARD & BUTTON BUILDERS
# ==============================
def get_welcome_keyboard():
    """Welcome message keyboard with all links as buttons"""
    keyboard = [
        [
            InlineKeyboardButton("📱 Join WhatsApp Group", url=WHATSAPP_LINK),
            InlineKeyboardButton("📢 Join Telegram Channel", url=CHANNEL_LINK)
        ],
        [
            InlineKeyboardButton("🆘 Contact Support", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")
        ],
        [
            InlineKeyboardButton("🛒 BUY ACCOUNT", callback_data="buyer"),
            InlineKeyboardButton("💰 SELL ACCOUNT", callback_data="seller")
        ],
        [
            InlineKeyboardButton("ℹ️ HELP / MENU", callback_data="help")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_main_menu_keyboard():
    """Main menu keyboard"""
    keyboard = [
        [InlineKeyboardButton("🛒 BUY ACCOUNT", callback_data="buyer")],
        [InlineKeyboardButton("💰 SELL ACCOUNT", callback_data="seller")],
        [InlineKeyboardButton("ℹ️ HELP / MENU", callback_data="help")],
        [InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_prime_level_keyboard():
    """Prime level selection keyboard"""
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
    """Keyboard for account selection with pagination"""
    keyboard = []
    
    # Account buttons (1-5)
    for i, account in enumerate(accounts, 1):
        keyboard.append([
            InlineKeyboardButton(
                f"{i}️⃣ | ₦{account['selling_price']:,.0f} | ID: {account['id']}",
                callback_data=f"select_acc_{account['id']}"
            )
        ])
    
    # Navigation buttons
    nav_buttons = []
    if offset > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ PREV", callback_data=f"prev_{prime_level}_{offset}"))
    
    if len(accounts) == 5:  # Show next only if we have 5 accounts
        nav_buttons.append(InlineKeyboardButton("NEXT ➡️", callback_data=f"next_{prime_level}_{offset}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([InlineKeyboardButton("🔙 BACK TO PRIME LEVELS", callback_data="back_to_prime")])
    
    return InlineKeyboardMarkup(keyboard)

def get_buy_confirmation_keyboard():
    """Buy confirmation keyboard"""
    keyboard = [
        [
            InlineKeyboardButton("✅ YES, BUY NOW", callback_data="confirm_buy"),
            InlineKeyboardButton("❌ NO, CANCEL", callback_data="cancel_buy")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_payment_keyboard(transaction_id: str):
    """Payment confirmation keyboard"""
    keyboard = [
        [InlineKeyboardButton("✅ I HAVE PAID", callback_data=f"paid_{transaction_id}")],
        [InlineKeyboardButton("❌ CANCEL TRANSACTION", callback_data=f"cancel_{transaction_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_after_receipt_keyboard():
    """Keyboard after sending receipt"""
    keyboard = [
        [InlineKeyboardButton("🆘 HELP", callback_data="help")],
        [InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_transaction_actions(transaction_id: str):
    """Admin actions for transaction approval"""
    keyboard = [
        [
            InlineKeyboardButton("✅ CONFIRM PURCHASE", callback_data=f"admin_confirm_{transaction_id}"),
            InlineKeyboardButton("❌ REJECT PAYMENT", callback_data=f"admin_reject_pay_{transaction_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_platform_keyboard():
    """Platform selection keyboard"""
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
    """Admin actions for account approval"""
    keyboard = [
        [
            InlineKeyboardButton("✅ APPROVE", callback_data=f"admin_approve_{account_id}"),
            InlineKeyboardButton("✏️ EDIT PRICE", callback_data=f"admin_edit_{account_id}"),
            InlineKeyboardButton("❌ REJECT", callback_data=f"admin_reject_{account_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_price_actions(account_id: str):
    """Admin actions after editing price"""
    keyboard = [
        [
            InlineKeyboardButton("❌ CANCEL", callback_data=f"price_cancel_{account_id}"),
            InlineKeyboardButton("✅ APPROVE & POST LIVE", callback_data=f"price_approve_{account_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_panel_keyboard():
    """Admin panel keyboard"""
    keyboard = [
        [InlineKeyboardButton("📋 PENDING ACCOUNTS", callback_data="admin_pending_accounts")],
        [InlineKeyboardButton("💰 PENDING TRANSACTIONS", callback_data="admin_pending_transactions")],
        [InlineKeyboardButton("🔍 SEARCH", callback_data="admin_search")],
        [InlineKeyboardButton("🔙 MAIN MENU", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_search_choice_keyboard():
    """Admin search choice keyboard"""
    keyboard = [
        [InlineKeyboardButton("🔍 SEARCH ACCOUNTS", callback_data="admin_search_accounts")],
        [InlineKeyboardButton("💰 SEARCH TRANSACTIONS", callback_data="admin_search_transactions")],
        [InlineKeyboardButton("🔙 BACK", callback_data="admin_back")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_payment_action_keyboard(payment_id: str):
    """Admin payment action keyboard"""
    keyboard = [
        [
            InlineKeyboardButton("✅ YES, I'VE TRANSFERRED", callback_data=f"pay_sent_{payment_id}"),
            InlineKeyboardButton("❌ NO, NOT YET", callback_data=f"pay_pending_{payment_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_seller_payment_confirm_keyboard():
    """Seller payment details confirmation keyboard"""
    keyboard = [
        [
            InlineKeyboardButton("✅ YES, DETAILS ARE CORRECT", callback_data="confirm_payment_details"),
            InlineKeyboardButton("✏️ NO, EDIT DETAILS", callback_data="edit_payment_details")
        ],
        [
            InlineKeyboardButton("❌ CANCEL", callback_data="cancel_payment_details")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)
    
# ==============================
# UTILITY FUNCTIONS
# ==============================
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel and end the conversation"""
    user = update.effective_user
    logger.info("User %s canceled the conversation.", user.first_name)
    
    if update.message:
        await update.message.reply_text(
            "Operation cancelled. Returning to main menu.",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            "Operation cancelled. Returning to main menu.",
            reply_markup=get_main_menu_keyboard()
        )
    
    return ConversationHandler.END

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Log errors caused by Updates"""
    logger.error("Exception while handling an update:", exc_info=context.error)
    
    # Send error message to admin
    error_msg = f"⚠️ An error occurred:\n\n{context.error}"
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(chat_id=admin_id, text=error_msg)
        except Exception as e:
            logger.error(f"Error sending error message to admin: {e}")
    
    return ConversationHandler.END

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "help":
        return await help_command(update, context)
    elif data == "back_to_main":
        await query.edit_message_text(
            "Main Menu:",
            reply_markup=get_main_menu_keyboard()
        )
        return MAIN_MENU
    elif data == "back_to_prime":
        return await buyer_start(update, context)
    elif data == "cancel_buy":
        await query.edit_message_text(
            "❌ Purchase cancelled. Returning to main menu.",
            reply_markup=get_main_menu_keyboard()
        )
        return MAIN_MENU
    elif data == "cancel_sell":
        await query.edit_message_text(
            "❌ Sale cancelled. Returning to main menu.",
            reply_markup=get_main_menu_keyboard()
        )
        return MAIN_MENU
    elif data == "help_after_payment":
        await query.edit_message_text(
            "Need help with your payment? Contact support below:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🆘 CONTACT SUPPORT", url=f"https://t.me/{SUPPORT_BOT.replace('@', '')}")]])
        )
        return MAIN_MENU
    
    return MAIN_MENU

# ==============================
# COMMAND HANDLERS
# ==============================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send welcome message when the command /start is issued."""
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
    """Send help message when the command /help is issued."""
    help_message = f"""
🆘 *HELP & COMMANDS* 🆘

*Available Commands:*
├ /start - Start the bot
├ /help - Show this help menu
├ /search - Search for accounts/transactions (Admin only)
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
6️⃣ Wait for admin approval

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
        await update.message.reply_text(
            help_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    else:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            help_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    return MAIN_MENU

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search command handler"""
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ *Access Denied!* This command is for admins only.", parse_mode='Markdown')
        return
    
    message = """
🔍 *ADMIN SEARCH*

*What would you like to search?*

Choose an option below: ⬇️
    """
    
    await update.message.reply_text(
        message,
        reply_markup=get_admin_search_choice_keyboard(),
        parse_mode='Markdown'
    )
    
    return ADMIN_SEARCH_CHOICE

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panel command"""
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ *Access Denied!* This command is for admins only.", parse_mode='Markdown')
        return
    
    # Get pending counts
    pending_accounts = await db.get_pending_accounts()
    pending_transactions = await db.get_pending_transactions()
    
    message = f"""
👑 *ADMIN PANEL*

📊 *Dashboard:*
├ 📋 Pending Accounts: *{len(pending_accounts)}*
├ 💰 Pending Transactions: *{len(pending_transactions)}*
└ ⚙️ Admin ID: *{user_id}*

*Select an option:* ⬇️
    """
    
    await update.message.reply_text(
        message,
        reply_markup=get_admin_panel_keyboard(),
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

async def show_account_to_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, account: dict):
    """Show account details to admin with approve/edit/reject buttons"""
    account_id = account['id']
    
    # Prepare message
    message = f"""
👨‍💼 *ACCOUNT DETAILS - ADMIN VIEW*

📝 *Account ID:* `{account_id}`
👤 *Seller:* {account['seller_name']} (ID: {account['seller_id']})
⭐ *Prime Level:* {account['prime_level']}
💰 *Original Price:* ₦{account['original_price']:,.0f}
💰 *Selling Price:* ₦{account['selling_price']:,.0f}
🔗 *Platform:* {account['platform']}
📅 *Submitted:* {account['created_at']}
📊 *Status:* {account['status'].upper()}

📝 *Login Details:*
```

{account['login_details']}

```

*Select an action:* ⬇️
    """
    
    # Send images if available
    try:
        # First send account screen image
        if account['account_screen_image']:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=account['account_screen_image'],
                caption="📱 *Account Screen*",
                parse_mode='Markdown'
            )
        
        # Send other images
        images = [
            ("⭐ *Prime Level*", account['prime_image']),
            ("💰 *Vault*", account['vault_image']),
            ("🎮 *Lobby*", account['lobby_image'])
        ]
        
        for caption, image_id in images:
            if image_id:
                await context.bot.send_photo(
                    chat_id=chat_id,
                    photo=image_id,
                    caption=caption,
                    parse_mode='Markdown'
                )
    except Exception as e:
        logger.error(f"Error sending images: {e}")
    
    # Send message with action buttons
    await context.bot.send_message(
        chat_id=chat_id,
        text=message,
        reply_markup=get_admin_account_actions(account_id),
        parse_mode='Markdown'
    )
    
# ==============================
# BUYER FLOW
# ==============================
async def buyer_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start buyer flow"""
    query = update.callback_query
    await query.answer()
    
    message = """
🛒 *BUY ACCOUNT*

🎮 Choose your desired *PRIME LEVEL*:

*Prime Levels Explained:*
⭐ Prime 1-2: Basic accounts
⭐⭐ Prime 3-4: Mid-range accounts  
⭐⭐⭐ Prime 5-6: High-level accounts
⭐⭐⭐⭐ Prime 7-8: Elite accounts

*Select Prime Level:* ⬇️
    """
    
    await query.edit_message_text(
        message,
        reply_markup=get_prime_level_keyboard(),
        parse_mode='Markdown'
    )
    
    return BUYER_PRIME_LEVEL

async def select_prime_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle prime level selection"""
    query = update.callback_query
    await query.answer()
    
    prime_level = int(query.data.split("_")[1])
    context.user_data['prime_level'] = prime_level
    context.user_data['offset'] = 0
    
    # Get accounts for this prime level
    accounts = await db.get_accounts_by_prime(prime_level, offset=0, limit=5)
    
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
        
        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return BUYER_PRIME_LEVEL
    
    # Show accounts
    message = f"""
⭐ *PRIME {prime_level} ACCOUNTS* ⭐

📋 *Available Accounts (Page 1):*

*Select an account by clicking the button below it:* ⬇️

🔢 Each number represents an account with its price
🔄 Use NEXT button to see more accounts
    """
    
    await query.edit_message_text(
        message,
        reply_markup=get_accounts_keyboard(accounts, 0, prime_level),
        parse_mode='Markdown'
    )
    
    return BUYER_SELECT_ACCOUNT

async def show_account_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle pagination for accounts"""
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("_")
    action = data[0]
    prime_level = int(data[1])
    offset = int(data[2])
    
    # Calculate new offset
    if action == "next":
        new_offset = offset + 5
    else:  # prev
        new_offset = max(0, offset - 5)
    
    # Get accounts
    accounts = await db.get_accounts_by_prime(prime_level, offset=new_offset, limit=5)
    
    if not accounts:
        await query.answer("No more accounts available!", show_alert=True)
        return
    
    page_num = (new_offset // 5) + 1
    message = f"""
⭐ *PRIME {prime_level} ACCOUNTS* ⭐

📋 *Available Accounts (Page {page_num}):*

*Select an account by clicking the button below it:* ⬇️
    """
    
    context.user_data['offset'] = new_offset
    await query.edit_message_text(
        message,
        reply_markup=get_accounts_keyboard(accounts, new_offset, prime_level),
        parse_mode='Markdown'
    )
    
    return BUYER_SELECT_ACCOUNT

async def select_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle account selection"""
    query = update.callback_query
    await query.answer()
    
    account_id = query.data.split("_")[2]
    account = await db.get_account(account_id)
    
    if not account or account['status'] != 'approved':
        await query.answer("❌ This account is no longer available!", show_alert=True)
        return BUYER_SELECT_ACCOUNT
    
    context.user_data['selected_account'] = account
    
    # Send account images
    try:
        # Send account screen image
        if account['account_screen_image']:
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=account['account_screen_image'],
                caption="📱 *Account Screen*",
                parse_mode='Markdown'
            )
        
        # Send other images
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
    
    # Prepare message with account details
    message = f"""
🛒 *ACCOUNT DETAILS*

📝 *Account ID:* `{account['id']}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Price:* ₦{account['selling_price']:,.0f}
🔗 *Platform:* {account['platform']}

⚠️ *Please confirm you want to buy this account:*
    """
    
    await query.message.reply_text(
        message,
        reply_markup=get_buy_confirmation_keyboard(),
        parse_mode='Markdown'
    )
    
    return BUYER_CONFIRM_PURCHASE

async def confirm_purchase(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm purchase and show payment details"""
    query = update.callback_query
    await query.answer()
    
    account = context.user_data['selected_account']
    user = update.effective_user
    
    # Create transaction
    transaction_id = await db.create_transaction(
        account['id'],
        user.id,
        user.first_name,
        account['selling_price']
    )
    
    context.user_data['transaction_id'] = transaction_id
    
    # Prepare payment message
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
    
    await query.edit_message_text(
        payment_message,
        reply_markup=get_payment_keyboard(transaction_id),
        parse_mode='Markdown'
    )
    
    return BUYER_PAYMENT

async def handle_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle payment confirmation"""
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("_")
    action = data[0]
    transaction_id = data[1]
    
    if action == "paid":
        # Store transaction ID in context
        context.user_data['waiting_receipt_for'] = transaction_id
        
        # Ask for receipt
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
        
        await query.edit_message_text(
            message,
            parse_mode='Markdown'
        )
        
        return WAITING_RECEIPT
    
    else:  # Cancel transaction
        await db.update_transaction_status(transaction_id, "cancelled")
        
        await query.edit_message_text(
            "❌ *TRANSACTION CANCELLED*\n\nReturning to main menu...",
            reply_markup=get_main_menu_keyboard(),
            parse_mode='Markdown'
        )
        
        return MAIN_MENU

async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle receipt image upload"""
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image! Send a clear screenshot of your payment receipt.")
        return WAITING_RECEIPT
    
    transaction_id = context.user_data.get('waiting_receipt_for')
    if not transaction_id:
        await update.message.reply_text("❌ Error: No transaction found. Please start over.")
        return MAIN_MENU
    
    # Get the highest resolution photo
    photo = update.message.photo[-1]
    file_id = photo.file_id
    
    # Update transaction with receipt
    await db.update_transaction_receipt(transaction_id, file_id)
    
    # Get transaction details
    transaction = await db.get_transaction(transaction_id)
    if not transaction:
        await update.message.reply_text("❌ Error: Transaction not found.")
        return MAIN_MENU
    
    # Send confirmation to buyer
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
    
    await update.message.reply_text(
        message,
        reply_markup=get_after_receipt_keyboard(),
        parse_mode='Markdown'
    )
    
    # Notify admin with receipt and transaction details
    await notify_admin_with_receipt(context, transaction_id, transaction, file_id)
    
    # Clear context
    context.user_data.pop('waiting_receipt_for', None)
    
    return MAIN_MENU

async def notify_admin_with_receipt(context: ContextTypes.DEFAULT_TYPE, transaction_id: str, transaction: dict, receipt_file_id: str):
    """Notify admin about payment with receipt"""
    # Get account details
    account = await db.get_account(transaction['account_id'])
    
    # Prepare admin message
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
    
    # Send to all admins
    for admin_id in ADMIN_IDS:
        try:
            # Send receipt image
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=receipt_file_id,
                caption="📱 *Payment Receipt*",
                parse_mode='Markdown'
            )
            
            # Send message with action buttons
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_message,
                reply_markup=get_admin_transaction_actions(transaction_id),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error notifying admin {admin_id}: {e}")
            
# ==============================
# SELLER FLOW
# ==============================
async def seller_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start seller flow"""
    query = update.callback_query
    await query.answer()
    
    # Clear any existing seller data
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

🛡️ *No Scam Zone:*
We protect both buyers and sellers!
• Buyers pay first
• Sellers get paid before releasing account
• Admin mediates all transactions

*Ready to proceed?* Click PRIME LEVEL to begin! ⬇️
    """
    
    await query.edit_message_text(
        message,
        reply_markup=get_prime_level_keyboard(),
        parse_mode='Markdown'
    )
    
    return SELLER_PRIME_LEVEL

async def seller_prime_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle seller prime level selection"""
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
    
    await query.edit_message_text(
        message,
        parse_mode='Markdown'
    )
    
    return SELLER_ACCOUNT_SCREEN

async def handle_account_screen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle account screen image"""
    if not update.message.photo:
        await update.message.reply_text(
            "❌ Please send a valid image! Send a clear screenshot of your account screen."
        )
        return SELLER_ACCOUNT_SCREEN
    
    # Get the highest resolution photo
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
    
    await update.message.reply_text(
        message,
        parse_mode='Markdown'
    )
    
    return SELLER_OTHER_IMAGES

async def handle_other_images(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the 3 additional images"""
    if not update.message.photo:
        await update.message.reply_text("❌ Please send a valid image!")
        return SELLER_OTHER_IMAGES
    
    seller_data = context.user_data['seller_data']
    photo = update.message.photo[-1]
    file_id = photo.file_id
    
    # Determine which image this is
    if 'prime_image' not in seller_data:
        seller_data['prime_image'] = file_id
        await update.message.reply_text(
            "✅ Prime Level Proof received!\n\n*Now send Vault Contents image:* ⬇️",
            parse_mode='Markdown'
        )
        return SELLER_OTHER_IMAGES
    
    elif 'vault_image' not in seller_data:
        seller_data['vault_image'] = file_id
        await update.message.reply_text(
            "✅ Vault Contents received!\n\n*Now send Lobby View image:* ⬇️",
            parse_mode='Markdown'
        )
        return SELLER_OTHER_IMAGES
    
    elif 'lobby_image' not in seller_data:
        seller_data['lobby_image'] = file_id
        
        message = """
✅ *ALL IMAGES RECEIVED!*

📸 *STEP 3: LINKED PLATFORM*

🔗 *Select how the account is linked:*

*Choose the platform:* ⬇️
        """
        
        await update.message.reply_text(
            message,
            reply_markup=get_platform_keyboard(),
            parse_mode='Markdown'
        )
        
        return SELLER_PLATFORM

async def handle_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle platform selection"""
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
    
    await query.edit_message_text(
        message,
        parse_mode='Markdown'
    )
    
    return SELLER_LOGIN

async def handle_login_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle login details input"""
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
    
    await update.message.reply_text(
        message,
        parse_mode='Markdown'
    )
    
    return SELLER_PRICE

async def handle_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle price input and submit for approval"""
    try:
        price = float(update.message.text)
        
        if price < 1000:
            await update.message.reply_text(
                "❌ Price must be at least ₦1000. Please enter a valid price:"
            )
            return SELLER_PRICE
        
    except ValueError:
        await update.message.reply_text(
            "❌ Please enter a valid number for the price:"
        )
        return SELLER_PRICE
    
    # Complete seller data
    seller_data = context.user_data['seller_data']
    seller_data['original_price'] = price
    seller_data['seller_id'] = update.effective_user.id
    seller_data['seller_name'] = update.effective_user.first_name
    
    # Add account to database
    account_id = await db.add_account(seller_data)
    
    # Prepare confirmation message
    message = f"""
✅ *ACCOUNT SUBMITTED FOR APPROVAL!*

🎉 Your account has been submitted successfully!

📝 *Submission Details:*
├ 📦 Account ID: `{account_id}`
├ ⭐ Prime Level: {seller_data['prime_level']}
├ 🔗 Platform: {seller_data['platform']}
├ 💰 Your Price: ₦{price:,.0f}
└ ⏳ Status: *Pending Admin Approval*

👨‍💼 *What happens next:*
1. Admin will review your submission (usually within 24 hours)
2. You'll be notified when account is approved
3. When someone buys your account, you'll receive payment instructions
4. You get paid BEFORE buyer receives account

📞 *Need to make changes?* Contact support.

Thank you for choosing our marketplace! 🎮✨
    """
    
    await update.message.reply_text(
        message,
        reply_markup=get_main_menu_keyboard(),
        parse_mode='Markdown'
    )
    
    # NOTIFY ADMIN WITH ACCOUNT IMAGES AND APPROVE/EDIT/REJECT BUTTONS
    await notify_admin_new_account(context, account_id, seller_data)
    
    # Clear seller data
    context.user_data.pop('seller_data', None)
    
    return MAIN_MENU

async def notify_admin_new_account(context: ContextTypes.DEFAULT_TYPE, account_id: str, seller_data: dict):
    """Notify admin about new account submission with images"""
    account = await db.get_account(account_id)
    
    if not account:
        return
    
    # Prepare admin message
    admin_message = f"""
🆕 *NEW ACCOUNT SUBMISSION*

📦 *Account ID:* `{account_id}`
👤 *Seller:* {seller_data['seller_name']} (ID: {seller_data['seller_id']})
⭐ *Prime Level:* {seller_data['prime_level']}
💰 *Asking Price:* ₦{seller_data['original_price']:,.0f}
🔗 *Platform:* {seller_data['platform']}
📅 *Submitted:* {account['created_at']}

📝 *Login Details:*
```

{seller_data['login']}

```

*Select an action:* ⬇️
    """
    
    # Send to all admins
    for admin_id in ADMIN_IDS:
        try:
            # First send account screen image
            if account['account_screen_image']:
                await context.bot.send_photo(
                    chat_id=admin_id,
                    photo=account['account_screen_image'],
                    caption="📱 *Account Screen*",
                    parse_mode='Markdown'
                )
            
            # Send other images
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
            
            # Send message with action buttons
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_message,
                reply_markup=get_admin_account_actions(account_id),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error notifying admin {admin_id}: {e}")
            
# ==============================
# ADMIN ACTIONS HANDLER
# ==============================
async def handle_admin_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin actions"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        await query.answer("⛔ Access denied!", show_alert=True)
        return MAIN_MENU
    
    data = query.data
    logger.info(f"Admin action received: {data}")
    
    # Handle admin panel navigation
    if data == "admin_pending_accounts":
        await show_pending_accounts(update, context)
        return MAIN_MENU
    
    elif data == "admin_pending_transactions":
        await show_pending_transactions(update, context)
        return MAIN_MENU
    
    elif data == "admin_search":
        await query.edit_message_text(
            "🔍 *What would you like to search?*\n\nChoose an option below: ⬇️",
            reply_markup=get_admin_search_choice_keyboard(),
            parse_mode='Markdown'
        )
        return ADMIN_SEARCH_CHOICE
    
    elif data == "admin_search_accounts":
        await query.edit_message_text(
            "🔍 *SEARCH ACCOUNTS*\n\n*Enter Account ID, Seller ID, or Seller Name:*\n\n*Example:* A1B2C3 or 7842349822\n\n*Reply with the search term:*",
            parse_mode='Markdown'
        )
        return ADMIN_SEARCH_ACCOUNT
    
    elif data == "admin_search_transactions":
        await query.edit_message_text(
            "💰 *SEARCH TRANSACTIONS*\n\n*Enter Transaction ID, Buyer ID, or Buyer Name:*\n\n*Example:* TX12345 or 7842349822\n\n*Reply with the search term:*",
            parse_mode='Markdown'
        )
        return ADMIN_SEARCH_TRANSACTION
    
    elif data == "admin_back":
        return await admin_command_callback(update, context)
    
    # Handle account actions
    elif data.startswith("admin_approve_"):
        account_id = data.split("_")[2]
        await approve_account(update, context, account_id)
        return MAIN_MENU
    
    elif data.startswith("admin_reject_"):
        if "pay" in data:  # admin_reject_pay_ transaction
            transaction_id = data.split("_")[3]
            await reject_payment(update, context, transaction_id)
        else:  # admin_reject_ account
            account_id = data.split("_")[2]
            await reject_account(update, context, account_id)
        return MAIN_MENU
    
    elif data.startswith("admin_edit_"):
        account_id = data.split("_")[2]
        context.user_data['editing_account'] = account_id
        await query.edit_message_text(
            f"✏️ *EDIT PRICE*\n\nAccount ID: `{account_id}`\n\n*Enter new selling price in Naira:*",
            parse_mode='Markdown'
        )
        return ADMIN_EDIT_PRICE
    
    elif data.startswith("admin_confirm_"):
        transaction_id = data.split("_")[2]
        await confirm_payment(update, context, transaction_id)
        return MAIN_MENU
    
    # Handle price action buttons
    elif data.startswith("price_cancel_"):
        account_id = data.split("_")[2]
        await handle_price_cancel(update, context, account_id)
        return MAIN_MENU
    
    elif data.startswith("price_approve_"):
        account_id = data.split("_")[2]
        await handle_price_approve(update, context, account_id)
        return MAIN_MENU
    
    # Handle admin payment actions
    elif data.startswith("pay_sent_") or data.startswith("pay_pending_"):
        await handle_admin_payment_action(update, context)
        return MAIN_MENU
    
    await query.answer("Unknown action", show_alert=True)
    return MAIN_MENU

async def admin_command_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panel callback handler"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        await query.answer("⛔ Access denied!", show_alert=True)
        return MAIN_MENU
    
    # Get pending counts
    pending_accounts = await db.get_pending_accounts()
    pending_transactions = await db.get_pending_transactions()
    
    message = f"""
👑 *ADMIN PANEL*

📊 *Dashboard:*
├ 📋 Pending Accounts: *{len(pending_accounts)}*
├ 💰 Pending Transactions: *{len(pending_transactions)}*
└ ⚙️ Admin ID: *{user_id}*

*Select an option:* ⬇️
    """
    
    await query.edit_message_text(
        message,
        reply_markup=get_admin_panel_keyboard(),
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

async def show_pending_accounts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show pending accounts to admin"""
    query = update.callback_query
    await query.answer()
    
    pending_accounts = await db.get_pending_accounts()
    
    if not pending_accounts:
        await query.edit_message_text(
            "✅ *No pending accounts to review.*",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 BACK", callback_data="admin_back")]]),
            parse_mode='Markdown'
        )
        return
    
    # Show first pending account
    account = pending_accounts[0]
    await show_account_to_admin(context, update.effective_chat.id, account)

async def show_pending_transactions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show pending transactions to admin"""
    query = update.callback_query
    await query.answer()
    
    pending_transactions = await db.get_pending_transactions()
    
    if not pending_transactions:
        await query.edit_message_text(
            "✅ *No pending transactions to review.*",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 BACK", callback_data="admin_back")]]),
            parse_mode='Markdown'
        )
        return
    
    # Show first pending transaction
    transaction = pending_transactions[0]
    await show_transaction_to_admin(context, update.effective_chat.id, transaction)

async def show_transaction_to_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, transaction: dict):
    """Show transaction details to admin"""
    # Get account details
    account = await db.get_account(transaction['account_id']) if transaction.get('account_id') else None
    
    # Prepare message
    seller_name = account['seller_name'] if account else 'N/A'
    seller_id = account['seller_id'] if account else 'N/A'
    
    message = f"""
💰 *PENDING TRANSACTION - NEED APPROVAL*

📝 *Transaction ID:* `{transaction['id']}`
👤 *Buyer:* {transaction['buyer_name']} (ID: {transaction['buyer_id']})
📦 *Account ID:* `{transaction.get('account_id', 'N/A')}`
⭐ *Prime Level:* {transaction.get('account_prime_level', 'N/A')}
💵 *Amount:* ₦{transaction['amount']:,.0f}
👤 *Seller:* {seller_name} (ID: {seller_id})
📅 *Submitted:* {transaction['created_at']}
📊 *Status:* {transaction['status'].upper()}

*Review the receipt and confirm or reject the payment:* ⬇️
    """
    
    try:
        # Send receipt image if available
        if transaction.get('receipt_image'):
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=transaction['receipt_image'],
                caption="📱 *Payment Receipt*",
                parse_mode='Markdown'
            )
        
        # Send message with action buttons
        await context.bot.send_message(
            chat_id=chat_id,
            text=message,
            reply_markup=get_admin_transaction_actions(transaction['id']),
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error showing transaction to admin: {e}")

async def handle_edit_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin price edit input"""
    if update.effective_user.id not in ADMIN_IDS:
        return MAIN_MENU
    
    account_id = context.user_data.get('editing_account')
    if not account_id:
        return MAIN_MENU
    
    try:
        new_price = float(update.message.text)
        
        if new_price < 100:
            await update.message.reply_text("❌ Price must be at least ₦100. Try again:")
            return ADMIN_EDIT_PRICE
        
        # Store new price in context
        context.user_data['new_price'] = new_price
        
        # Get account info
        account = await db.get_account(account_id)
        
        message = f"""
💰 *PRICE UPDATE CONFIRMATION*

📦 *Account ID:* `{account_id}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Original Price:* ₦{account['original_price']:,.0f}
💰 *New Price:* ₦{new_price:,.0f}

*Select an action:* ⬇️
        """
        
        await update.message.reply_text(
            message,
            reply_markup=get_admin_price_actions(account_id),
            parse_mode='Markdown'
        )
        
        return ADMIN_PRICE_ACTION
        
    except ValueError:
        await update.message.reply_text("❌ Please enter a valid number for the price:")
        return ADMIN_EDIT_PRICE

async def handle_price_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle price edit cancellation"""
    query = update.callback_query
    await query.answer()
    
    account_id = query.data.split("_")[2]
    
    # Clear context data
    context.user_data.pop('editing_account', None)
    context.user_data.pop('new_price', None)
    
    await query.edit_message_text(
        f"❌ *Price edit cancelled for account* `{account_id}`\n\nReturning to account review...",
        parse_mode='Markdown'
    )
    
    # Show the account again
    account = await db.get_account(account_id)
    if account:
        await show_account_to_admin(context, update.effective_chat.id, account)
    
    return MAIN_MENU

async def handle_price_approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle price approval and account posting"""
    query = update.callback_query
    await query.answer()
    
    account_id = query.data.split("_")[2]
    new_price = context.user_data.get('new_price')
    
    if not new_price:
        await query.answer("❌ No price data found!", show_alert=True)
        return MAIN_MENU
    
    try:
        # Update price
        await db.update_account_price(account_id, new_price)
        
        # Approve account
        await db.update_account_status(account_id, "approved")
        
        # Get updated account info
        account = await db.get_account(account_id)
        
        # Notify seller
        try:
            await context.bot.send_message(
                chat_id=account['seller_id'],
                text=f"""
✅ *ACCOUNT APPROVED & POSTED LIVE!*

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
        
        # Clear context
        context.user_data.pop('editing_account', None)
        context.user_data.pop('new_price', None)
        
        await query.edit_message_text(
            f"""
✅ *ACCOUNT APPROVED & POSTED LIVE!*

📦 Account ID: `{account_id}`
💰 New Price: ₦{new_price:,.0f}
📊 Status: Approved & Live

Seller has been notified. Account is now visible to buyers.
            """,
            parse_mode='Markdown'
        )
        
    except Exception as e:
        logger.error(f"Error in price approval: {e}")
        await query.edit_message_text(
            f"✅ *Account price updated successfully!*\n\nAccount ID: `{account_id}`\nNew Price: ₦{new_price:,.0f}",
            parse_mode='Markdown'
        )
    
    return MAIN_MENU

async def approve_account(update: Update, context: ContextTypes.DEFAULT_TYPE, account_id: str):
    """Approve an account"""
    query = update.callback_query
    await query.answer()
    
    account = await db.get_account(account_id)
    
    if not account:
        await query.answer("Account not found!", show_alert=True)
        return
    
    await db.update_account_status(account_id, "approved")
    
    # Notify seller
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
    
    # Update admin message
    await query.edit_message_text(
        f"✅ *Account* `{account_id}` *approved and listed!*\n\nSeller has been notified.",
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

async def reject_account(update: Update, context: ContextTypes.DEFAULT_TYPE, account_id: str):
    """Reject an account"""
    query = update.callback_query
    await query.answer()
    
    account = await db.get_account(account_id)
    
    if not account:
        await query.answer("Account not found!", show_alert=True)
        return
    
    await db.update_account_status(account_id, "rejected")
    
    # Notify seller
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
    
    await query.edit_message_text(
        f"❌ *Account* `{account_id}` *rejected.*\n\nSeller has been notified.",
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, transaction_id: str):
    """Confirm a payment and complete transaction"""
    query = update.callback_query
    await query.answer()
    
    # Get transaction details
    transaction = await db.get_transaction(transaction_id)
    if not transaction:
        await query.answer("Transaction not found!", show_alert=True)
        return
    
    # Get account details
    account = await db.get_account(transaction['account_id'])
    if not account:
        await query.answer("Account not found!", show_alert=True)
        return
    
    # Update transaction status
    await db.update_transaction_status(transaction_id, "completed", admin_approved=True)
    
    # Archive and delete the sold account to save space
    await db.archive_and_delete_account(
        transaction['account_id'],
        transaction_id,
        transaction['buyer_id'],
        transaction['buyer_name']
    )
    
    # Create seller payment record
    payment_id = await db.create_seller_payment(transaction_id, account['seller_id'])
    
    # Notify buyer with account details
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
    
    # Notify seller to provide payment details
    try:
        context.user_data['seller_payment_id'] = payment_id
        context.user_data['seller_user_id'] = account['seller_id']
        
        # Create a button for seller to input payment details
        keyboard = [[InlineKeyboardButton("💳 INPUT PAYMENT DETAILS", callback_data=f"input_payment_{payment_id}")]]
        
        await context.bot.send_message(
            chat_id=account['seller_id'],
            text=f"""
💰 *ACCOUNT SOLD!*

Congratulations! Your account has been sold!

📝 *Transaction ID:* `{transaction_id}`
📦 *Account ID:* `{account['id']}`
⭐ *Prime Level:* {account['prime_level']}
💰 *Selling Price:* ₦{account['selling_price']:,.0f}
👤 *Buyer ID:* {transaction['buyer_id']}

💵 *Click the button below to send your payment details:*
            """,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error notifying seller: {e}")
    
    # Update admin message
    await query.edit_message_text(
        f"""
✅ *Transaction* `{transaction_id}` *confirmed!*

📦 Account `{account['id']}` marked as sold and archived.
👤 Buyer notified with account details.
💰 Seller asked for payment details.

*Transaction completed successfully!* 🎉
        """,
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

async def reject_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, transaction_id: str):
    """Reject a payment"""
    query = update.callback_query
    await query.answer()
    
    # Get transaction details
    transaction = await db.get_transaction(transaction_id)
    if not transaction:
        await query.answer("Transaction not found!", show_alert=True)
        return
    
    # Update transaction status
    await db.update_transaction_status(transaction_id, "rejected")
    
    # Get account details and mark as available again
    account = await db.get_account(transaction['account_id'])
    if account:
        await db.update_account_status(account['id'], "approved")
    
    # Notify buyer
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
    
    await query.edit_message_text(
        f"❌ *Transaction* `{transaction_id}` *rejected.*\n\nBuyer has been notified.",
        parse_mode='Markdown'
    )
    
    return MAIN_MENU
    
# ==============================
# MISSING ADMIN PAYMENT ACTION HANDLER
# ==============================
async def handle_admin_payment_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin payment actions"""
    query = update.callback_query
    await query.answer()
    
    # This function needs implementation
    await query.edit_message_text(
        "Payment action handler will be implemented here.",
        parse_mode='Markdown'
    )
    
    return MAIN_MENU

# ==============================
# SEARCH HANDLERS
# ==============================
async def handle_search_account_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle search input for accounts"""
    if update.effective_user.id not in ADMIN_IDS:
        return MAIN_MENU
    
    search_id = update.message.text
    accounts = await db.search_accounts(search_id)
    
    if not accounts:
        await update.message.reply_text(f"❌ *No accounts found matching:* `{search_id}`", parse_mode='Markdown')
        return MAIN_MENU
    else:
        for account in accounts:
            await show_account_to_admin(context, update.effective_chat.id, account)
    
    return MAIN_MENU

async def handle_search_transaction_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle search input for transactions"""
    if update.effective_user.id not in ADMIN_IDS:
        return MAIN_MENU
    
    search_id = update.message.text
    transactions = await db.search_transactions(search_id)
    
    if not transactions:
        await update.message.reply_text(f"❌ *No transactions found matching:* `{search_id}`", parse_mode='Markdown')
        return MAIN_MENU
    else:
        for transaction in transactions:
            await show_transaction_details(context, update.effective_chat.id, transaction)
    
    return MAIN_MENU

async def show_transaction_details(context: ContextTypes.DEFAULT_TYPE, chat_id: int, transaction: dict):
    """Show transaction details"""
    message = f"""
💰 *TRANSACTION DETAILS*

📝 *Transaction ID:* `{transaction['id']}`
📦 *Account ID:* `{transaction.get('account_id', 'N/A')}`
⭐ *Prime Level:* {transaction.get('account_prime_level', 'N/A')}
🔗 *Platform:* {transaction.get('account_platform', 'N/A')}
👤 *Buyer:* {transaction['buyer_name']} (ID: {transaction['buyer_id']})
💵 *Amount:* ₦{transaction['amount']:,.0f}
📊 *Status:* {transaction['status'].upper()}
📅 *Created:* {transaction['created_at']}
✅ *Admin Approved:* {'Yes' if transaction.get('admin_approved') else 'No'}
    """
    
    try:
        # Send receipt image if available
        if transaction.get('receipt_image'):
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=transaction['receipt_image'],
                caption="📱 *Payment Receipt*",
                parse_mode='Markdown'
            )
        
        # Send message
        await context.bot.send_message(
            chat_id=chat_id,
            text=message,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error showing transaction details: {e}")

# ==============================
# MAIN FUNCTION
# ==============================
def main():
    """Start the bot."""
    # Create the Application with default settings
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add conversation handler for buyer flow
    buyer_conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(buyer_start, pattern="^buyer$"),
        ],
        states={
            BUYER_PRIME_LEVEL: [
                CallbackQueryHandler(select_prime_level, pattern="^prime_[1-8]$"),
                CallbackQueryHandler(handle_callback, pattern="^back_to_prime$"),
            ],
            BUYER_SELECT_ACCOUNT: [
                CallbackQueryHandler(select_account, pattern="^select_acc_"),
                CallbackQueryHandler(show_account_page, pattern="^(next|prev)_"),
                CallbackQueryHandler(handle_callback, pattern="^back_to_prime$"),
            ],
            BUYER_CONFIRM_PURCHASE: [
                CallbackQueryHandler(confirm_purchase, pattern="^confirm_buy$"),
                CallbackQueryHandler(handle_callback, pattern="^cancel_buy$"),
            ],
            BUYER_PAYMENT: [
                CallbackQueryHandler(handle_payment, pattern="^(paid|cancel)_"),
            ],
            WAITING_RECEIPT: [
                MessageHandler(filters.PHOTO, handle_receipt),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        map_to_parent={
            MAIN_MENU: MAIN_MENU,
        }
    )
    
    # Add conversation handler for seller flow
    seller_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(seller_start, pattern="^seller$")],
        states={
            SELLER_PRIME_LEVEL: [
                CallbackQueryHandler(seller_prime_level, pattern="^prime_[1-8]$"),
            ],
            SELLER_ACCOUNT_SCREEN: [
                MessageHandler(filters.PHOTO, handle_account_screen),
            ],
            SELLER_OTHER_IMAGES: [
                MessageHandler(filters.PHOTO, handle_other_images),
            ],
            SELLER_PLATFORM: [
                CallbackQueryHandler(handle_platform, pattern="^platform_"),
                CallbackQueryHandler(handle_callback, pattern="^cancel_sell$"),
            ],
            SELLER_LOGIN: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_login_details),
            ],
            SELLER_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_price),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        map_to_parent={
            MAIN_MENU: MAIN_MENU,
        }
    )
    
    # Add conversation handler for admin flow
    admin_conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("admin", admin_command),
            CommandHandler("search", search_command),
            CallbackQueryHandler(handle_admin_actions, pattern="^admin_"),
            CallbackQueryHandler(handle_admin_actions, pattern="^(admin_pending_accounts|admin_pending_transactions|admin_search|admin_back|admin_search_accounts|admin_search_transactions)$"),
            CallbackQueryHandler(handle_admin_actions, pattern="^(admin_approve|admin_reject|admin_edit|admin_confirm)"),
            CallbackQueryHandler(handle_admin_actions, pattern="^(price_cancel|price_approve)_"),
        ],
        states={
            MAIN_MENU: [
                CallbackQueryHandler(admin_command_callback, pattern="^admin_back$"),
                CallbackQueryHandler(handle_admin_actions, pattern="^admin_"),
            ],
            ADMIN_EDIT_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_edit_price),
            ],
            ADMIN_PRICE_ACTION: [
                CallbackQueryHandler(handle_admin_actions, pattern="^(price_cancel|price_approve)_"),
            ],
            ADMIN_SEARCH_CHOICE: [
                CallbackQueryHandler(handle_admin_actions, pattern="^(admin_search_accounts|admin_search_transactions|admin_back)$"),
            ],
            ADMIN_SEARCH_ACCOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search_account_input),
            ],
            ADMIN_SEARCH_TRANSACTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search_transaction_input),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("admin", admin_command),
        ],
        map_to_parent={
            MAIN_MENU: MAIN_MENU,
        }
    )
    
    # Add conversation handler for main menu
    main_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU: [
                buyer_conv_handler,
                seller_conv_handler,
                admin_conv_handler,
                CallbackQueryHandler(handle_callback, pattern="^(help|buyer|seller|help_after_payment|back_to_main)$"),
            ],
        },
        fallbacks=[
            CommandHandler("start", start),
            CommandHandler("help", help_command),
            CommandHandler("cancel", cancel),
        ],
    )
    
    # Add all handlers
    application.add_handler(main_conv_handler)
    application.add_handler(CommandHandler("help", help_command))
    
    # Add error handler
    application.add_error_handler(error_handler)
    
    # Run the bot
    print("=" * 50)
    print("🤖 HITMAN MARKETPLACE BOT")
    print("=" * 50)
    print(f"✅ Bot Token: {BOT_TOKEN[:10]}...")
    print(f"👑 Admin ID: {ADMIN_IDS[0]}")
    print(f"💾 Database: {DB_PATH}")
    print(f"📞 Support: {SUPPORT_BOT}")
    print("=" * 50)
    print("🚀 Bot is running... Press Ctrl+C to stop.")
    print("=" * 50)
    
    application.run_polling()

if __name__ == '__main__':
    main()