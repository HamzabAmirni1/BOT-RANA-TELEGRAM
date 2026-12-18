# 🤖 Virtual Numbers Telegram Bot (Bot Bay3 Ar9am Wahmiya)

A complete, button-driven (Inline Keyboards) Telegram bot for selling temporary virtual numbers for OTP/SMS verification (WhatsApp, Telegram, Google, Facebook, Instagram, TikTok, OpenAI, Discord, etc.).

Supports **Arabic (`ar`)**, **English (`en`)**, and **French (`fr`)** with instant language switching via buttons.

---

## ✨ Features

- **100% Inline Buttons UX**: Clean interactive menus for Services, Countries (with live prices & stock), Order tracking, Wallet, Language, and Admin Panel.
- **Multi-Provider SMS Engine**:
  - `demo` — Built-in test mode (generates virtual numbers & delivers a simulated OTP code after ~6 seconds, no API key needed!).
  - `5sim` — Live integration with [5sim.net](https://5sim.net) API.
  - `sms_activate` — Live integration with [SMS-Activate](https://sms-activate.io) and compatible APIs (`SMS_API_BASE_URL`).
- **Automatic OTP Polling & Auto-Refund**: Automatically sends the SMS code as soon as it arrives; cancels & refunds 100% if the user cancels before SMS arrival or on timeout.
- **Wallet & Manual Deposit Approval**: Users submit deposit amount + receipt photo/reference -> Admins receive instant notifications with **Approve & Credit** / **Reject** buttons.
- **Admin Panel (`/admin`)**: Bot stats, provider API balance, add/deduct user balance, pending deposits, and broadcast messages.
- **Cloud-Ready Health Server**: Includes a built-in HTTP server (`/` & `/health` on `$PORT`) for free PaaS hosting.

---

## 🚀 Quick Start (Local)

1. **Clone & install dependencies**:
   ```bash
   git clone https://github.com/HamzabAmirni1/BOT-RANA-TELEGRAM.git
   cd BOT-RANA-TELEGRAM
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and fill in:
   - `BOT_TOKEN` from [@BotFather](https://t.me/BotFather)
   - `ADMIN_IDS` from [@userinfobot](https://t.me/userinfobot)
   - `SMS_PROVIDER` (`demo`, `5sim`, or `sms_activate`) and `SMS_API_KEY`

3. **Run the bot**:
   ```bash
   python main.py
   ```

---

## ☁️ Free Hosting Options (Servers Free)

Because this bot includes a built-in HTTP health server (`bot/web.py`), you can deploy it on free platforms:

1. **Koyeb (Free Tier - Recommended for Docker/Python)**:
   - Connect your GitHub repo (`BOT-RANA-TELEGRAM`).
   - Select **Docker** or **Python** buildpack (`python main.py`), add your env vars (`BOT_TOKEN`, `ADMIN_IDS`, `SMS_PROVIDER`, `SMS_API_KEY`), and deploy.
2. **Render (Free Web Service + UptimeRobot)**:
   - Includes `render.yaml` ready to import!
   - Free Web Services sleep after 15 min of no HTTP traffic — create a free monitor on **UptimeRobot** or **Cron-job.org** pinging `https://your-app.onrender.com/health` every 5 minutes to keep it awake 24/7.
3. **Oracle Cloud Always Free (24/7 VPS - Best for SQLite persistence)**:
   - Free Ampere ARM VM (up to 4 OCPUs / 24 GB RAM) — runs 24/7 with zero sleep and keeps `bot_data.db` permanently on disk.
4. **PythonAnywhere / Back4App Containers / Hugging Face Spaces (Docker)**:
   - All support free containerized or Python hosting.
   *(Note: On ephemeral filesystems like Render/Koyeb free tier, SQLite resets on redeploy unless you attach persistent storage or migrate `Database` to PostgreSQL/Turso).*

---

## 🧪 Run Tests

```bash
python -m unittest discover -s tests -v
```
