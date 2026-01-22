# Hitman Marketplace Bot - Complete Setup Guide

## Overview
This is a complete Telegram bot for buying and selling Free Fire accounts with secure payment processing, admin verification, and automated seller payments.

## Features
- ✅ Buy accounts by prime level
- ✅ Sell accounts with automated listing
- ✅ Seller payment details collected during listing
- ✅ Admin verification for all transactions
- ✅ Automated payment to sellers with receipt upload
- ✅ Image storage via Telegram file IDs
- ✅ Supabase database for reliable data storage
- ✅ Error forwarding to admin
- ✅ Complete transaction tracking

## Prerequisites
- Python 3.8 or higher
- Telegram account
- Supabase account (free tier available)

---

## Step 1: Create Telegram Bot

### 1.1 Get Bot Token
1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow prompts to:
   - Choose a name for your bot (e.g., "Hitman Marketplace")
   - Choose a username (must end in 'bot', e.g., "hitman_marketplace_bot")
4. **Save the bot token** - you'll need this later

### 1.2 Get Your Admin ID
1. Search for `@userinfobot` on Telegram
2. Send any message to it
3. **Save your user ID** - this is your admin ID

---

## Step 2: Setup Supabase Database

### 2.1 Create Supabase Project
1. Go to [https://supabase.com](https://supabase.com)
2. Click "Start your project"
3. Sign up or log in
4. Click "New Project"
5. Fill in:
   - **Project name**: hitman-marketplace
   - **Database password**: Create a strong password (save it!)
   - **Region**: Choose closest to you
   - **Pricing plan**: Free
6. Click "Create new project"
7. Wait 2-3 minutes for project setup

### 2.2 Get Supabase Credentials
1. In your Supabase project dashboard, click "Settings" (gear icon)
2. Click "API" in the sidebar
3. **Save these values:**
   - **Project URL**: Under "Project URL"
   - **Service Role Key**: Under "Project API keys" → "service_role" (click "Reveal" to see it)

### 2.3 Run Database Migration
1. In Supabase dashboard, click "SQL Editor" in sidebar
2. Click "New query"
3. Copy and paste this entire SQL code:

```sql
/*
  Hitman Marketplace Database Schema
  Run this once to set up all tables
*/

-- Create accounts table
CREATE TABLE IF NOT EXISTS accounts (
  id TEXT PRIMARY KEY,
  prime_level INTEGER NOT NULL,
  account_screen_image TEXT,
  prime_image TEXT,
  vault_image TEXT,
  lobby_image TEXT,
  platform TEXT NOT NULL,
  login_details TEXT NOT NULL,
  original_price DECIMAL(10,2) NOT NULL,
  selling_price DECIMAL(10,2) NOT NULL,
  seller_id BIGINT NOT NULL,
  seller_name TEXT,
  seller_bank_name TEXT,
  seller_account_name TEXT,
  seller_account_number TEXT,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'sold', 'rejected')),
  created_at TIMESTAMPTZ DEFAULT NOW(),
  buyer_id BIGINT,
  sold_at TIMESTAMPTZ
);

-- Create transactions table
CREATE TABLE IF NOT EXISTS transactions (
  id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  account_prime_level INTEGER,
  account_platform TEXT,
  buyer_id BIGINT NOT NULL,
  buyer_name TEXT,
  amount DECIMAL(10,2) NOT NULL,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending_receipt', 'pending_approval', 'completed', 'rejected', 'cancelled')),
  receipt_image TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  admin_approved BOOLEAN DEFAULT FALSE,
  admin_approved_at TIMESTAMPTZ,
  FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
);

-- Create seller_payments table
CREATE TABLE IF NOT EXISTS seller_payments (
  id TEXT PRIMARY KEY,
  transaction_id TEXT NOT NULL,
  seller_id BIGINT NOT NULL,
  account_id TEXT NOT NULL,
  bank_name TEXT,
  account_name TEXT,
  account_number TEXT,
  amount DECIMAL(10,2) NOT NULL,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'paid', 'failed')),
  requested_at TIMESTAMPTZ DEFAULT NOW(),
  paid_at TIMESTAMPTZ,
  admin_receipt_image TEXT,
  FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
);

-- Create sold_accounts_archive table
CREATE TABLE IF NOT EXISTS sold_accounts_archive (
  id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  prime_level INTEGER NOT NULL,
  platform TEXT NOT NULL,
  selling_price DECIMAL(10,2) NOT NULL,
  seller_id BIGINT NOT NULL,
  seller_name TEXT,
  buyer_id BIGINT NOT NULL,
  buyer_name TEXT,
  sold_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_accounts_status ON accounts(status);
CREATE INDEX IF NOT EXISTS idx_accounts_prime_level ON accounts(prime_level, status);
CREATE INDEX IF NOT EXISTS idx_accounts_seller ON accounts(seller_id);
CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(status);
CREATE INDEX IF NOT EXISTS idx_transactions_buyer ON transactions(buyer_id);
CREATE INDEX IF NOT EXISTS idx_seller_payments_status ON seller_payments(status);
CREATE INDEX IF NOT EXISTS idx_seller_payments_seller ON seller_payments(seller_id);

-- Enable Row Level Security
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE seller_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE sold_accounts_archive ENABLE ROW LEVEL SECURITY;

-- Create RLS policies
CREATE POLICY "Service role can manage accounts"
  ON accounts FOR ALL TO service_role
  USING (true) WITH CHECK (true);

CREATE POLICY "Service role can manage transactions"
  ON transactions FOR ALL TO service_role
  USING (true) WITH CHECK (true);

CREATE POLICY "Service role can manage seller_payments"
  ON seller_payments FOR ALL TO service_role
  USING (true) WITH CHECK (true);

CREATE POLICY "Service role can manage archive"
  ON sold_accounts_archive FOR ALL TO service_role
  USING (true) WITH CHECK (true);
```

4. Click "Run" (bottom right)
5. You should see "Success. No rows returned"

---

## Step 3: Configure Bot Locally

### 3.1 Install Python (if not installed)
**Windows:**
1. Download Python from [python.org](https://www.python.org/downloads/)
2. Run installer, check "Add Python to PATH"
3. Click "Install Now"

**Mac/Linux:**
```bash
# Mac
brew install python3

# Linux (Ubuntu/Debian)
sudo apt update
sudo apt install python3 python3-pip
```

### 3.2 Setup Project
1. Create a folder for your bot:
```bash
mkdir hitman-marketplace
cd hitman-marketplace
```

2. Save these files in the folder:
   - `bot.py` (the main bot file)
   - `requirements.txt`
   - `.env.example`

3. Create your `.env` file:
```bash
# Copy the example
cp .env.example .env

# Edit .env with your details
```

4. Edit `.env` file with your actual values:
```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_IDS=7842349822
BANK_INFO=Bank: Opay\nAcc: 8067784193\nName: Ebube Daniel Iwuchukwu
GROUP_LINK=https://chat.whatsapp.com/J9OxjN8ariJF1Vf3ypH3XU
CHANNEL_LINK=https://t.me/HITMAN_LIKES_BOT_GROUP
WHATSAPP_LINK=https://wa.me/2348067784193
SUPPORT_BOT=@HITMAN_SUPPORT_bot
VITE_SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
```

### 3.3 Install Dependencies
```bash
pip install -r requirements.txt
```

### 3.4 Test Bot Locally
```bash
python bot.py
```

You should see:
```
==================================================
🤖 HITMAN MARKETPLACE BOT
==================================================
✅ Bot Token: 1234567890...
👑 Admin IDs: [7842349822]
💾 Database: Supabase
📞 Support: @HITMAN_SUPPORT_bot
==================================================
🚀 Bot is running... Press Ctrl+C to stop.
==================================================
```

Open Telegram, search for your bot, and send `/start`!

---

## Step 4: Deploy for 24/7 Hosting (FREE)

We'll use **Render.com** for free 24/7 hosting.

### 4.1 Prepare for Deployment

Create `runtime.txt` in your project folder:
```
python-3.11.0
```

Create `start.sh` in your project folder:
```bash
#!/bin/bash
python bot.py
```

Make it executable:
```bash
chmod +x start.sh
```

### 4.2 Create GitHub Repository

1. Go to [github.com](https://github.com)
2. Click "+" → "New repository"
3. Repository name: `hitman-marketplace-bot`
4. Make it **Private** (recommended)
5. Click "Create repository"

6. Upload your code:
```bash
# Initialize git (if not done)
git init
git add .
git commit -m "Initial commit"

# Connect to GitHub (replace with your URL)
git remote add origin https://github.com/yourusername/hitman-marketplace-bot.git
git branch -M main
git push -u origin main
```

**Important:** Create a `.gitignore` file:
```
.env
__pycache__/
*.pyc
.DS_Store
```

Then commit and push:
```bash
git add .gitignore
git commit -m "Add gitignore"
git push
```

### 4.3 Deploy on Render

1. Go to [render.com](https://render.com)
2. Sign up with GitHub
3. Click "New +" → "Web Service"
4. Connect your GitHub repository
5. Select `hitman-marketplace-bot`
6. Configure:
   - **Name**: hitman-marketplace
   - **Region**: Choose closest to you
   - **Branch**: main
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `./start.sh` or `python bot.py`
   - **Instance Type**: Free

7. Add Environment Variables (click "Advanced"):
   - Add each variable from your `.env` file:
     - `BOT_TOKEN` = your_bot_token
     - `ADMIN_IDS` = your_admin_id
     - `VITE_SUPABASE_URL` = your_supabase_url
     - `SUPABASE_SERVICE_ROLE_KEY` = your_service_role_key
     - `BANK_INFO` = your_bank_info
     - (Add all others from `.env`)

8. Click "Create Web Service"

9. Wait 3-5 minutes for deployment

10. Once deployed, your bot will be running 24/7!

### 4.4 Alternative: Deploy on Railway.app

1. Go to [railway.app](https://railway.app)
2. Click "Start a New Project"
3. Choose "Deploy from GitHub repo"
4. Select your repository
5. Add environment variables (same as Render)
6. Deploy!

**Note:** Railway free tier gives you $5/month credit (enough for small bots).

---

## Step 5: How the Bot Works

### For Sellers:
1. Click "SELL ACCOUNT"
2. Select prime level
3. Upload 4 images (account screen, prime proof, vault, lobby)
4. Select platform (Google, Facebook, etc.)
5. Provide login details
6. Set asking price
7. **Provide bank account details** (bank name, account name, account number)
8. Confirm details
9. Wait for admin approval
10. When sold, receive payment notification with receipt

### For Buyers:
1. Click "BUY ACCOUNT"
2. Select prime level
3. Browse available accounts
4. Select account and confirm purchase
5. Make payment to provided bank details
6. Upload payment receipt
7. Wait for admin approval (15-30 mins)
8. Receive account login details

### For Admin:
1. Use `/admin` command to open admin panel
2. Review pending accounts (approve/edit price/reject)
3. Review pending transactions (confirm/reject payment)
4. When transaction confirmed:
   - Buyer receives account details
   - Admin gets seller payment reminder
5. Admin transfers money to seller's bank account
6. Admin uploads payment receipt
7. Seller receives payment confirmation with receipt

---

## Step 6: Bot Commands

### User Commands:
- `/start` - Start the bot
- `/help` - Show help menu

### Admin Commands:
- `/admin` - Open admin panel
  - View pending accounts
  - View pending transactions
  - View pending seller payments
  - Search accounts/transactions

---

## How Seller Payment Works

### During Listing:
1. Seller provides bank details:
   - Bank name (e.g., "Opay")
   - Account name (e.g., "John Doe")
   - Account number (e.g., "1234567890")
2. Details stored with account in database
3. Admin sees these details when reviewing account

### After Sale:
1. Admin confirms buyer's payment
2. Buyer receives account login details
3. **Admin receives reminder** with seller's bank details
4. Admin transfers money to seller's account
5. Admin uploads transfer receipt
6. **Seller receives:**
   - Notification that account sold
   - Payment amount
   - Their bank details (for verification)
   - Transfer receipt image

---

## Troubleshooting

### Bot not responding:
```bash
# Check if bot is running
python bot.py
# Look for errors in output
```

### Database errors:
1. Check Supabase credentials in `.env`
2. Verify migration ran successfully
3. Check Supabase dashboard for errors

### Deployment errors:
1. Check environment variables are set
2. Check build logs on Render/Railway
3. Verify all files are committed to GitHub

### Test Supabase connection:
```python
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("VITE_SUPABASE_URL")
key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
supabase = create_client(url, key)

# Test query
result = supabase.table("accounts").select("*").execute()
print(f"Success! Found {len(result.data)} accounts")
```

---

## Security Notes

1. **Never commit `.env` to GitHub** - Use `.gitignore`
2. **Keep service role key secret** - Never share it
3. **Use strong passwords** for Supabase
4. **Enable 2FA** on your accounts (Telegram, GitHub, Supabase)
5. **Regularly backup database** from Supabase dashboard

---

## Monitoring

### Check bot status:
- Render: Dashboard → Logs
- Railway: Project → Deployments → Logs

### Check database:
- Supabase: Table Editor
- View all accounts, transactions, payments

### Admin notifications:
- All errors forwarded to admin Telegram automatically
- Monitor pending items via `/admin` command

---

## Maintenance

### Update bot code:
```bash
# Make changes to bot.py
git add .
git commit -m "Update bot"
git push
# Render/Railway will auto-deploy
```

### Database backup:
1. Supabase dashboard
2. Database → Backups
3. Enable automated daily backups

### View logs:
- Check Render/Railway logs for errors
- Check Supabase logs for database issues

---

## Support

If you need help:
1. Check this guide first
2. Review error messages carefully
3. Test locally before deploying
4. Check Supabase table data
5. Review bot logs

---

## Summary Checklist

- [ ] Created Telegram bot with BotFather
- [ ] Got admin Telegram ID
- [ ] Created Supabase project
- [ ] Ran database migration SQL
- [ ] Created `.env` file with all credentials
- [ ] Tested bot locally
- [ ] Created GitHub repository
- [ ] Deployed to Render/Railway
- [ ] Added environment variables on hosting platform
- [ ] Bot running 24/7
- [ ] Tested all features (buy, sell, admin panel)

**Your bot is now ready for production use!** 🎉
