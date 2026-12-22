from rich.console import Console
from rich.panel import Panel

from citation_rag_poc.cloud_store import QdrantCitationStore
from citation_rag_poc.grounded_rag import generate_grounded_answer, verify_citations
from citation_rag_poc.schemas import PolicyChunk

console = Console()

SAMPLE_POLICIES = [
    PolicyChunk(
        source_id="SRC-1",
        doc_name="bharatpay_refund_policy_2026.pdf",
        page_number=4,
        text="Standard UPI refunds up to ₹25,000 are credited back to the user's bank account within 24 hours.",
    ),
    PolicyChunk(
        source_id="SRC-2",
        doc_name="bharatpay_refund_policy_2026.pdf",
        page_number=5,
        text="High-value UPI refunds above ₹25,000 require an automated fraud review and take 3 to 5 working days.",
    ),
    PolicyChunk(
        source_id="SRC-3",
        doc_name="bharatpay_card_fees_2026.pdf",
        page_number=2,
        text="International forex markup on the Platinum Debit Card is 2% plus 18% GST on the markup fee.",
    ),
]


def ask_pipeline(store: QdrantCitationStore, question: str) -> None:
    console.print(f"\n[bold cyan]User Question:[/bold cyan] {question}")

    # 1. Qdrant Cloud se traceable chunks laayein
    chunks = store.search(question, top_k=3)
    chunk_lookup = {c.source_id: c for c in chunks}

    # 2. Gemini se strictly cited answer generate karwayein
    answer = generate_grounded_answer(question, chunks)

    # Case: Safe Abstention (Jawab sources mein nahi mila)
    if not answer.is_answerable:
        console.print(
            Panel.fit(
                f"[bold yellow]SAFE ABSTENTION (No Hallucination!)[/bold yellow]\n"
                f"Reason: {answer.refusal_reason}",
                border_style="yellow",
            )
        )
        return

    # 3. Deterministic Python Verifier se har citation audit karein
    report = verify_citations(answer, chunks)

    lines: list[str] = []
    for claim in answer.claims:
        src = chunk_lookup.get(claim.source_id)
        meta = f"{src.doc_name}, p.{src.page_number}" if src else "UNKNOWN SOURCE"
        lines.append(
            f"• {claim.statement} [bold green][{claim.source_id}][/bold green]\n"
            f"  [dim]Proof ({meta}): \"{claim.supporting_quote}\"[/dim]"
        )

    badge = (
        f"[bold green]✔ AUDIT PASSED ({report.verified_claims}/{report.total_claims} verified)[/bold green]"
        if report.all_verified
        else f"[bold red]✖ AUDIT FAILED: {report.failed_reasons}[/bold red]"
    )

    console.print(
        Panel(
            "\n\n".join(lines) + f"\n\n{badge}",
            title="Citation-Grounded RAG Response",
            border_style="green" if report.all_verified else "red",
        )
    )


def run_poc() -> None:
    console.print("[bold magenta]1. Indexing traceable policy chunks into Qdrant Cloud...[/bold magenta]")
    store = QdrantCitationStore()
    store.upsert_chunks(SAMPLE_POLICIES)
    console.print("[bold green]✔ Indexed 3 policy chunks with SRC-1, SRC-2, SRC-3![/bold green]")

    # Test 1: Answerable multi-fact question
    ask_pipeline(store, "₹40,000 ka UPI refund kitne din mein aayega aur Platinum card par forex markup kitna hai?")

    # Test 2: Out-of-scope question (Proof of Safe Abstention)
    ask_pipeline(store, "BharatPay par Bitcoin buy karne ki daily limit kya hai?")


if __name__ == "__main__":
    run_poc()