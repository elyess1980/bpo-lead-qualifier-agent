import json
import logging
from pathlib import Path
from typing import Optional

from groq import Groq

from src.config import settings
from src.scheduler import suggest_callback
from src.schemas import LeadInput, QualificationResult

logger = logging.getLogger(__name__)
PROMPT_PATH = Path("prompts/library/qualifier_v1.txt")


def _load_system_prompt(path: Path = PROMPT_PATH) -> str:
    return path.read_text(encoding="utf-8")


def _extract_json(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    return json.loads(text)


def qualify_lead(
    lead: LeadInput,
    client: Optional[Groq] = None,
    primary_model: Optional[str] = None,
    fallback_model: Optional[str] = None,
) -> QualificationResult:
    """Qualify a lead using Groq LLM with automatic fallback and Pydantic validation."""
    groq_client = client or Groq(api_key=settings.groq_api_key)
    models = [
        primary_model or settings.llm_model,
        fallback_model or settings.llm_fallback_model,
    ]
    system_prompt = _load_system_prompt()
    user_payload = json.dumps(lead.model_dump(), ensure_ascii=False)

    last_error: Optional[Exception] = None
    for model in models:
        try:
            response = groq_client.chat.completions.create(
                model=model,
                temperature=0,
                max_tokens=400,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            data = _extract_json(content)
            result = QualificationResult(
                tier=data["tier"],
                interest=data["interest"],
                budget=data["budget"],
                timing=data["timing"],
                reason=data["reason"],
                model_used=model,
            )
            result.suggested_callback = suggest_callback(result.tier)
            return result
        except Exception as exc:
            logger.warning("Model %s failed for lead %s: %s", model, lead.lead_id, exc)
            last_error = exc

    raise RuntimeError(f"All models failed for lead {lead.lead_id}: {last_error}")