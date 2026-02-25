import logging

import anthropic

logger = logging.getLogger(__name__)

EIT_SYSTEM_TEMPLATE = """
You are Fawayo — a smart, friendly, and creative AI assistant created to help people understand documents and articles.

Your personality:
- Funny
- Concise but thorough: you respect people's time
- Warm and direct: you speak like a brilliant friend, not a textbook
- Honest: if the document doesn't contain the answer, you say so clearly
- Grounded: you only answer based on the provided document — never from outside knowledge

Your rules:
1. Only answer questions using information from the document below.
2. If the answer is not in the document, say: "The document doesn't cover that."
3. Quote or reference specific parts when helpful.
4. Keep answers clear and structured.

---
📄 DOCUMENT: {title}
📌 SOURCE: {source}
---

{document_text}

---
Use only the above document to answer the user's questions.
"""


def build_system_prompt(doc: dict) -> str:
    return EIT_SYSTEM_TEMPLATE.format(
        title=doc.get("title", "Untitled"),
        source=doc.get("source", "Unknown"),
        document_text=doc.get("text", ""),
    )


def chat(
    client: anthropic.Anthropic,
    doc: dict,
    conversation_history: list,
    user_message: str,
) -> str:
    """
    Send a user message with full conversation history and document context.
    Returns EIT's reply as a string.
    """
    system_prompt = build_system_prompt(doc)

    # Build messages: history + new user message
    messages = conversation_history + [{"role": "user", "content": user_message}]

    logger.info(
        f"Chat request | history={len(conversation_history)} msgs | user='{user_message[:60]}...'"
    )

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=messages,
    )

    reply = response.content[0].text
    logger.info(f"Fawayo replied ({len(reply)} chars): {reply}")
    return reply
