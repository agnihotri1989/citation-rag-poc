from pydantic import BaseModel, Field


# Ye woh raw document piece hai jo Qdrant Cloud mein store hota hai.
class PolicyChunk(BaseModel):
    """Qdrant Cloud mein store hone wala traceable document chunk."""
    source_id: str          # e.g., "SRC-1", "SRC-2"
    doc_name: str           # e.g., "upi_policy_2026.pdf"
    page_number: int
    #  text asli content hain jiske against baad mein quote verify hota hai
    text: str


class CitedClaim(BaseModel):
    """Answer ka har ek fact apna proof saath lekar chalega."""
    statement: str = Field(
        description="User ke sawal ka ek clear fact ya sentence"
    )
    source_id: str = Field(
        description="Exact source ID jahan se ye fact liya gaya, jaise 'SRC-1'"
    )
    # isme exact policy ki ek copy aayegi , yahan python verify karega ki qoute sach mein us chunk mein maijood hain ya nahi
    supporting_quote: str = Field(
        description="Source chunk se exact verbatim substring (bina badle copy kiya hua quote)"
    )

class GroundedAnswer(BaseModel):
    """LLM ka strict JSON output format."""
    is_answerable: bool = Field(
        description="True agar provided sources mein clear jawab hai, warna False"
    )
    claims: list[CitedClaim] = Field(
        default_factory=list,
        description="Proven claims ki list. Agar is_answerable False ho toh empty list [] rakhein."
    )
    refusal_reason: str | None = Field(
        default=None,
        description="Agar is_answerable False ho, toh 1 line mein batayein ki kya missing hai"
    )


class VerificationReport(BaseModel):
    """Python Verifier (Court Clerk) ka final audit result."""
    total_claims: int
    verified_claims: int
    failed_reasons: list[str] = Field(default_factory=list)

    @property
    def all_verified(self) -> bool:
        return self.total_claims == self.verified_claims and len(self.failed_reasons) == 0



# GroundedAnswer- ye schema LLM ko batata hain ki output sirf isi format mein dena hain
# is_answerable ye ek Anti-hallucination escape hatch hain , agar source mein jawab nahi mila , llm ko jooth bolne ke bajay false return karega 
# VerificationReport Verifier ka audit result, total_claims, failed_reasons - kitne claims pass  hue ya kitne fail hue 
# 