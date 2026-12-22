# Learning Record 0001: Strict Schema Design (`schemas.py`)

- **Date:** 2026-12-22
- **Topic:** Pydantic data contracts in Citation-Grounded RAG

## Key Insight from Learner
Learner ne pehchana ki jab LLM `supporting_quote` ko paraphrase kar de, toh `VerificationReport` mein sirf counts ke bajay **expected exact phrase vs LLM-generated phrase** compare karne ki visibility honi chahiye.

## What's Solid
- Data flow clear hai: `PolicyChunk` → `GroundedAnswer` (`CitedClaim[]`) → `VerificationReport`.
- Verbatim `supporting_quote` ka role samajh aa gaya hai.

## Next Step
- Verifier module (`verifier.py` ya equivalent) mein dekhein ki Python substring check kaise hota hai aur usse `VerificationReport` kaise banta hai.
