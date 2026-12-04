import hashlib
import io
import json
import re
import time
from typing import Literal

import anthropic
import httpx
import streamlit as st
from bs4 import BeautifulSoup
from ddgs import DDGS
from pydantic import BaseModel, Field
from pypdf import PdfReader

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    )
}

# ==============================================================================
# STRICT PYDANTIC SCHEMAS (Credit-Card-Only Scope + Evaluator-Optimizer Gate)
# ==============================================================================
VerificationTag = Literal[
    "Verified - Primary",
    "Verified - Industry Estimate",
    "DATA GAP - Not Publicly Disclosed",
]


class MetricField(BaseModel):
    value: str = Field(description="Exact figure with unit, or 'DATA GAP'")
    period: str = Field(description="Reporting period, e.g., 'Jun 2026' or 'FY25'")
    source: str = Field(description="Primary source name and URL")
    status: VerificationTag


class NetworkCreditProfile(BaseModel):
    network: Literal["RuPay", "Visa", "Mastercard", "American Express"]
    business_model: Literal["Four-Party Open Loop", "Three-Party Closed Loop / Hybrid"]
    india_credit_cards_issued: MetricField
    global_credit_cards_issued: MetricField
    credit_card_tx_volume: MetricField
    credit_card_tx_value: MetricField
    domestic_acceptance_footprint: MetricField
    international_reach: MetricField
    entry_tier_cards: list[str]
    mass_affluent_cards: list[str]
    super_premium_cards: list[str]
    upi_credit_linkage: str
    tokenization_coft: str
    contactless_nfc: str
    digital_wallet_integrations: str
    bnpl_and_emi_capabilities: str
    ai_capabilities: str


class ReportSummary(BaseModel):
    report_name: str
    key_takeaways: list[str]


class CompetitiveMatrix(BaseModel):
    profiles: list[NetworkCreditProfile]
    report_summaries: list[ReportSummary]


class DataGapItem(BaseModel):
    metric: str
    why_missing: str
    proxy_assumption: str
    formula_or_rationale: str


class AuditVerdict(BaseModel):
    decision: Literal["PASS", "REVISE"]
    follow_up_tasks: list[str]
    corrections_made: list[str]
    public_data_gaps: list[DataGapItem]
    rupay_strategic_advantages: list[str]
    rupay_structural_weaknesses: list[str]


# ==============================================================================
# TIER-2 STREAMLIT CACHING (Client Resource, PDF Hashing & DDGS Fallback)
# ==============================================================================
@st.cache_resource(show_spinner=False)
def get_anthropic_client(api_key: str) -> anthropic.Anthropic:
    """Reuses a single HTTP connection pool across Streamlit reruns."""
    return anthropic.Anthropic(api_key=api_key, max_retries=3)


@st.cache_data(ttl=3600, max_entries=24, show_spinner=False)
def parse_pdf_bytes_cached(file_bytes: bytes, filename: str, max_pages: int = 12) -> dict:
    """Content-hashed PDF extraction so reruns never re-parse unchanged uploads."""
    sha = hashlib.sha256(file_bytes).hexdigest()[:12]
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [(p.extract_text() or "") for p in reader.pages[:max_pages]]
    return {
        "filename": filename,
        "sha": sha,
        "pages": len(reader.pages),
        "text": "\n".join(pages)[:8000],
    }


@st.cache_data(ttl=1800, max_entries=32, show_spinner=False)
def fetch_pdf_url_cached(url: str) -> dict:
    with httpx.Client(headers=HEADERS, timeout=25.0, follow_redirects=True) as http:
        r = http.get(url)
        r.raise_for_status()
    return parse_pdf_bytes_cached(r.content, url.split("/")[-1] or "remote_report.pdf")


@st.cache_data(ttl=1800, max_entries=64, show_spinner=False)
def ddgs_search_cached(query: str) -> list[dict]:
    """Free cached fallback search if Anthropic web_search is disabled or hits limits."""
    for backend in ("auto", "lite"):
        try:
            hits = DDGS().text(query, region="in-en", max_results=6, backend=backend)
            if hits:
                return [{"title": h.get("title", ""), "url": h.get("href", ""), "snippet": h.get("body", "")} for h in hits]
        except Exception:
            time.sleep(0.6)
    return []


# ==============================================================================
# UTILITY HELPERS (JSON Parsing & Cache Usage Tracking)
# ==============================================================================
def _cache_block(ttl_choice: str) -> dict:
    return {"type": "ephemeral", "ttl": "1h"} if ttl_choice == "1h" else {"type": "ephemeral"}


def _extract_usage(resp) -> dict:
    u = getattr(resp, "usage", None)
    if not u:
        return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    return {
        "input": getattr(u, "input_tokens", 0) or 0,
        "output": getattr(u, "output_tokens", 0) or 0,
        "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0,
        "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0,
    }


def _merge_usage(acc: dict, delta: dict):
    for k in ("input", "output", "cache_read", "cache_write"):
        acc[k] = acc.get(k, 0) + delta.get(k, 0)


def _extract_text_and_citations(response) -> tuple[str, list[dict]]:
    text_parts, citations = [], []
    for block in getattr(response, "content", []):
        btype = getattr(block, "type", "")
        if btype == "text":
            text_parts.append(getattr(block, "text", ""))
            for cit in getattr(block, "citations", None) or []:
                url = getattr(cit, "url", None)
                title = getattr(cit, "title", None) or url
                if url:
                    citations.append({"network": "Web Search", "title": title, "url": url})
        elif btype == "web_search_tool_result":
            for item in getattr(block, "content", []) or []:
                url = getattr(item, "url", None)
                title = getattr(item, "title", None) or url
                if url:
                    citations.append({"network": "Web Search", "title": title, "url": url})
    return "\n".join(text_parts), citations


def _parse_json_strict(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.S)
    if fence:
        cleaned = fence.group(1)
    else:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end != -1:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


# ==============================================================================
# 4-AGENT AUTONOMOUS CLAUDE PIPELINE (Native Web Search + DDGS Fallback)
# ==============================================================================
def run_claude_autonomous_pipeline(
    api_key: str,
    model: str,
    max_searches: int,
    max_audit_loops: int,
    use_native_web_search: bool,
    cache_ttl: str,
    pdf_url: str,
    uploaded_pdf_docs: list[dict],
    status_box,
) -> tuple[dict, dict]:
    client = get_anthropic_client(api_key)
    trace: list[dict] = []
    sources: list[dict] = []
    usage_totals = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    cc = _cache_block(cache_ttl)

    def log(stage: str, action: str, detail: str):
        ev = {"timestamp": time.strftime("%H:%M:%S"), "stage": stage, "action": action, "detail": detail[:320]}
        trace.append(ev)
        status_box.write(f"**[{ev['timestamp']}] `{stage}` — {action}:** {detail[:180]}")

    # 1. Ingest remote/uploaded PDFs (cached by content hash)
    pdf_context_chunks = []
    if pdf_url.strip():
        try:
            doc = fetch_pdf_url_cached(pdf_url.strip())
            pdf_context_chunks.append(f"=== DOWNLOADED PDF: {doc['filename']} ({doc['pages']} pages) ===\n{doc['text']}")
            sources.append({"network": "PDF Report", "title": doc["filename"], "url": pdf_url.strip()})
            log("PDF_INGEST", "Downloaded & Cached", f"{doc['filename']} ({doc['pages']} pages, sha:{doc['sha']})")
        except Exception as exc:
            log("PDF_INGEST", "Skipped URL", f"Could not download {pdf_url} ({exc})")

    for doc in uploaded_pdf_docs:
        pdf_context_chunks.append(f"=== UPLOADED PDF: {doc['filename']} ({doc['pages']} pages) ===\n{doc['text']}")
        sources.append({"network": "Uploaded Report", "title": doc["filename"], "url": f"Upload (sha:{doc['sha']})"})
        log("PDF_INGEST", "Cached Upload", f"{doc['filename']} ({doc['pages']} pages)")

    pdf_context = "\n\n".join(pdf_context_chunks)[:14000]

    # 2. Agent 1: Autonomous Researcher (Native Claude web_search with automatic DDGS fallback)
    def run_researcher(goal: str, pass_num: int) -> str:
        log("RESEARCH_AGENT", f"Pass #{pass_num}", f"Model: {model} | Native Web Search: {use_native_web_search}")
        static_sys = [
            {
                "type": "text",
                "text": (
                    "You are an Autonomous Payments Intelligence Agent on NPCI's RuPay Business Team. "
                    "Collect verifiable 2025-2026 CREDIT-CARD-ONLY data for RuPay, Visa, Mastercard, and American Express. "
                    "STRICT GUARDRAILS: Never mix debit cards or PMJDY figures into credit card counts. "
                    "Prioritize RBI Payment Systems Reports, NPCI Statistics, SEC Form 10-Ks, and Indian Bank MITCs. "
                    "Tag missing regulatory splits explicitly as 'DATA GAP - Not Publicly Disclosed'."
                ),
                "cache_control": cc,
            }
        ]
        if pdf_context:
            static_sys.append(
                {
                    "type": "text",
                    "text": f"INGESTED PRIMARY PDF REPORTS:\n{pdf_context}",
                    "cache_control": cc,
                }
            )

        if use_native_web_search:
            try:
                messages = [{"role": "user", "content": goal}]
                collected_text = []
                # Handle server-side multi-search pause_turn loops cleanly
                for turn in range(3):
                    resp = client.messages.create(
                        model=model,
                        max_tokens=4096,
                        system=static_sys,
                        tools=[
                            {
                                "type": "web_search_20250305",
                                "name": "web_search",
                                "max_uses": max_searches,
                                "user_location": {
                                    "type": "approximate",
                                    "country": "IN",
                                    "city": "Mumbai",
                                    "timezone": "Asia/Kolkata",
                                },
                            }
                        ],
                        messages=messages,
                    )
                    _merge_usage(usage_totals, _extract_usage(resp))
                    txt, cits = _extract_text_and_citations(resp)
                    collected_text.append(txt)
                    sources.extend(cits)
                    log("TOOL:claude_web_search", f"Turn {turn + 1}", f"stop={resp.stop_reason} | {len(cits)} citations captured")
                    if resp.stop_reason != "pause_turn":
                        break
                    messages = [
                        {"role": "user", "content": goal},
                        {"role": "assistant", "content": resp.content},
                    ]
                return "\n".join(collected_text)
            except Exception as exc:
                log("TOOL:claude_web_search", "Fallback Triggered", f"Native search error ({str(exc)[:100]}). Switching to cached DDGS.")

        # Fallback: Cached DDGS search + Claude synthesis
        queries = [
            "RBI credit card statistics 2026 cards in force volume value India",
            "NPCI RuPay credit card UPI market share volume 2026",
            "Visa Mastercard FY2025 10-K credit card volume tokenization AI",
            "American Express FY2025 10-K billed business credit cards India",
        ]
        snippets = []
        for q in queries:
            hits = ddgs_search_cached(q)
            for h in hits:
                sources.append({"network": "DDGS Fallback", "title": h["title"], "url": h["url"]})
            snippets.append(f"QUERY: {q}\n" + "\n".join(f"- {h['title']} ({h['url']}): {h['snippet']}" for h in hits))
        log("TOOL:ddgs_fallback", "Hits Cached", f"Collected {len(sources)} URLs across 4 queries")

        resp = client.messages.create(
            model=model,
            max_tokens=4096,
            system=static_sys,
            messages=[{"role": "user", "content": f"{goal}\n\nLIVE WEB SEARCH SNIPPETS:\n" + "\n\n".join(snippets)[:12000]}],
        )
        _merge_usage(usage_totals, _extract_usage(resp))
        txt, _ = _extract_text_and_citations(resp)
        return txt

    initial_goal = (
        "Conduct live 2025-2026 CREDIT-CARD-ONLY research for RuPay, Visa, Mastercard, and American Express:\n"
        "1. India & Global Credit Cards in Force (CIF), credit tx volume & value, domestic POS/UPI QR reach, international reach.\n"
        "2. Retail tiers (Entry, Mass Affluent, Super Premium: HDFC Infinia/Diners Black, ICICI Emeralde, Axis Magnus vs RuPay Select).\n"
        "3. Innovation: CoFT Tokenization, Contactless/NFC, UPI/Wallets, BNPL/EMI, and AI/Agentic Commerce.\n"
        "Synthesize all verified figures with exact reporting periods and URLs."
    )
    memory = [run_researcher(initial_goal, pass_num=1)]
    matrix_obj, audit_obj = None, None

    # 3. Agent 2 (Extractor) + Agent 3 (Evaluator-Optimizer Gate)
    for iteration in range(1, max_audit_loops + 1):
        log("EXTRACTOR_AGENT", f"Pass #{iteration}", "Normalizing evidence into strict Pydantic CompetitiveMatrix JSON")
        extract_resp = client.messages.create(
            model=model,
            max_tokens=6000,
            system=[
                {
                    "type": "text",
                    "text": (
                        "You are a Payments Benchmarking Extractor. Output ONLY valid JSON matching the requested schema. "
                        "No prose outside JSON. Strictly Credit Cards only."
                    ),
                    "cache_control": cc,
                }
            ],
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Convert these notes into JSON matching this schema:\n{json.dumps(CompetitiveMatrix.model_json_schema())}\n\n"
                        f"RESEARCH NOTES:\n{chr(10).join(memory)[:20000]}"
                    ),
                }
            ],
        )
        _merge_usage(usage_totals, _extract_usage(extract_resp))
        raw_m, _ = _extract_text_and_citations(extract_resp)
        matrix_obj = CompetitiveMatrix.model_validate(_parse_json_strict(raw_m))

        log("AUDITOR_AGENT", f"Audit Gate #{iteration}", "Checking debit contamination, Amex model & public data gaps")
        gate_rule = (
            "FINAL PASS: you MUST set decision='PASS' and log remaining unknowns in public_data_gaps."
            if iteration >= max_audit_loops
            else "If debit contamination or a recoverable 2025-2026 public credit-card fact is missing, set decision='REVISE' with max 2 follow_up_tasks; else 'PASS'."
        )
        audit_resp = client.messages.create(
            model=model,
            max_tokens=4096,
            system=[
                {
                    "type": "text",
                    "text": (
                        "You are a skeptical NPCI Payments Risk & Strategy Auditor acting as an Evaluator-Optimizer gate. "
                        "Output ONLY valid JSON matching the AuditVerdict schema."
                    ),
                    "cache_control": cc,
                }
            ],
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Audit this CompetitiveMatrix strictly:\n"
                        f"1. Catch any RuPay/Visa/Mastercard debit-card contamination.\n"
                        f"2. Separate Amex 3-party closed-loop billed business from 4-party open-loop metrics.\n"
                        f"3. Log Public Data Gaps (RBI bank-wise only CIF, confidential MDR splits) with proxy assumptions.\n"
                        f"4. List RuPay strategic advantages vs. structural weaknesses.\n"
                        f"5. {gate_rule}\n\n"
                        f"SCHEMA:\n{json.dumps(AuditVerdict.model_json_schema())}\n\n"
                        f"MATRIX:\n{matrix_obj.model_dump_json(indent=2)}"
                    ),
                }
            ],
        )
        _merge_usage(usage_totals, _extract_usage(audit_resp))
        raw_a, _ = _extract_text_and_citations(audit_resp)
        audit_obj = AuditVerdict.model_validate(_parse_json_strict(raw_a))
        log(
            "AUDITOR_AGENT",
            f"Verdict: {audit_obj.decision}",
            f"Follow-ups: {audit_obj.follow_up_tasks}" if audit_obj.decision == "REVISE" else "Approved for Packaging",
        )
        if audit_obj.decision == "PASS" or not audit_obj.follow_up_tasks:
            break

        retry_goal = "Red-Team Auditor issued REVISE. Resolve ONLY these Credit-Card-Only gaps:\n" + "\n".join(
            f"- {t}" for t in audit_obj.follow_up_tasks[:2]
        )
        memory.append(run_researcher(retry_goal, pass_num=iteration + 1))

    # 4. Agent 4: Executive Packager
    log("PACKAGER_AGENT", "Synthesizing", "Drafting 1-Page Executive Summary, 5-Slide Outline & Strategy Bridge")
    pack_resp = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": (
                    "As an NPCI Business Relationship Manager, produce clean Markdown with:\n"
                    "## PART A: ONE-PAGE EXECUTIVE SUMMARY\n"
                    "## PART B: 5-SLIDE MANAGEMENT PRESENTATION OUTLINE (Action headline, 3 bullets, visual, speaker note)\n"
                    "## PART C: STRATEGIC HANDOFF TO TASKS 2 & 3\n\n"
                    f"VERIFIED MATRIX:\n{matrix_obj.model_dump_json(indent=2)}\n\n"
                    f"AUDIT LEDGER:\n{audit_obj.model_dump_json(indent=2)}"
                ),
            }
        ],
    )
    _merge_usage(usage_totals, _extract_usage(pack_resp))
    exec_md, _ = _extract_text_and_citations(pack_resp)

    # Deduplicate captured URLs
    seen, unique_sources = set(), []
    for s in sources:
        if s.get("url") and s["url"] not in seen:
            seen.add(s["url"])
            unique_sources.append(s)

    log("SYSTEM", "Complete", f"{len(unique_sources)} unique live URLs | Cache reads: {usage_totals['cache_read']:,} tokens")
    result = {
        "meta": {
            "mode": "Live Autonomous Claude Run",
            "as_of": time.strftime("%d %b %Y, %H:%M IST"),
            "model": model,
        },
        "matrix": matrix_obj.model_dump(),
        "audit": audit_obj.model_dump(),
        "exec_md": exec_md,
        "trace": trace,
        "sources": unique_sources,
    }
    return result, usage_totals


# ==============================================================================
# GROUNDED "CHALLENGE THE DATA" ANALYST CHAT (WITH ANTHROPIC PROMPT CACHING)
# ==============================================================================
def run_grounded_analyst_chat(
    api_key: str,
    model: str,
    cache_ttl: str,
    active_result: dict,
    task2_snapshot: dict,
    task3_summary: str,
    uploaded_pdf_docs: list[dict],
    chat_history: list[dict],
    user_question: str,
) -> tuple[str, dict]:
    """
    Uses byte-identical cached prefix (System + Verified Matrix + Audit + Task 2/3 + PDFs)
    so every follow-up question hits Anthropic's prompt cache at ~90% lower input cost.
    """
    client = get_anthropic_client(api_key)
    cc = _cache_block(cache_ttl)

    # Deterministic, sorted JSON serialization guarantees byte-identical cache hits across turns!
    grounded_corpus = json.dumps(
        {
            "task1_matrix": active_result.get("matrix", {}),
            "task1_audit_and_gaps": active_result.get("audit", {}),
            "task1_sources": active_result.get("sources", []),
            "task2_super_premium_model": task2_snapshot,
            "task3_calendar_summary": task3_summary,
            "uploaded_pdfs": [
                {"filename": d["filename"], "pages": d["pages"], "excerpt": d["text"][:5000]}
                for d in uploaded_pdf_docs
            ],
        },
        sort_keys=True,
        ensure_ascii=False,
    )

    # NO timestamps or volatile metadata inside the cached system blocks
    system_blocks = [
        {
            "type": "text",
            "text": (
                "You are the NPCI RuPay Strategy & Audit Copilot inside CardIntel-AI. "
                "An executive or interviewer is challenging your data, testing your assumptions, or interrogating uploaded RBI/MITC PDFs.\n"
                "STRICT RULES:\n"
                "1. Answer ONLY from the Grounded Intelligence Corpus below. If a figure is a DATA GAP or proxy assumption, state that candidly.\n"
                "2. Cite exact source names/URLs or uploaded PDF filenames inline.\n"
                "3. Keep answers sharp, commercial, product-owner grade, and concise (use compact bullets/tables).\n"
                "4. Never mix debit/PMJDY numbers into credit card answers."
            ),
        },
        {
            "type": "text",
            "text": f"GROUNDED INTELLIGENCE CORPUS:\n{grounded_corpus}",
            "cache_control": cc,
        },
    ]

    # Build append-only message list (preserves prefix integrity for prompt cache)
    messages = [{"role": m["role"], "content": m["content"]} for m in chat_history[-10:]]
    messages.append({"role": "user", "content": user_question})

    resp = client.messages.create(
        model=model,
        max_tokens=1600,
        system=system_blocks,
        messages=messages,
    )
    usage = _extract_usage(resp)
    answer_text, _ = _extract_text_and_citations(resp)
    return answer_text, usage
