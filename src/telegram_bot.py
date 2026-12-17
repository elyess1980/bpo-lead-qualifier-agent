import csv
import logging
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from src.config import settings
from src.database import init_db, update_lead_status, upsert_lead
from src.qualifier import qualify_lead
from src.reporter import build_daily_report
from src.schemas import LeadInput

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _is_authorized(update: Update) -> bool:
    allowed = settings.telegram_allowed_chat_id.strip()
    if not allowed:
        return True
    chat_id = str(update.effective_chat.id) if update.effective_chat else ""
    return chat_id == allowed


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
    csv_path = Path("data/sample_leads.csv")
    if not csv_path.exists():
        await update.message.reply_text("File data/sample_leads.csv not found.")
        return

    await update.message.reply_text("Processing leads from sample_leads.csv...")

    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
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

                text = (
                    f"Lead: {lead.full_name} ({lead.company})\n"
                    f"Lang: {lead.language.upper()} | Tier: {res.tier}\n"
                    f"Reason: {res.reason}\n"
                    f"Model: {res.model_used}"
                )

                if status == "PENDING_APPROVAL":
                    text += f"\nSuggested callback: {res.suggested_callback}"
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
                    await update.message.reply_text(text, reply_markup=keyboard)
                else:
                    await update.message.reply_text(text + "\nAction: No callback (FROID).")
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
                await update.message.reply_text(f"Error on lead {lead.lead_id}: {exc}")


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
    app = ApplicationBuilder().token(settings.telegram_bot_token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("process", cmd_process))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(CallbackQueryHandler(handle_approval))
    logger.info("Starting Telegram bot...")
    app.run_polling()


if __name__ == "__main__":
    main()