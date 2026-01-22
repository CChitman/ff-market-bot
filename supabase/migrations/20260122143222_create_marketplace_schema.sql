/*
  # Hitman Marketplace Database Schema

  ## Overview
  This migration creates the complete database schema for the Telegram bot marketplace
  that handles buying and selling of Free Fire accounts with secure payment processing.

  ## Tables Created
  
  1. **accounts**
     - Stores game account listings with all images and details
     - Includes seller information and payment details
     - Tracks account status (pending, approved, sold, rejected)
  
  2. **transactions**
     - Records all purchase transactions
     - Stores buyer payment receipts
     - Tracks admin approval status
  
  3. **seller_payments**
     - Manages payments to sellers
     - Stores admin payment receipts
     - Links transactions to seller payouts
  
  4. **sold_accounts_archive**
     - Archives completed sales for record keeping
     - Helps keep main accounts table clean
  
  ## Security
  - RLS enabled on all tables
  - Policies restrict access to authenticated admin users
  - No public access allowed (bot uses service role key)
  
  ## Important Notes
  - All image files stored as Telegram file_ids (strings)
  - Seller payment details collected during listing
  - Payment flow includes receipt uploads for transparency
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

-- Create RLS policies (bot will use service role key, so these are restrictive by default)
-- Accounts policies
CREATE POLICY "Service role can manage accounts"
  ON accounts
  FOR ALL
  TO service_role
  USING (true)
  WITH CHECK (true);

-- Transactions policies  
CREATE POLICY "Service role can manage transactions"
  ON transactions
  FOR ALL
  TO service_role
  USING (true)
  WITH CHECK (true);

-- Seller payments policies
CREATE POLICY "Service role can manage seller_payments"
  ON seller_payments
  FOR ALL
  TO service_role
  USING (true)
  WITH CHECK (true);

-- Archive policies
CREATE POLICY "Service role can manage archive"
  ON sold_accounts_archive
  FOR ALL
  TO service_role
  USING (true)
  WITH CHECK (true);