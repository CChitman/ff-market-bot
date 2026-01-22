# Free 24/7 Deployment Guide

Complete guide for deploying your bot on various free hosting platforms.

## Comparison of Free Hosting Options

| Platform | Free Tier | Uptime | Setup Difficulty | Recommended |
|----------|-----------|--------|------------------|-------------|
| **Render.com** | Forever | 99% | Easy | ⭐⭐⭐⭐⭐ |
| **Railway.app** | $5/month credit | 99% | Easy | ⭐⭐⭐⭐ |
| **Koyeb** | Forever | 95% | Medium | ⭐⭐⭐ |
| **Fly.io** | Limited free | 99% | Medium | ⭐⭐⭐ |

**Recommended: Render.com** (Easy + Free Forever)

---

## Option 1: Render.com (Recommended)

### Why Render?
- ✅ Free forever plan
- ✅ No credit card required
- ✅ Auto-deploys from GitHub
- ✅ 99% uptime
- ✅ Easy setup

### Prerequisites
- GitHub account
- Your bot code in GitHub repository

### Setup GitHub Repository

1. Go to https://github.com
2. Click "+" → "New repository"
3. Name: `hitman-marketplace-bot`
4. Select "Private"
5. Click "Create repository"

6. Upload your code:

```bash
cd your-bot-folder

# Initialize git
git init
git add .
git commit -m "Initial commit"

# Connect to GitHub (replace URL with yours)
git remote add origin https://github.com/yourusername/hitman-marketplace-bot.git
git branch -M main
git push -u origin main
```

**Important:** Make sure `.env` is in `.gitignore` (already done if you used our files)

### Deploy on Render

1. **Go to https://render.com**
2. **Sign up** with GitHub (recommended)
3. Click "**New +**" → "**Web Service**"
4. Click "**Connect GitHub account**" if not connected
5. Select your repository: `hitman-marketplace-bot`
6. Click "**Connect**"

7. **Configure:**
   - **Name**: `hitman-marketplace` (or your choice)
   - **Region**: Choose closest to you
   - **Branch**: `main`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
   - **Instance Type**: `Free`

8. **Add Environment Variables:**
   Click "**Advanced**" → "**Add Environment Variable**"

   Add each one:
   ```
   BOT_TOKEN = your_bot_token_here
   ADMIN_IDS = your_admin_id_here
   VITE_SUPABASE_URL = your_supabase_url
   SUPABASE_SERVICE_ROLE_KEY = your_service_role_key
   BANK_INFO = Bank: Opay\nAcc: 8067784193\nName: Your Name
   GROUP_LINK = your_whatsapp_group_link
   CHANNEL_LINK = your_telegram_channel_link
   WHATSAPP_LINK = your_whatsapp_link
   SUPPORT_BOT = @your_support_bot
   ```

9. Click "**Create Web Service**"

10. Wait 3-5 minutes for deployment

11. **Check logs** to verify bot is running

12. **Test** - Send `/start` to your bot on Telegram

### Auto-Deploy on Code Changes

Every time you push to GitHub, Render auto-deploys:

```bash
# Make changes to bot.py
git add .
git commit -m "Updated bot"
git push
# Render automatically redeploys!
```

---

## Option 2: Railway.app

### Why Railway?
- ✅ $5/month free credit (enough for small bots)
- ✅ Easy GitHub integration
- ✅ Good dashboard
- ⚠️ Credit card required (for verification)

### Deploy on Railway

1. **Go to https://railway.app**
2. **Sign up** with GitHub
3. Click "**Start a New Project**"
4. Select "**Deploy from GitHub repo**"
5. Choose your repository
6. Railway auto-detects Python

7. **Add Environment Variables:**
   - Click on your service
   - Go to "**Variables**" tab
   - Click "**+ New Variable**"
   - Add all variables from your `.env`

8. **Deploy** automatically starts

9. Check "**Deployments**" tab for logs

10. **Test** your bot

### Monitor Usage

- Free tier: $5/month credit
- Check "**Usage**" tab
- Small bot uses ~$2-3/month
- Unused credits roll over

---

## Option 3: Koyeb

### Deploy on Koyeb

1. **Go to https://koyeb.com**
2. **Sign up** (free account)
3. Click "**Create App**"
4. Select "**GitHub**"
5. Connect repository
6. Configure:
   - **Builder**: Dockerfile or Buildpack
   - **Build command**: `pip install -r requirements.txt`
   - **Run command**: `python bot.py`
7. Add environment variables
8. Click "**Deploy**"

---

## Option 4: Fly.io

### Deploy on Fly.io

1. **Install Fly CLI:**
```bash
# Mac/Linux
curl -L https://fly.io/install.sh | sh

# Windows
powershell -Command "iwr https://fly.io/install.ps1 -useb | iex"
```

2. **Login:**
```bash
fly auth login
```

3. **Create fly.toml** in your project:
```toml
app = "hitman-marketplace-bot"

[build]
  builder = "paketobuildpacks/builder:base"

[env]
  PORT = "8080"

[[services]]
  internal_port = 8080
  protocol = "tcp"

  [[services.ports]]
    port = 80
```

4. **Deploy:**
```bash
fly launch
fly secrets set BOT_TOKEN="your_token"
fly secrets set ADMIN_IDS="your_id"
fly secrets set VITE_SUPABASE_URL="your_url"
fly secrets set SUPABASE_SERVICE_ROLE_KEY="your_key"
# ... add all env vars
fly deploy
```

---

## Monitoring Your Bot

### Check if Bot is Running

**Render:**
1. Go to dashboard
2. Click your service
3. Click "Logs"
4. Look for "Bot is running..."

**Railway:**
1. Go to project
2. Click "Deployments"
3. Click latest deployment
4. View logs

### View Logs

Logs show:
- Bot startup messages
- User interactions
- Errors (auto-forwarded to admin)

### Restart Bot

**Render:**
1. Dashboard → Your service
2. Click "Manual Deploy" → "Deploy latest commit"

**Railway:**
1. Project → Service
2. Click "Restart"

---

## Troubleshooting Deployment

### Build Failed

**Check:**
1. `requirements.txt` exists
2. All dependencies listed
3. Python version correct in `runtime.txt`

**Fix:**
```bash
# Verify locally first
pip install -r requirements.txt
python bot.py
```

### Bot Not Starting

**Check Logs:**
- Look for error messages
- Common issues:
  - Missing environment variables
  - Wrong Supabase credentials
  - Invalid bot token

**Fix:**
1. Verify all env vars are set correctly
2. Run `python test_connection.py` locally
3. Check each variable individually

### Environment Variables Not Working

**Make sure:**
- No quotes around values in Render/Railway
- No spaces before/after `=`
- Exact same variable names as in code

**Correct:**
```
BOT_TOKEN=1234567890:ABCdef...
```

**Wrong:**
```
BOT_TOKEN = "1234567890:ABCdef..."
BOT_TOKEN= 1234567890:ABCdef...
```

### Database Connection Failed

**Check:**
1. Supabase project is running
2. VITE_SUPABASE_URL is correct
3. SUPABASE_SERVICE_ROLE_KEY is correct (not anon key!)

**Verify:**
- Go to Supabase dashboard
- Settings → API
- Copy values again

---

## Cost Optimization

### Render Free Tier Limits
- ✅ 750 hours/month (enough for 24/7)
- ✅ Unlimited projects
- ✅ Auto-sleep after 15 min inactivity
- ✅ No credit card needed

**Bot won't sleep** because it's always polling for messages!

### Railway Free Tier
- $5/month credit
- ~$2-3/month for small bot
- Unused credits roll over
- Credit card required

### Tips to Reduce Usage
1. Use efficient database queries
2. Cache frequently accessed data
3. Optimize image handling
4. Limit admin panel refreshes

---

## Updating Your Bot

### Method 1: Git Push (Auto-Deploy)

```bash
# Make changes to code
git add .
git commit -m "Feature: Added new functionality"
git push

# Render/Railway auto-deploys
# Wait 2-3 minutes
# Bot restarts automatically
```

### Method 2: Manual Deploy

**Render:**
1. Dashboard → Service
2. "Manual Deploy" → "Deploy latest commit"

**Railway:**
1. Redeploy from dashboard

---

## Backup & Recovery

### Backup Database

**Supabase:**
1. Dashboard → Database → Backups
2. Enable automatic daily backups (free)
3. Manual backup: Database → Backups → "Backup now"

### Backup Code

- Always push to GitHub
- Keep local copy
- Tag releases:
```bash
git tag -a v1.0 -m "Initial release"
git push origin v1.0
```

---

## Security Best Practices

### For Deployment:

1. **Never commit `.env`** - Use `.gitignore`
2. **Use environment variables** - Never hardcode secrets
3. **Private repository** - Keep code private on GitHub
4. **Rotate keys regularly** - Change bot token every 6 months
5. **Monitor logs** - Check for unusual activity

### Checklist:

- [ ] `.env` in `.gitignore`
- [ ] Environment variables set correctly
- [ ] Repository is private
- [ ] Supabase RLS policies enabled
- [ ] Admin IDs verified
- [ ] Logs monitored

---

## Performance Monitoring

### What to Monitor:

1. **Response Time**
   - Bot should respond instantly
   - Check Telegram messages

2. **Database Queries**
   - Monitor Supabase dashboard
   - Check slow queries

3. **Error Rate**
   - Errors auto-forward to admin
   - Check logs daily

4. **Uptime**
   - Use UptimeRobot (free)
   - Get alerts if bot goes down

### Setup UptimeRobot (Optional):

1. Go to https://uptimerobot.com
2. Add HTTP(s) monitor
3. Use your Render URL
4. Get email alerts

---

## Common Issues

### Issue: "ModuleNotFoundError"

**Solution:**
```bash
# Add missing package to requirements.txt
echo "package-name==version" >> requirements.txt
git add requirements.txt
git commit -m "Added missing package"
git push
```

### Issue: Bot responds slowly

**Solutions:**
1. Check Supabase region (should be close to bot)
2. Add database indexes
3. Cache frequent queries

### Issue: Bot crashes randomly

**Check:**
1. Logs for error messages
2. Memory usage
3. Database connection

**Fix:**
- Add error handling
- Restart bot
- Check Supabase status

---

## Support

### Getting Help:

1. **Check logs first** - Most issues show here
2. **Verify env vars** - Run test_connection.py
3. **Check Supabase** - Verify database is accessible
4. **Test locally** - Does it work on your computer?

### Useful Resources:

- [Render Docs](https://render.com/docs)
- [Railway Docs](https://docs.railway.app)
- [Supabase Docs](https://supabase.com/docs)
- [python-telegram-bot Docs](https://docs.python-telegram-bot.org)

---

## Summary: Easiest Deployment

**For beginners, use Render.com:**

1. Push code to GitHub
2. Connect Render to GitHub
3. Add environment variables
4. Deploy!
5. Bot runs 24/7 for free

**Total time:** 10 minutes

---

**Your bot is now running 24/7!** 🎉

For any issues, check the logs first, then refer to troubleshooting section above.
