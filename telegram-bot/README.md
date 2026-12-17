# GameXOS Assistant

English-only Telegram bot for @gamexos. Commands: /start, /download, /devices, /updates, /status, /report, /help.

1. Create a bot with @BotFather. Keep its token private.
2. Add the bot as a channel administrator at @gamexos with Post Messages permission only.
3. On a trusted always-on Python 3.10+ host, set TELEGRAM_BOT_TOKEN as a private environment secret. Optionally set TELEGRAM_CHANNEL=@gamexos and BOT_STATE to a persistent file path.
4. Start `python3 telegram-bot/bot.py`. No dependencies. Run exactly one instance. Use a persistent volume for bot-state.json.
5. Open the bot's private chat and send /start.

The initial run records the current matching release without posting old announcements. Later checks every five minutes announce newly published matching manager/system pairs. Only private chat commands are processed. Do not commit tokens, state files or personal information. This branch is source only; it does not deploy a live bot. An always-on host is required. GitHub Actions alone is not a permanent polling host.
