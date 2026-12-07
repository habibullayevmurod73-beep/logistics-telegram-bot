# Logistics Bot — B2B Shipments & Client Settlement Telegram Bot

A Telegram bot for a wholesale packaging company. Managers register shipments step by step,
the bot issues an invoice, keeps every client's balance up to date, reminds about debts and builds
reconciliation statements.

![Bot overview](docs/screenshots/Logistics_1_cover.png)

## Features

- **Shipment workflow** (client → product → price → unit → quantity) with multi-item orders
- **Invoice image** generated and sent to the client chat
- **Payments** and automatic **client balance** calculation
- **Reconciliation statement (akt sverka)** generated as a formatted Excel file
- **Debt report** and **client ranking** rendered as images
- **Debt reminders** and a **daily summary** to the owner (scheduled jobs)
- **Warehouse staff panel**, drivers and settings management
- **Search, export, undo** of the last action, audit log
- **Automatic backups** and a global error handler that alerts the owner

| Debts | Client ranking |
|---|---|
| ![Debts](docs/screenshots/Logistics_2_debts.png) | ![Ranking](docs/screenshots/Logistics_3_ranking.png) |

## Tech stack

Python · aiogram 2 (FSM) · Pillow · openpyxl · JSON storage · asyncio schedulers

## Project structure

```
bot.py        entry point, handler registration, schedulers
config.py     token and owner settings (not in git — see config.example.py)
states.py     FSM states
handlers/     shipment, payment, debt, reports, warehouse, settings, edit, undo ...
keyboards/    reply / inline keyboards
utils/        invoice, akt sverka, debt & ranking images, backups, reminders, data manager
```

## Getting started

```bash
pip install -r requirements.txt
copy config.example.py config.py   # fill in API_TOKEN, OWNER_ID, payment details
python bot.py
```

On Windows you can run `run_bot.bat`.

## Note

All company names and figures in the screenshots are fictional demo data.
