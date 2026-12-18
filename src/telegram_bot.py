import asyncio
import csv
import logging
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from src.config import settings
from src.database import (
    filter_unprocessed_leads,
    init_db,
    update_lead_status,
    upsert_lead,
)
from src.qualifier import qualify_lead
from src.reporter import build_daily_report
from src.schemas import LeadInput

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

CSV_PATH = Path("data/sample_leads.csv")
WATCH_INTERVAL_SECONDS = 5


def _is_authorized(update: Update) -> bool:
    allowed = settings.telegram_allowed_chat_id.strip()
    if not allowed:
        return True
    chat_id = str(update.effective_chat.id) if update.effective_chat else ""
    return chat_id == allowed


def _target_chat_id() -> str | None:
    allowed = settings.telegram_allowed_chat_id.strip()
    return allowed or None


async def _send_lead_card(
    bot,
    chat_id: str,
    lead: LeadInput,
    tier: str,
    reason: str,
    model_used: str,
    suggested_callback: str | None,
    status: str,
) -> None:
    text = (
        f"Lead: {lead.full_name} ({lead.company})\n"
        f"Lang: {lead.language.upper()} | Tier: {tier}\n"
        f"Reason: {reason}\n"
        f"Model: {model_used}"
    )

    if status == "PENDING_APPROVAL":
        text += f"\nSuggested callback: {suggested_callback}"
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "Approve", callback_data=f"approve:{lead.lead_id}"
                    ),
                    InlineKeyboardButton(
                        "Cancel", callback_data=f"cancel:{lead.lead_id}"
                    ),
                ]
            ]
        )
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=keyboard)
    else:
        await bot.send_message(chat_id=chat_id, text=text + "\nAction: No callback (FROID).")


async def _process_lead_row(bot, chat_id: str, row: dict[str, str]) -> None:
    lead = LeadInput(**row)
    try:
        res = qualify_lead(lead)
        status = "PENDING_APPROVAL" if res.tier in ("CHAUD", "TIEDE") else "NO_CALLBACK"
        upsert_lead(
            settings.database_path,
            {
                **lead.model_dump(),
                "tier": res.tier,
                "reason": res.reason,
                "model_used": res.model_used,
                "suggested_callback": res.suggested_callback,
                "status": status,
            },
        )
        await _send_lead_card(
            bot=bot,
            chat_id=chat_id,
            lead=lead,
            tier=res.tier,
            reason=res.reason,
            model_used=res.model_used,
            suggested_callback=res.suggested_callback,
            status=status,
        )
    except Exception as exc:
        logger.exception("Error processing lead %s", lead.lead_id)
        upsert_lead(
            settings.database_path,
            {
                **lead.model_dump(),
                "status": "ERROR",
                "reason": str(exc),
            },
        )
        await bot.send_message(chat_id=chat_id, text=f"Error on lead {lead.lead_id}: {exc}")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        return
    await update.message.reply_text(
        "Lead Qualifier Bot ready.\n"
        "Commands:\n"
        "/process - Qualify leads from data/sample_leads.csv\n"
        "/report  - Show daily manager report"
    )


async def cmd_report(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        return
    report = build_daily_report(settings.database_path)
    await update.message.reply_text(report)


async def cmd_process(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        return
    if not CSV_PATH.exists():
        await update.message.reply_text("File data/sample_leads.csv not found.")
        return

    chat_id = str(update.effective_chat.id)
    await update.message.reply_text("Processing leads from sample_leads.csv...")

    with CSV_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            await _process_lead_row(context.bot, chat_id, row)


async def watch_leads_csv(application: Application) -> None:
    chat_id = _target_chat_id()
    if not chat_id:
        logger.warning("CSV watcher disabled: TELEGRAM_ALLOWED_CHAT_ID is not set.")
        return

    last_mtime = CSV_PATH.stat().st_mtime if CSV_PATH.exists() else None

    while True:
        await asyncio.sleep(WATCH_INTERVAL_SECONDS)
        if not CSV_PATH.exists():
            continue

        try:
            current_mtime = CSV_PATH.stat().st_mtime
            if last_mtime is not None and current_mtime == last_mtime:
                continue
            last_mtime = current_mtime

            with CSV_PATH.open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))

            new_rows = filter_unprocessed_leads(settings.database_path, rows)
            if not new_rows:
                continue

            logger.info("Detected %d new lead(s) in %s", len(new_rows), CSV_PATH)
            await application.bot.send_message(
                chat_id=chat_id,
                text=f"New lead(s) detected ({len(new_rows)}). Qualifying automatically...",
            )
            for row in new_rows:
                await _process_lead_row(application.bot, chat_id, row)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Error while watching %s", CSV_PATH)


async def post_init(application: Application) -> None:
    application.bot_data["csv_watcher_task"] = asyncio.create_task(
        watch_leads_csv(application)
    )


async def post_shutdown(application: Application) -> None:
    task = application.bot_data.get("csv_watcher_task")
    if task and not task.done():
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


async def handle_approval(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        return
    query = update.callback_query
    await query.answer()

    action, lead_id = query.data.split(":", 1)
    actor = str(update.effective_user.id if update.effective_user else "unknown")

    if action == "approve":
        new_status = "SCHEDULED"
        label = "APPROVED & SCHEDULED"
    else:
        new_status = "CANCELLED"
        label = "CANCELLED"

    ok = update_lead_status(
        settings.database_path,
        lead_id=lead_id,
        new_status=new_status,
        actor=f"telegram:{actor}",
        details=f"Button clicked: {action}",
    )
    if ok:
        await query.edit_message_text(f"{query.message.text}\n\n[Decision: {label}]")
    else:
        await query.edit_message_text(f"{query.message.text}\n\n[Lead {lead_id} not found]")


def main() -> None:
    if not settings.telegram_bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN is missing in .env")
    init_db(settings.database_path)
    app = (
        ApplicationBuilder()
        .token(settings.telegram_bot_token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("process", cmd_process))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(CallbackQueryHandler(handle_approval))
    logger.info("Starting Telegram bot with CSV watcher...")
    app.run_polling()


if __name__ == "__main__":
    main()