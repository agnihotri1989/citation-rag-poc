import re
from dotenv import load_dotenv
from google import genai
from google.genai import types

from schemas import GroundedAnswer, PolicyChunk, VerificationReport

load_dotenv()

LLM_MODEL = "gemini-3.5-flash-lite"
_client = genai.Client()


def _normalize(text: str) -> str:
    """Extra spaces aur uppercase hata kar clean substring match karta hai."""
    return re.sub(r"\s+", " ", text).strip().lower()


def generate_grounded_answer(question: str, chunks: list[PolicyChunk]) -> GroundedAnswer:
    """
    Sirf retrieved chunks ke basis par strict JSON mein cited answer banata hai.
    Agar chunks mein jawab nahi hai, toh LLM ko safely refuse karna hoga.
    """
    context_blocks = "\n\n".join(
        f"[{c.source_id}] (File: {c.doc_name}, Page {c.page_number})\n{c.text}"
        for c in chunks
    )

    prompt = (
        "Tum ek strict Compliance & Policy AI Assistant ho.\n"
        "Rules:\n"
        "1. Sirf neeche diye gaye SOURCES ka use karke jawab do. Bahar ki koi knowledge mat use karo.\n"
        "2. Har claim ke saath exact `source_id` (jaise 'SRC-1') aur us source se copied "
        "exact `supporting_quote` (verbatim substring) dena zaroori hai.\n"
        "3. Agar user ke sawal ka jawab sources mein nahi hai, toh `is_answerable=False` set karo, "
        "`claims=[]` rakho, aur `refusal_reason` likho.\n\n"
        f"SOURCES:\n{context_blocks}\n\n"
        f"USER QUESTION: {question}"
    )

    response = _client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GroundedAnswer,
            temperature=0.0,
        ),
    )
    return GroundedAnswer.model_validate_json(response.text)


def verify_citations(answer: GroundedAnswer, chunks: list[PolicyChunk]) -> VerificationReport:
    """
    Deterministic Citation Verifier (Court Clerk):
    Har claim ke source_id aur supporting_quote ko actual Qdrant chunks se cross-check karta hai.
    """
    chunk_map = {chunk.source_id: chunk for chunk in chunks}
    verified_count = 0
    failures: list[str] = []

    for idx, claim in enumerate(answer.claims, start=1):
        source = chunk_map.get(claim.source_id)

        # Check 1: Kya cited source_id sach mein retrieve hua tha?
        if source is None:
            failures.append(f"Claim #{idx}: Fake source_id '{claim.source_id}' cited!")
            continue

        # Check 2: Kya supporting_quote sach mein us source chunk mein likha hai?
        if not claim.supporting_quote or _normalize(claim.supporting_quote) not in _normalize(source.text):
            failures.append(
                f"Claim #{idx}: Quote '{claim.supporting_quote}' not found inside {claim.source_id}!"
            )
            continue

        verified_count += 1

    return VerificationReport(
        total_claims=len(answer.claims),
        verified_claims=verified_count,
        failed_reasons=failures,
    )