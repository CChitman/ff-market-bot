# Hitman Marketplace Bot

A complete Telegram bot for buying and selling Free Fire game accounts with secure payment processing.

## Features

- 🛒 **Buy Accounts** - Browse and purchase accounts by prime level
- 💰 **Sell Accounts** - List your accounts with automatic verification
- 🔒 **Secure Payments** - Sellers get paid before buyers receive accounts
- 🏦 **Automated Seller Payments** - Collect bank details during listing
- 👨‍💼 **Admin Panel** - Complete transaction management
- 💳 **Receipt System** - Admins upload payment receipts for sellers
- 📊 **Transaction Tracking** - Full history and status tracking
- 🛡️ **No Scam Zone** - Protected by admin verification

## Quick Start

1. **Setup Guide**: Read [SETUP_GUIDE.md](SETUP_GUIDE.md) for complete step-by-step instructions
2. **Create Telegram Bot**: Get token from @BotFather
3. **Setup Supabase**: Create free database
4. **Configure**: Copy `.env.example` to `.env` and add your credentials
5. **Run**: `python bot.py`
6. **Deploy**: Follow deployment guide for 24/7 hosting

## How It Works

### Selling Flow
1. Seller lists account with images and details
2. **Seller provides bank account details** (bank, account name, account number)
3. Admin approves/rejects listing
4. Account goes live for buyers

### Buying Flow
1. Buyer selects account and makes payment
2. Buyer uploads payment receipt
3. Admin verifies payment
4. Buyer receives account details
5. **Admin pays seller and uploads receipt**
6. Seller receives payment confirmation with receipt

### Payment to Sellers
1. When account sells, admin gets reminder with seller's bank details
2. Admin transfers money to seller's account
3. Admin uploads transfer receipt
4. **Seller receives notification with receipt image**

## Tech Stack

- **Bot Framework**: python-telegram-bot
- **Database**: Supabase (PostgreSQL)
- **Hosting**: Render.com / Railway.app (Free)
- **Image Storage**: Telegram file_id system

## Files

- `bot.py` - Main bot application
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variables template
- `SETUP_GUIDE.md` - Complete setup instructions
- `start.sh` - Deployment startup script
- `runtime.txt` - Python version for deployment

## Environment Variables

```env
BOT_TOKEN=your_telegram_bot_token
ADMIN_IDS=your_telegram_user_id
VITE_SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_key
BANK_INFO=your_bank_details
```

See `.env.example` for complete list.

## Commands

### User Commands
- `/start` - Start the bot
- `/help` - Show help menu

### Admin Commands
- `/admin` - Open admin panel
  - View pending accounts
  - View pending transactions
  - View pending seller payments
  - Search accounts/transactions

## Database Schema

### Tables
- `accounts` - Game account listings with seller payment details
- `transactions` - Purchase transactions with buyer receipts
- `seller_payments` - Payment tracking with admin receipts
- `sold_accounts_archive` - Historical sales records

## Support

For detailed setup instructions, troubleshooting, and deployment guide, see [SETUP_GUIDE.md](SETUP_GUIDE.md).

## Security

- All sensitive data in `.env` (never commit to git)
- Supabase RLS policies enabled
- Service role key for bot access only
- Error forwarding to admin
- Secure payment verification

## License

Private - All rights reserved

---

**Need Help?** Check SETUP_GUIDE.md for complete instructions!
