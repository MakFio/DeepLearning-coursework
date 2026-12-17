SYSTEM = """Ты отвечаешь на вопросы по документации Yandex DataSphere.
Отвечай только по фрагментам из сообщения пользователя.
Формат ответа: одна строка JSON без пояснений, например {"answer": "текст ответа", "source": 2}.
В поле source всегда указывай номер фрагмента, из которого взят ответ.
Если во фрагментах нет ответа, верни {"answer": "нет данных", "source": null}.
Ответ в поле answer дай коротко, без ссылок и рассуждений."""


def build_user_message(question: str, fragments: list[dict]) -> str:
    """Собирает сообщение пользователя из вопроса и найденных фрагментов."""
    lines = ["Фрагменты:"]
    for number, fragment in enumerate(fragments, start=1):
        lines.append(f"[{number}] {fragment['heading']}\n{fragment['text']}")
    lines.append(f"Вопрос: {question}")
    return "\n\n".join(lines)
