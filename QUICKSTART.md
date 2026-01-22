# Quick Start Guide - 15 Minutes Setup

Get your bot running in 15 minutes!

## Step 1: Get Bot Token (2 minutes)

1. Open Telegram, search `@BotFather`
2. Send `/newbot`
3. Name your bot (e.g., "Hitman Marketplace")
4. Username (e.g., "hitman_marketplace_bot")
5. **Copy the token** (looks like: `1234567890:ABCdef...`)

## Step 2: Get Your Admin ID (1 minute)

1. Search `@userinfobot` on Telegram
2. Send any message
3. **Copy your ID** (looks like: `7842349822`)

## Step 3: Setup Supabase Database (5 minutes)

1. Go to https://supabase.com
2. Sign up → "New Project"
3. Project name: `hitman-marketplace`
4. Create strong password → **Save it!**
5. Wait 2 minutes for setup
6. Click "Settings" → "API"
7. **Copy:**
   - Project URL
   - Service Role Key (click "Reveal")

8. Click "SQL Editor" → "New query"
9. Paste this SQL and click "Run":

```sql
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
  status TEXT DEFAULT 'pending',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  buyer_id BIGINT,
  sold_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS transactions (
  id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  account_prime_level INTEGER,
  account_platform TEXT,
  buyer_id BIGINT NOT NULL,
  buyer_name TEXT,
  amount DECIMAL(10,2) NOT NULL,
  status TEXT DEFAULT 'pending',
  receipt_image TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  admin_approved BOOLEAN DEFAULT FALSE,
  admin_approved_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS seller_payments (
  id TEXT PRIMARY KEY,
  transaction_id TEXT NOT NULL,
  seller_id BIGINT NOT NULL,
  account_id TEXT NOT NULL,
  bank_name TEXT,
  account_name TEXT,
  account_number TEXT,
  amount DECIMAL(10,2) NOT NULL,
  status TEXT DEFAULT 'pending',
  requested_at TIMESTAMPTZ DEFAULT NOW(),
  paid_at TIMESTAMPTZ,
  admin_receipt_image TEXT
);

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

ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE seller_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE sold_accounts_archive ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Service role can manage accounts" ON accounts FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role can manage transactions" ON transactions FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role can manage seller_payments" ON seller_payments FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role can manage archive" ON sold_accounts_archive FOR ALL TO service_role USING (true) WITH CHECK (true);
```

## Step 4: Configure Bot (3 minutes)

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` with your values:
```env
BOT_TOKEN=paste_your_bot_token_here
ADMIN_IDS=paste_your_admin_id_here
VITE_SUPABASE_URL=paste_supabase_url_here
SUPABASE_SERVICE_ROLE_KEY=paste_service_role_key_here
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Step 5: Test & Run (2 minutes)

1. Test connection:
```bash
python test_connection.py
```

You should see all ✅ green checks!

2. Run bot:
```bash
python bot.py
```

3. Open Telegram, find your bot, send `/start`

**SUCCESS!** Your bot is running! 🎉

## Step 6: Deploy for 24/7 (Optional - 10 minutes)

### Using Render.com (Free Forever)

1. Create GitHub account if you don't have one
2. Upload your code to GitHub (don't commit `.env`!)
3. Go to https://render.com
4. "New +" → "Web Service"
5. Connect GitHub repository
6. Add environment variables from your `.env`
7. Deploy!

See SETUP_GUIDE.md for detailed deployment instructions.

---

## What's Next?

### Test the Bot:

1. **As Seller:**
   - Click "SELL ACCOUNT"
   - Upload 4 images
   - Enter details
   - **Provide bank account details**
   - Wait for approval

2. **As Admin:**
   - Send `/admin` to bot
   - View pending accounts
   - Approve/reject listings

3. **As Buyer:**
   - Click "BUY ACCOUNT"
   - Select prime level
   - Browse accounts
   - Make purchase

### How Seller Payment Works:

1. Seller provides bank details when listing account
2. Admin sees bank details when approving
3. When account sells:
   - Admin gets reminder with seller's bank details
   - Admin transfers money
   - Admin uploads transfer receipt
   - **Seller receives payment notification with receipt image**

---

## Troubleshooting

**Bot not responding?**
- Check BOT_TOKEN is correct
- Make sure bot is running (`python bot.py`)

**Database errors?**
- Check Supabase credentials
- Verify SQL migration ran successfully

**Test failed?**
- Run `python test_connection.py`
- Fix errors shown

---

## Commands

- `/start` - Start bot
- `/help` - Show help
- `/admin` - Admin panel (admins only)

---

**Need more details?** Read [SETUP_GUIDE.md](SETUP_GUIDE.md)

**Ready to deploy 24/7?** See deployment section in [SETUP_GUIDE.md](SETUP_GUIDE.md)
