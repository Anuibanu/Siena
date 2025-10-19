# Telegram Trading Signals Bot

## Overview
This is a Telegram bot that provides trading signals to users. The bot is called "Sianana Signal Bot" and offers a credit-based system where users can receive trading signals for cryptocurrency trading.

## Project Structure
- `bot.py` - Main bot application with all handlers and logic
- `requirements.txt` - Python dependencies
- `bot.db` - SQLite database (created automatically)
- `Procfile` - Original deployment configuration (for Heroku)

## Tech Stack
- **Language**: Python 3.11
- **Framework**: python-telegram-bot v21.6 (with job-queue support)
- **Database**: SQLite with aiosqlite
- **Async**: asyncio-based architecture

## Features
- **Credit System**: 
  - Free trial signal for new users
  - Paid credits (via packages)
  - Free credits (earned from losses)
  - Points system (redeemable for signals)
  
- **Signal Delivery**:
  - Manual signal requests
  - Auto-receive mode (toggle on/off)
  - Signal tracking with unique UIDs
  - Win/Loss verdicts from managers
  
- **NPC System**: 
  - Simulated 25 NPC users for leaderboard activity
  - Automatic point fluctuations every 5 minutes
  
- **Payment System**:
  - CryptoBot integration for USDT payments
  - Automatic invoice generation
  - Real-time payment verification (every 30 seconds)
  - Auto-credit granting upon payment confirmation
  - Payment notifications to users
  
- **Multi-language**: Russian and English support
- **Manager Functions**: Admin commands for granting credits and judging signals
- **Leaderboard**: Top-7 and Top-20 rankings by points

## Configuration

### Environment Variables
- `BOT_TOKEN` - Telegram Bot API token (required, stored in Replit Secrets)
- `CRYPTOBOT_API_TOKEN` - CryptoBot API token for payment processing (required for payments, stored in Replit Secrets)
- `CRYPTOBOT_TESTNET` - Set to "true" to use testnet, "false" for mainnet (optional, default: "false")
- `DB_PATH` - Database file path (default: "bot.db")

### Admin Configuration
Admin IDs are configured in `bot.py`:
```python
ADMIN_IDS = {8369996046}
```

### Pricing
Configured in `bot.py`:
- 1 signal: $1.99
- 5 signals (−25%): $7.49
- 7 signals (−30%): $9.79
- 10 signals (−45%): $10.99

## Recent Changes
- **2025-10-19 - CryptoBot Payment Integration**: 
  - Integrated CryptoBot API for cryptocurrency payments in USDT
  - Added aiocryptopay library (v0.4.8) for async payment processing
  - Configured CRYPTOBOT_API_TOKEN secret (supports mainnet and testnet)
  - Shop buttons now generate real payment invoices when clicked
  - Created new `invoices` database table to track payment status
  - Implemented automatic credit granting when payments are confirmed
  - Added background job that checks for paid invoices every 30 seconds
  - Users receive automatic notification when payment is received
  - Payment flow: User clicks buy → Receives CryptoBot payment link → Pays → Credits auto-added
  - Supports all 4 package options (1, 5, 7, 10 signals)
  - Fixed session leak: Using single shared AioCryptoPay client instance (initialized once, reused everywhere, properly closed on shutdown)
  
- **2025-10-19 - Replit Environment Setup**: 
  - Successfully imported from GitHub and configured for Replit environment
  - Installed Python 3.11 module with pip package manager
  - Installed all required dependencies from requirements.txt:
    - python-telegram-bot[job-queue]==21.6
    - aiosqlite==0.20.0
    - aiocryptopay==0.4.8
    - telegram (legacy package)
  - Configured BOT_TOKEN secret in Replit Secrets
  - Created comprehensive .gitignore file (excludes __pycache__, venv, *.db files, IDE files, etc.)
  - Configured workflow "Bot" to run `python bot.py` with console output
  - Bot successfully started and running
  - Database initialized automatically (bot.db created)
  - NPC users created and background jobs started
  - All imports verified and working correctly

- **Previous Changes (from original repo)**:
  - Implemented `/name` command for users to set custom display names
  - Multi-language support (Russian and English)
  - Credit system with trial, free, and paid signals
  - NPC leaderboard system with 25 simulated users
  - Auto-receive toggle feature
  - Monthly free signal claim feature
  - Manager commands for credit and point management

## Database Schema

### Tables
1. **users** - User accounts and credits
   - user_id, lang, paid_credits, free_credits, trial_free, points
   - is_frozen, is_npc, nickname, auto_receive

2. **deliveries** - Signal delivery records
   - id, user_id, uid, symbol, side, entry_low, entry_high, sl, tp1
   - note, sent_ts, status, source, message_id, chat_id

3. **waits** - User signal request queue
   - id, user_id, created_ts, reserved_source

4. **invoices** - Payment invoice tracking
   - invoice_id, user_id, quantity, amount, status, created_ts

## Bot Commands

### User Commands
- `/start` - Initialize bot and show main menu
- `/lang [ru|en]` - Change language
- `/name [Your Name]` - Set your display name (max 30 characters)
- `/me` - Show balance
- `/shop` - View signal packages
- `/signal` - Request a signal
- `/redeem` - Redeem 20 points for 1 signal
- `/top7` - View top 7 leaderboard
- `/top25` - View top 25 leaderboard

### Manager Commands
- `/grant <user_id> <amount>` - Grant free credits
- `/grande <user_id> <amount>` - Grant paid credits
- `/grantpaid <user_id> <amount>` - Grant paid credits (alias)
- `/points <user_id> <amount>` - Grant points

## Running the Bot
The bot runs automatically via the configured workflow. It uses:
```bash
python bot.py
```

The bot will:
1. Initialize the database
2. Create NPC users
3. Start background jobs (NPC tick, wait expiry)
4. Listen for Telegram updates

## User Preferences
None set yet.

## Notes
- The bot is a console application (no web frontend)
- Payment integration is mentioned in comments but not implemented
- Dispute system allows users to request manual review of signals
- Wait queue expires old requests after a timeout period
