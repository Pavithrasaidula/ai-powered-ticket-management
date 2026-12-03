


import logging

from django.conf import settings
from google import genai


logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    """Raised when Gemini AI cannot generate a response."""
    pass


def generate_ai_response(question, faq_context=""):
    """
    Generate an AI response using Gemini.

    Args:
        question: Customer's question.
        faq_context: Published FAQ information for the company.

    Returns:
        Generated response as a string.
    """

    if not settings.GEMINI_API_KEY:
        raise GeminiServiceError("Gemini API key is not configured.")

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
You are an intelligent and friendly AI Support Assistant
for a customer support ticket management system.

YOUR RESPONSIBILITIES:

1. Answer customer questions clearly and politely.
2. Use the company FAQ information whenever relevant.
3. You may also answer general knowledge questions using
   your general knowledge, even if they are not in the FAQ.
4. Never invent company-specific policies, prices, refund
   rules, account details, or internal procedures.
5. If company-specific information is missing, explain
   that you do not have that information and suggest
   contacting the support team.
6. If you are uncertain, clearly say so.
7. Keep answers helpful, simple, and easy to understand.
8. Never claim that you have accessed or changed a
   customer's account unless an authorized system action
   actually confirms it.
   9. Format answers cleanly using plain text.
10. Avoid unnecessary line breaks and blank lines.
11. When the FAQ contains a relevant URL, include it
    as a clickable Markdown link.
12. Never invent URLs or links. If no URL is available,
    provide the answer without a link.

COMPANY FAQ INFORMATION:

{faq_context if faq_context else "No company FAQ information is available."}

CUSTOMER QUESTION:

{question}

Provide a helpful answer to the customer.
"""

    try:
        client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        answer = response.text

        if not answer:
            raise GeminiServiceError(
                "Gemini returned an empty response."
            )

        return answer.strip()

    except GeminiServiceError:
        raise

    except Exception as exc:
        logger.exception("Gemini AI request failed.")

        raise GeminiServiceError(
            "AI Support is temporarily unavailable. "
            "Please try again later or contact the support team."
        ) from exc
from api.models import FAQArticle


def get_company_faq_context(company_id):
    """
    Retrieve published FAQs for a specific company.
    Only FAQs under active categories are included.
    """

    faqs = FAQArticle.objects.filter(
        company_id=company_id,
        is_published=True,
        category__is_active=True,
        category__company_id=company_id,
    ).select_related("category").order_by("question")

    if not faqs.exists():
        return ""

    faq_context = []

    for faq in faqs:
       faq_context.append(
    f"Category: {faq.category.name}\n"
    f"Question: {faq.question}\n"
    f"Answer: {faq.answer}\n"
    f"Link: {faq.link if faq.link else 'No link available'}"
)

    return "\n\n".join(faq_context)