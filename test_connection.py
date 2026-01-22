#!/usr/bin/env python3
"""
Test script to verify Telegram Bot and Supabase connections
Run this to make sure everything is configured correctly before starting the bot
"""

import os
from dotenv import load_dotenv

load_dotenv()

def test_env_variables():
    """Test if all required environment variables are set"""
    print("=" * 50)
    print("TESTING ENVIRONMENT VARIABLES")
    print("=" * 50)

    required_vars = [
        "BOT_TOKEN",
        "ADMIN_IDS",
        "VITE_SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY"
    ]

    all_set = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            if var in ["BOT_TOKEN", "SUPABASE_SERVICE_ROLE_KEY"]:
                print(f"✅ {var}: {value[:10]}...")
            else:
                print(f"✅ {var}: {value}")
        else:
            print(f"❌ {var}: NOT SET")
            all_set = False

    print()
    return all_set

def test_supabase():
    """Test Supabase connection"""
    print("=" * 50)
    print("TESTING SUPABASE CONNECTION")
    print("=" * 50)

    try:
        from supabase import create_client

        url = os.getenv("VITE_SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

        if not url or not key:
            print("❌ Supabase credentials not found in .env")
            return False

        supabase = create_client(url, key)

        result = supabase.table("accounts").select("*").limit(1).execute()
        print(f"✅ Supabase connected successfully!")
        print(f"✅ Database accessible")
        print(f"   Found {len(result.data)} test records")
        print()
        return True

    except ImportError:
        print("❌ supabase package not installed")
        print("   Run: pip install -r requirements.txt")
        print()
        return False
    except Exception as e:
        print(f"❌ Supabase connection failed: {e}")
        print("   Check your VITE_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY")
        print()
        return False

def test_telegram():
    """Test Telegram Bot connection"""
    print("=" * 50)
    print("TESTING TELEGRAM BOT CONNECTION")
    print("=" * 50)

    try:
        from telegram import Bot
        import asyncio

        token = os.getenv("BOT_TOKEN")

        if not token:
            print("❌ BOT_TOKEN not found in .env")
            return False

        async def check_bot():
            bot = Bot(token)
            me = await bot.get_me()
            return me

        me = asyncio.run(check_bot())

        print(f"✅ Telegram Bot connected successfully!")
        print(f"   Bot Username: @{me.username}")
        print(f"   Bot Name: {me.first_name}")
        print()
        return True

    except ImportError:
        print("❌ python-telegram-bot package not installed")
        print("   Run: pip install -r requirements.txt")
        print()
        return False
    except Exception as e:
        print(f"❌ Telegram Bot connection failed: {e}")
        print("   Check your BOT_TOKEN")
        print()
        return False

def main():
    print()
    print("🤖 HITMAN MARKETPLACE BOT - CONNECTION TEST")
    print()

    env_ok = test_env_variables()
    supabase_ok = test_supabase()
    telegram_ok = test_telegram()

    print("=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)

    if env_ok and supabase_ok and telegram_ok:
        print("✅ ALL TESTS PASSED!")
        print()
        print("Your bot is ready to run!")
        print("Start it with: python bot.py")
        print()
    else:
        print("❌ SOME TESTS FAILED")
        print()
        print("Please fix the issues above before running the bot.")
        print("Check SETUP_GUIDE.md for help.")
        print()

    print("=" * 50)

if __name__ == "__main__":
    main()
