---
title: RANA Virtual Numbers Bot
emoji: 📱
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# 🤖 RANA — Virtual Numbers Telegram Bot & Web Control Panel

A complete, button-driven (Inline Keyboards) Telegram bot for selling temporary virtual numbers for OTP/SMS verification (WhatsApp, Telegram, Google, Facebook, Instagram, TikTok, OpenAI, Discord, etc.) — **plus a built-in Web Admin Control Panel** to control everything from your browser!

Supports **Arabic (`ar`)**, **English (`en`)**, and **French (`fr`)** with instant language switching.

---

## ✨ Features

- **🌐 Full Web Admin Control Panel (`/`)**:
  - Change **Store Name (`RANA`)**, **Bot Token**, **Admin IDs**, **Support Username**, **Currency**, and **Welcome / Disclaimer texts** live from the browser.
  - Switch SMS providers (`demo` / `5sim` / `sms_activate`), update API keys, and set profit margin `%`.
  - **Services Manager**: Rename services, change emojis, set fixed price overrides, enable/disable services, or add brand-new custom services.
  - **Users / Deposits / Orders**: Search users, add/deduct balance, ban/unban, approve/reject deposit requests, inspect OTP orders, toggle maintenance mode, and send broadcasts.
- **100% Inline Buttons UX**: Clean interactive menus for Services, Countries, Purchase Confirmation + Disclaimer, Order tracking, Wallet, Language, and Admin Panel.
- **Automatic OTP Polling & Auto-Refund**: Delivers the SMS code automatically; cancels & refunds 100% if cancelled before SMS arrival or on timeout.

---

## 🚀 Quick Start (Local)

1. **Install dependencies**:
   ```bash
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
   Set `BOT_TOKEN` & `ADMIN_IDS` (or leave `BOT_TOKEN` empty and configure it directly from the Web Dashboard on `http://localhost:7860`).

3. **Run**:
   ```bash
   python main.py
   ```

---

## 🧪 Run Tests

```bash
python -m unittest discover -s tests -v
```
