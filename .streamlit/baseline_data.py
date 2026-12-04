import copy

BASELINE_RESULT = {
    "meta": {
        "mode": "Pre-Loaded Verified Late-2026 Baseline",
        "as_of": "Dec 2026 (RBI H1 CY2026, NPCI & FY25/26 10-K Filings)",
        "model": "Audited Baseline (Click 'Run Live Autonomous Refresh' to re-harvest)",
    },
    "matrix": {
        "profiles": [
            {
                "network": "RuPay",
                "business_model": "Four-Party Open Loop",
                "india_credit_cards_issued": {
                    "value": "~16% spend/card share (~1.9–2.0 Cr proxy; up to 50% of new issuance)",
                    "period": "H1–Q3 CY2026",
                    "source": "NPCI Disclosures & Industry Index (RBI publishes bank-wise only)",
                    "status": "Verified - Industry Estimate",
                },
                "global_credit_cards_issued": {
                    "value": "~1.9–2.0 Cr Credit CIF (41.29 Cr PMJDY Debit strictly excluded)",
                    "period": "Aug 2026",
                    "source": "NPCI / DFS India (Credit-only isolation)",
                    "status": "Verified - Industry Estimate",
                },
                "credit_card_tx_volume": {
                    "value": "Rapid volume share gain driven by native UPI Credit Card (>45% of RuPay CC volume)",
                    "period": "H1 CY2026",
                    "source": "RBI Payment Systems Report & NPCI Statistics",
                    "status": "Verified - Industry Estimate",
                },
                "credit_card_tx_value": {
                    "value": "~16% of India CC spend (~₹3.7L Cr annualized proxy); UPI CC ATS ~₹1,125",
                    "period": "FY25–26 / H1 CY2026",
                    "source": "NPCI Leadership Disclosures & RBI H1 CY2026",
                    "status": "Verified - Industry Estimate",
                },
                "domestic_acceptance_footprint": {
                    "value": "All Indian POS/E-com + Exclusive access to 80.3 Cr static UPI QRs",
                    "period": "H1 CY2026",
                    "source": "RBI Payment Systems Report (Nov 2026) & NPCI",
                    "status": "Verified - Primary",
                },
                "international_reach": {
                    "value": "180+ countries via Discover/Diners & JCB alliances + bilateral UPI Intl corridors (UAE, SG, FR)",
                    "period": "2026",
                    "source": "NPCI International (NIPL) & Alliance Filings",
                    "status": "Verified - Primary",
                },
                "entry_tier_cards": ["SBI SimplySAVE RuPay", "HDFC Freedom RuPay", "ICICI Coral RuPay"],
                "mass_affluent_cards": ["HDFC Tata Neu Infinity RuPay", "Yes Bank Kiwi RuPay", "IDFC FIRST Power+ RuPay"],
                "super_premium_cards": ["RuPay Select (PSU-led mass-affluent cap; NO true ₹15K+ metal flagship yet)"],
                "upi_credit_linkage": "Exclusive native UPI Credit Card rail across GPay, PhonePe, Paytm, BHIM, CRED, Kiwi",
                "tokenization_coft": "Full RBI CoFT compliance via NPCI Tokenization System (NTS)",
                "contactless_nfc": "EMV Contactless + NCMC dual-interface (transit + retail)",
                "digital_wallet_integrations": "Universal Indian UPI apps; limited global OEM NFC wallets (Apple Pay)",
                "bnpl_and_emi_capabilities": "Issuer POS/E-com EMI + Credit Line on UPI (sub-₹2K overlap watchpoint)",
                "ai_capabilities": "Switch-level fraud analytics; lacks issuer-facing agentic commerce tokenization stack",
            },
            {
                "network": "Visa",
                "business_model": "Four-Party Open Loop",
                "india_credit_cards_issued": {
                    "value": "DATA GAP — Est. ~42–45% legacy leader (RBI reports bank-wise, not network-wise)",
                    "period": "Jun 2026",
                    "source": "RBI Bankwise Card Statistics (Network split undisclosed)",
                    "status": "DATA GAP - Not Publicly Disclosed",
                },
                "global_credit_cards_issued": {
                    "value": "~5.0B total credentials (FY25 10-K blends credit + debit; credit subset undisclosed)",
                    "period": "FY2025",
                    "source": "Visa Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_volume": {
                    "value": "329B Visa-branded txns / 257.5B processed globally (blended credit + debit)",
                    "period": "FY2025",
                    "source": "Visa Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_value": {
                    "value": "$14.2T global payments volume; $40.0B net revenue ($15.8B client incentives)",
                    "period": "FY2025",
                    "source": "Visa Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "domestic_acceptance_footprint": {
                    "value": "Near-universal Indian POS & e-commerce; ZERO native UPI Credit QR access",
                    "period": "2026",
                    "source": "NPCI UPI Credit Card Policy & Acquiring Ecosystem",
                    "status": "Verified - Primary",
                },
                "international_reach": {
                    "value": "200+ countries & territories; default outbound travel network for Indian affluent",
                    "period": "FY2025",
                    "source": "Visa Inc. FY2025 Form 10-K",
                    "status": "Verified - Primary",
                },
                "entry_tier_cards": ["HDFC MoneyBack+", "SBI SimplyCLICK Visa", "ICICI Amazon Pay Visa"],
                "mass_affluent_cards": ["HDFC Regalia Gold", "Axis Atlas", "ICICI Sapphiro Visa"],
                "super_premium_cards": ["HDFC Infinia Metal", "Axis Magnus (Visa Infinite)", "SBI Aurum"],
                "upi_credit_linkage": "Not enabled on Indian UPI Credit Card rails",
                "tokenization_coft": "16B+ global tokens; manual guest checkout reduced to 16% of e-commerce",
                "contactless_nfc": "79% global face-to-face Tap-to-Pay; Tap to Phone across 20M+ devices ($33B vol)",
                "digital_wallet_integrations": "Global leader in Apple Pay, Google Pay NFC, Samsung Pay; blocked on Indian UPI CC",
                "bnpl_and_emi_capabilities": "Visa Installments (network-level pre/during/post-purchase BNPL APIs)",
                "ai_capabilities": "Visa Advanced Authorization, Visa Intelligent Commerce (agentic AI checkout + MCP)",
            },
            {
                "network": "Mastercard",
                "business_model": "Four-Party Open Loop",
                "india_credit_cards_issued": {
                    "value": "DATA GAP — Est. ~35–38% #2 India network (pressured by RuPay new issuance)",
                    "period": "Jun 2026",
                    "source": "RBI Bankwise Card Statistics (Network split undisclosed)",
                    "status": "DATA GAP - Not Publicly Disclosed",
                },
                "global_credit_cards_issued": {
                    "value": "1,083M (1.08B) Consumer Credit cards (explicitly isolated from 2.13B debit)",
                    "period": "FY2025",
                    "source": "Mastercard Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_volume": {
                    "value": "175.5B switched transactions globally (blended credit/debit/commercial)",
                    "period": "FY2025",
                    "source": "Mastercard Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_value": {
                    "value": "$10.6T Gross Dollar Volume (GDV); $32.8B net revenue ($20.5B rebates/incentives)",
                    "period": "FY2025",
                    "source": "Mastercard Inc. FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "domestic_acceptance_footprint": {
                    "value": "Near-universal Indian POS & e-commerce; ZERO native UPI Credit QR access",
                    "period": "2026",
                    "source": "NPCI UPI Credit Card Policy & Acquiring Ecosystem",
                    "status": "Verified - Primary",
                },
                "international_reach": {
                    "value": "220+ countries & territories across 150+ currencies",
                    "period": "FY2025",
                    "source": "Mastercard Inc. FY2025 Form 10-K",
                    "status": "Verified - Primary",
                },
                "entry_tier_cards": ["Flipkart Axis Bank", "HDFC Millennia MC", "SBI Cashback MC"],
                "mass_affluent_cards": ["HDFC Millennia/Regalia MC", "ICICI Rubyx MC", "Kotak Zen"],
                "super_premium_cards": ["ICICI Emeralde Private Metal", "Axis Burgundy Private", "World Legend (2025 tier)"],
                "upi_credit_linkage": "Not enabled on Indian UPI Credit Card rails",
                "tokenization_coft": "~40% of global transactions tokenized; Click to Pay & One Credential",
                "contactless_nfc": "Universal EMV NFC Tap-to-Pay + Tap on Phone SoftPOS",
                "digital_wallet_integrations": "Apple Pay, Google Pay NFC, Click to Pay; blocked on Indian UPI CC",
                "bnpl_and_emi_capabilities": "Mastercard Installments (open-loop BNPL across issuers & acquirers)",
                "ai_capabilities": "Brighterion autonomous fraud AI + Mastercard Agent Pay (Agentic Tokens 2026)",
            },
            {
                "network": "American Express",
                "business_model": "Three-Party Closed Loop / Hybrid",
                "india_credit_cards_issued": {
                    "value": "DATA GAP — Est. ~1.5–2.0% of India CIF (high affluent spend per card)",
                    "period": "Jun 2026",
                    "source": "RBI Foreign Bank Card Stats & Industry Estimates",
                    "status": "DATA GAP - Not Publicly Disclosed",
                },
                "global_credit_cards_issued": {
                    "value": "152.8M Credit & Charge CIF (86.6M proprietary + 66.2M GNS partner-issued)",
                    "period": "FY2025",
                    "source": "American Express FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_volume": {
                    "value": "Optimizes for spend-per-card over raw tx count (closed-loop high ATS)",
                    "period": "FY2025",
                    "source": "American Express FY2025 Form 10-K",
                    "status": "Verified - Primary",
                },
                "credit_card_tx_value": {
                    "value": "$1.90T network vol / $1.67T billed business (+8% YoY); $37.4B discount rev (2.24% yield)",
                    "period": "FY2025",
                    "source": "American Express FY2025 Form 10-K (SEC)",
                    "status": "Verified - Primary",
                },
                "domestic_acceptance_footprint": {
                    "value": "Strong metro POS, luxury hospitality, airlines & major e-com; SME/Tier-2 acceptance gaps",
                    "period": "2026",
                    "source": "Indian Merchant Acquiring Benchmarks",
                    "status": "Verified - Industry Estimate",
                },
                "international_reach": {
                    "value": "170M+ global merchant locations (incl. 37M China via wallets); top US/UK luxury coverage",
                    "period": "Dec 2025",
                    "source": "American Express FY2025 Form 10-K",
                    "status": "Verified - Primary",
                },
                "entry_tier_cards": ["Amex SmartEarn", "Amex Membership Rewards (MRCC)"],
                "mass_affluent_cards": ["Amex Platinum Travel", "Amex Gold Charge"],
                "super_premium_cards": ["Amex Platinum Charge (₹66K+ fee)", "Amex Centurion (Invite-Only)"],
                "upi_credit_linkage": "Not enabled on Indian UPI Credit Card rails",
                "tokenization_coft": "Amex Token Service & SafeKey 2.0 across global e-com/wallets",
                "contactless_nfc": "NFC Tap-to-Pay across proprietary metal/plastic cards + OEM wallets",
                "digital_wallet_integrations": "Native Apple Pay / Google Pay globally; no Indian UPI CC linkage",
                "bnpl_and_emi_capabilities": "Amex Plan It (built-in split-pay BNPL on statement/checkout)",
                "ai_capabilities": "Closed-loop AI underwriting, real-time fraud scoring, Resy/Travel/Offers AI agents (2026)",
            },
        ],
        "report_summaries": [
            {
                "report_name": "RBI Payment Systems Report (H1 CY2026, Nov 2026)",
                "key_takeaways": [
                    "India credit cards in force reached 12.16 Cr (June 2026), with private-sector banks holding 70.8% share.",
                    "H1 CY2026 credit card volume jumped 25.7% YoY to 334.73 Cr while value grew 7.8% to ₹11.97L Cr, proving rapid UPI-led frequency expansion.",
                    "Static UPI QR footprint crossed 80.3 Cr touchpoints, reinforcing RuPay's structural acceptance moat over POS-only global networks.",
                ],
            },
            {
                "report_name": "Visa Inc. FY2025 Form 10-K (SEC)",
                "key_takeaways": [
                    "Net revenue rose 11% to $40.0B on $14.2T payments volume, backed by $15.8B in global client incentives.",
                    "Value-Added Services scaled to ~$11B with 16B+ tokens and 79% global Tap-to-Pay penetration.",
                    "Launched Visa Intelligent Commerce + MCP integrations to position Visa tokens for autonomous AI agentic shopping.",
                ],
            },
            {
                "report_name": "Mastercard FY2025 Form 10-K (SEC)",
                "key_takeaways": [
                    "Reported 1,083M consumer credit cards explicitly separated from 2.13B debit cards, on $10.6T GDV and $32.8B net revenue.",
                    "Deployed $20.5B in rebates and incentives to defend flagship issuer portfolios globally.",
                    "Rolled out World Legend (ultra-affluent tier), One Credential, and Mastercard Agent Pay tokenized AI commerce.",
                ],
            },
            {
                "report_name": "American Express FY2025 Form 10-K (SEC)",
                "key_takeaways": [
                    "Closed-loop model generated $72.2B total revenue on $1.67T billed business and 152.8M credit/charge CIF.",
                    "Earned $37.4B in discount revenue (2.24% effective merchant yield), funding unmatched affluent lifestyle rewards.",
                    "Millennial/Gen-Z cohorts drive premium acquisition, with AI agent integrations across Resy, Travel, and Amex Offers.",
                ],
            },
        ],
    },
    "audit": {
        "decision": "PASS",
        "follow_up_tasks": [],
        "corrections_made": [
            "Eliminated 41.29 Cr PMJDY RuPay Debit cards from all RuPay Credit Card sizing to prevent 20x volume distortion.",
            "Separated Visa's blended $14.2T headline volume (credit + debit) from Amex's pure $1.67T closed-loop credit/charge billed business.",
            "Flagged RBI bank-wise reporting constraint so network market shares are tagged transparently as Industry Estimates / Data Gaps.",
        ],
        "public_data_gaps": [
            {
                "metric": "Network-Wise India Credit Card CIF & Spend Share",
                "why_missing": "RBI publishes monthly card statistics strictly by issuing bank, never by card network.",
                "proxy_assumption": "RuPay ~16%, Visa ~43%, Mastercard ~39%, Amex ~2% (India CIF proxy).",
                "formula_or_rationale": "Triangulated from NPCI ~16% spend disclosure, CardCheck retail SKU share, and pre-UPI duopoly baselines.",
            },
            {
                "metric": "Exact Network Scheme Fees & India Credit MDR Splits",
                "why_missing": "Credit card MDR is unregulated by RBI; bilateral issuer rebate contracts are confidential.",
                "proxy_assumption": "1.75% blended India CC MDR; 30–40% lower domestic RuPay scheme/switch cost vs. USD networks.",
                "formula_or_rationale": "Anchored on 1.5–2.2% POS/e-com MDR norms, 0% on sub-₹2,000 UPI CC, and INR domestic routing savings.",
            },
            {
                "metric": "Active-to-Issued Ratio (UPI CC vs. POS-Only Cards)",
                "why_missing": "Issuers publish total CIF, not 30-day active rates segmented by rail.",
                "proxy_assumption": "2.5x–3.0x higher monthly tx frequency on UPI-linked RuPay CC, ~70% lower ATS (~₹1,125 vs. ₹3,576).",
                "formula_or_rationale": "Derived from RBI H1 2026 overall ATS (₹11.97L Cr / 334.73 Cr = ₹3,576) vs. reported UPI CC ATS (~₹1,125).",
            },
            {
                "metric": "RuPay International POS Approval Rate",
                "why_missing": "NPCI reports 180+ alliance countries but does not publish cross-border merchant approval/decline rates.",
                "proxy_assumption": "Moderate-to-high friction outside core Discover/JCB hubs; Capital One–Discover merger (2025) adds dependency risk.",
                "formula_or_rationale": "Requires direct bilateral corridors in top Indian outbound hubs (UAE, SG, UK, US, EU) + companion fallback.",
            },
        ],
        "rupay_strategic_advantages": [
            "Exclusive UPI Credit Card rail unlocking 80.3 Cr static UPI QRs inaccessible to Visa, Mastercard, and Amex.",
            "30–40% lower domestic INR scheme/switch costs enabling issuers to reinvest 15–25 bps directly into customer rewards.",
            "Captures up to 50% of incremental Indian credit card issuance with 2.5x–3x higher monthly active transaction frequency.",
            "Deep regulatory alignment and sovereign public-utility trust across PSU and private banking ecosystems.",
        ],
        "rupay_structural_weaknesses": [
            "Private-sector banks (70.8% of India CIF) restrict flagship ₹10K–₹15K+ metal cards to Visa Infinite, Mastercard World Elite, and Diners.",
            "Sub-₹2,000 zero-MDR UPI CC tickets compress issuer P&L and trigger mid-sized merchant CC-on-UPI opt-outs.",
            "Cross-border acceptance friction in Europe/US and long-term partner risk post Capital One's acquisition of Discover.",
            "Lags Visa Intelligent Commerce and Mastercard Agent Pay in tokenized agentic AI checkout infrastructure.",
        ],
    },
    "exec_md": """## PART A: ONE-PAGE EXECUTIVE SUMMARY

**Strategic Thesis:** RuPay has broken the Visa–Mastercard duopoly in Indian credit card *frequency* (~16% spend share; up to 50% of new issuance) via its exclusive **RuPay Credit Card on UPI** rail, but remains underweight in high-MDR affluent spend and private-bank flagships. Over 3 years, NPCI can scale RuPay to **25–30% market share** by shifting UPI credit incentives above ₹2,000 while launching a bank-profitable **Super-Premium metal tier (*RuPay SOVEREIGN*)** backed by bilateral outbound travel corridors.

* **Volume vs. Value Asymmetry:** India's credit card base reached **12.16 Cr** (Jun 2026) with H1 CY2026 volume surging **25.7% YoY** (334.73 Cr txns) vs. **7.8%** value growth (₹11.97L Cr).
* **Private-Bank Flagship Deficit:** Private banks control **70.8%** of Indian CIF yet keep metal portfolios (Infinia, Emeralde Private, Magnus) exclusively on Visa/Mastercard/Diners.
* **Agentic Commerce Frontier:** Visa (16B+ tokens, Intelligent Commerce) and Mastercard (40% tokenized, Agent Pay) are shifting competition to AI-ready payment tokens.

## PART B: 5-SLIDE MANAGEMENT PRESENTATION OUTLINE
* **Slide 1:** India's Credit Card Market Has Split Into Everyday UPI Frequency vs. High-Value Affluent Spend.
* **Slide 2:** Global Network Economics: Open-Loop Rebate Scale vs. Amex Closed-Loop Margin vs. RuPay Domestic Rail Moat.
* **Slide 3:** Product & Innovation Benchmarking: Closing the Super-Premium Portfolio & Agentic AI Gap.
* **Slide 4:** Red-Team Audit Governance: Eliminating Debit Contamination & Logging Explicit Public Data Gaps.
* **Slide 5:** 3-Year Growth Roadmap: Scaling RuPay SOVEREIGN (Task 2) & High-ROI Merchant Activation (Task 3).

## PART C: STRATEGIC HANDOFF TO TASKS 2 & 3
* Launch **RuPay SOVEREIGN** (₹15,000 + GST forged-metal tier) with 3.3% POS/online + 2.0% UPI (>₹2,000) rewards and centrally co-funded luxury infrastructure.
* Execute a **12-Month Revenue Growth Calendar** targeting +17.5% portfolio spend lift across Digital Commerce, Travel, Bharat (>₹2K UPI), and Merchant Acquisition.
""",
    "trace": [
        {"timestamp": "Baseline", "stage": "BASELINE_LOADER", "action": "Loaded Audited Dataset", "detail": "RBI H1 CY2026 Report, NPCI Disclosures, Visa/MC/Amex FY25 10-Ks pre-verified."}
    ],
    "sources": [
        {"network": "Ecosystem", "title": "RBI Payment Systems Report (H1 CY2026)", "url": "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=24127"},
        {"network": "RuPay", "title": "NPCI RuPay & UPI Product Statistics", "url": "https://www.npci.org.in/product/upi/product-statistics"},
        {"network": "Visa", "title": "Visa Inc. FY2025 Form 10-K (SEC)", "url": "https://investor.visa.com/sec-filings/"},
        {"network": "Mastercard", "title": "Mastercard Inc. FY2025 Form 10-K (SEC)", "url": "https://investor.mastercard.com/financials-and-sec-filings/"},
        {"network": "American Express", "title": "American Express FY2025 Form 10-K (SEC)", "url": "https://ir.americanexpress.com/financials/sec-filings/"},
    ],
}

TASK2_DEFAULTS = {
    "product_name": "RuPay SOVEREIGN",
    "tagline": "Global Privilege. Unrivaled Reach.",
    "annual_fee": 15000,
    "y1_cards": 75000,
    "y2_cards": 250000,
    "y3_cards": 600000,
    "avg_annual_spend_lakhs": 9.0,
    "blended_mdr_pct": 1.75,
    "npci_take_rate_bps": 18,
    "issuer_reward_cost_pct": 1.45,
    "issuer_lounge_metal_cost": 8000,
    "issuer_fee_fx_ancillary": 11750,
}

TASK3_CALENDAR_BASELINE = [
    {"Month": "Jan", "Campaign": "Global Travel Bonanza", "Pillar": "Travel", "Partners": "MakeMyTrip, Air India, IndiGo", "Target Segment": "Affluent & Global Professionals", "Objective": "Travel Spend & FX Activation", "Base Txns (L)": 0.90, "Avg Ticket (₹)": 32000},
    {"Month": "Feb", "Campaign": "Luxe Dining & Valentine's Rewards", "Pillar": "Digital Commerce", "Partners": "Zomato, Swiggy Dineout, Taj/ITC", "Target Segment": "Urban & Mass Affluent", "Objective": "Credit Usage & Frequency", "Base Txns (L)": 2.55, "Avg Ticket (₹)": 4800},
    {"Month": "Mar", "Campaign": "Advance Tax & Wealth Miles", "Pillar": "Merchant Acquisition", "Partners": "Tax Portals, Wealth & Insurance Co-Brands", "Target Segment": "Founders, CXOs & Professionals", "Objective": "Spend Growth & Fee Waiver", "Base Txns (L)": 0.60, "Avg Ticket (₹)": 65000},
    {"Month": "Apr", "Campaign": "Summer Rail & Getaway Sprint", "Pillar": "Travel", "Partners": "IRCTC Executive, Yatra, Airlines", "Target Segment": "Family Affluent & Tier-2", "Objective": "Multi-Channel Travel Spend", "Base Txns (L)": 1.75, "Avg Ticket (₹)": 11000},
    {"Month": "May", "Campaign": "Luxe Fashion & Quick-Com Fest", "Pillar": "Digital Commerce", "Partners": "Myntra Luxe, Swiggy Instamart, Amazon", "Target Segment": "Digital Wealth Creators", "Objective": "E-Com Share Capture", "Base Txns (L)": 3.04, "Avg Ticket (₹)": 5500},
    {"Month": "Jun", "Campaign": "Bharat QR + RuPay UPI Super-Drive", "Pillar": "Bharat Segment", "Partners": "UPI-Linked CC (>₹2K Clinics/Boutiques QR)", "Target Segment": "Bharat Affluent & SME Owners", "Objective": "Merchant Acceptance & UPI Velocity", "Base Txns (L)": 5.50, "Avg Ticket (₹)": 3200},
    {"Month": "Jul", "Campaign": "Monsoon Tech & Prime Sale", "Pillar": "Digital Commerce", "Partners": "Amazon Prime Day, Flipkart Big Savings", "Target Segment": "Tech Professionals", "Objective": "High-Ticket E-Com & EMI", "Base Txns (L)": 1.60, "Avg Ticket (₹)": 18500},
    {"Month": "Aug", "Campaign": "Independence Resort & Co-Brand Launch", "Pillar": "Travel", "Partners": "Airline Partners & Luxury Co-Brand", "Target Segment": "HNIs, UHNIs & Global Pros", "Objective": "New Active Cards & Stay Spend", "Base Txns (L)": 1.21, "Avg Ticket (₹)": 24000},
    {"Month": "Sep", "Campaign": "Pre-Festive Bharat Merchant QR Drive", "Pillar": "Merchant Acquisition", "Partners": "QR + RuPay Soundbox (>₹2K Appliances)", "Target Segment": "Bharat Affluent & Tier-2/3", "Objective": "Merchant Acceptance (+25K QRs)", "Base Txns (L)": 4.00, "Avg Ticket (₹)": 4500},
    {"Month": "Oct", "Campaign": "Great Festive E-Com Mega-Scale", "Pillar": "Digital Commerce", "Partners": "Flipkart BBD, Amazon GIF, Myntra", "Target Segment": "All Sovereign Cohorts", "Objective": "Peak Spend & Wallet Flip", "Base Txns (L)": 4.90, "Avg Ticket (₹)": 14000},
    {"Month": "Nov", "Campaign": "Diwali Jewellery & Wedding Travel", "Pillar": "Merchant Acquisition", "Partners": "MakeMyTrip, Yatra & Luxury Jewellery QR/POS", "Target Segment": "HNIs & Wedding Families", "Objective": "Ultra-High Ticket Spend", "Base Txns (L)": 2.28, "Avg Ticket (₹)": 28000},
    {"Month": "Dec", "Campaign": "Year-End Global Holidays & Milestone", "Pillar": "Travel", "Partners": "Intl Airlines, MMT, Zomato, Swiggy, UPI Intl", "Target Segment": "Global Professionals & Founders", "Objective": "Cross-Border FX & Retention", "Base Txns (L)": 3.15, "Avg Ticket (₹)": 16000},
]


def get_fresh_baseline() -> dict:
    return copy.deepcopy(BASELINE_RESULT)
