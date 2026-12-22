# Learning Record 0002: `grounded_rag.py` (LLM + Verifier)

- **Date:** 2026-12-22
- **Topic:** Generating strict JSON answers and deterministic citation verification
- **Artifact:** `lessons/0002-grounded-rag-verifier.html`

## Key Concepts Covered
- `_normalize()` for case/whitespace-insensitive substring checks
- `generate_grounded_answer()` using `response_schema=GroundedAnswer` and `temperature=0.0`
- `verify_citations()` checking `source_id` existence + verbatim quote match
