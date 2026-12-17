import json

VERIFY_SYSTEM = """Ты проверяешь, подтверждает ли фрагмент документации ответ на вопрос.
Считай ответ подтверждённым, если во фрагменте есть сведения, из которых следует ответ.
Отклоняй ответ, если фрагмент не содержит таких сведений или противоречит ответу.
Формат ответа: одна строка JSON без пояснений, например {"supported": true, "reason": "фрагмент содержит нужную конфигурацию"}.
Поле reason заполняй коротко и на русском."""


def build_verify_message(question: str, answer: str, fragment: dict) -> str:
    """Собирает сообщение из вопроса, ответа и процитированного фрагмента."""
    return (
        f"Вопрос: {question}\n\n"
        f"Ответ: {answer}\n\n"
        f"Фрагмент:\n{fragment['heading']}\n{fragment['text']}"
    )


def check(llm, question: str, answer: str, fragment: dict) -> dict:
    """Проверяет ответ по одному фрагменту и выносит вердикт по полю supported."""
    reply = llm.chat(VERIFY_SYSTEM, build_verify_message(question, answer, fragment))
    try:
        parsed = json.loads(reply["message"]["content"])
    except json.JSONDecodeError:
        parsed = {}
    supported = str(parsed.get("supported", "")).lower() == "true"
    return {
        "status": "confirmed" if supported else "rejected",
        "reason": str(parsed.get("reason", "")),
        "prompt_tokens": reply.get("prompt_eval_count", 0),
        "completion_tokens": reply.get("eval_count", 0),
    }
