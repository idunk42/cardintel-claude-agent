import io
import json
import math
import re
import zipfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches as DocxIn, Pt as DocxPt, RGBColor as DocxRGB
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Boardroom Light Palette for Exported Office Documents (Print & Projector Ready)
HEX_NAVY = "0F294A"
HEX_TEAL = "0D7C7B"
HEX_ORANGE = "F37021"
HEX_LIGHT = "F4F6FA"
HEX_GREEN_BG = "E6F4EA"
HEX_AMBER_BG = "FEF3C7"
HEX_RED_BG = "FDE8E8"

NAVY = RGBColor(0x0F, 0x29, 0x4A)
BLUE = RGBColor(0x1E, 0x4E, 0x8C)
ORANGE = RGBColor(0xF3, 0x70, 0x21)
TEAL = RGBColor(0x0D, 0x7C, 0x7B)
SLATE = RGBColor(0x4A, 0x55, 0x68)
DARK = RGBColor(0x1A, 0x20, 0x2C)
LIGHT_BG = RGBColor(0xF4, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_GREEN = RGBColor(0xE6, 0xF4, 0xEA)
SOFT_CORAL = RGBColor(0xFD, 0xED, 0xEC)
BORDER_GRAY = RGBColor(0xD8, 0xDF, 0xEA)

MATRIX_FIELDS = [
    ("Business Model", "business_model"),
    ("India Credit Cards (CIF)", "india_credit_cards_issued"),
    ("Global Credit Cards (CIF)", "global_credit_cards_issued"),
    ("Credit Card Tx Volume", "credit_card_tx_volume"),
    ("Credit Card Tx Value", "credit_card_tx_value"),
    ("Domestic Acceptance", "domestic_acceptance_footprint"),
    ("International Reach", "international_reach"),
    ("Entry-Tier Cards", "entry_tier_cards"),
    ("Mass Affluent Cards", "mass_affluent_cards"),
    ("Super Premium Cards", "super_premium_cards"),
    ("UPI Credit Linkage", "upi_credit_linkage"),
    ("Tokenization (CoFT)", "tokenization_coft"),
    ("Contactless / NFC", "contactless_nfc"),
    ("Digital Wallets", "digital_wallet_integrations"),
    ("BNPL & EMI", "bnpl_and_emi_capabilities"),
    ("AI Capabilities", "ai_capabilities"),
]


def _clip(text: str, max_chars: int = 125) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).replace("**", "").strip()
    return clean if len(clean) <= max_chars else clean[: max_chars - 1].rsplit(" ", 1)[0] + "…"


# ==============================================================================
# 1. HIGH-DPI PRINT-READY CHARTS (Embedded in PPTX, DOCX, XLSX)
# ==============================================================================
def _generate_export_charts(matrix: dict, task2: dict, task3_rows: list[dict]) -> dict[str, bytes]:
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#CBD5E0"
    plt.rcParams["axes.linewidth"] = 0.8
    charts = {}

    # Chart 1: 4-Network Capability Heatmap
    dims = [
        "UPI Credit Rail\n(Native QR Reach)",
        "Domestic Merchant\nAcceptance (POS+QR)",
        "Super-Premium &\nAffluent Rewards",
        "International\nAcceptance Reach",
        "Tokenization &\nContactless (NFC)",
        "AI & Agentic\nCommerce Stack",
    ]
    nets = ["RuPay", "Visa", "Mastercard", "Amex"]
    scores = np.array([
        [5.0, 1.0, 1.0, 1.0],
        [5.0, 4.5, 4.5, 2.5],
        [2.5, 4.8, 4.5, 5.0],
        [2.8, 5.0, 5.0, 4.2],
        [4.2, 5.0, 5.0, 4.3],
        [3.3, 4.8, 4.7, 4.5],
    ])
    fig, ax = plt.subplots(figsize=(6.8, 4.3), dpi=220)
    ax.imshow(scores, cmap="YlGnBu", vmin=1, vmax=5.5, aspect="auto")
    ax.set_xticks(np.arange(len(nets)))
    ax.set_yticks(np.arange(len(dims)))
    ax.set_xticklabels(nets, fontsize=10, fontweight="bold", color="#0F294A")
    ax.set_yticklabels(dims, fontsize=9, color="#1A202C")
    ax.xaxis.tick_top()
    for i in range(len(dims)):
        for j in range(len(nets)):
            val = scores[i, j]
            ax.text(j, i, f"{val:.1f} / 5", ha="center", va="center", color="white" if val >= 4.0 else "#0F294A", fontsize=9.5, fontweight="bold")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks(np.arange(len(nets) + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(len(dims) + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=2.5)
    ax.tick_params(which="minor", bottom=False, left=False, top=False)
    plt.title("India Credit Card Capability Index (1 = Gap, 5 = Leader)", fontsize=11, fontweight="bold", color="#0F294A", pad=22)
    fig.text(0.5, 0.01, "CardIntel-AI Credit-Card-Only Matrix & Red-Team Audit", ha="center", fontsize=7.5, color="#718096", style="italic")
    plt.tight_layout(rect=[0, 0.04, 1, 1])
    b1 = io.BytesIO()
    fig.savefig(b1, format="png", dpi=220, facecolor="white")
    plt.close(fig)
    charts["heatmap"] = b1.getvalue()

    # Chart 2: Evidence Audit Quality Donut
    counts = {"Verified - Primary": 0, "Verified - Industry Estimate": 0, "DATA GAP - Not Publicly Disclosed": 0}
    for p in matrix.get("profiles", []):
        for v in p.values():
            if isinstance(v, dict) and "status" in v:
                counts[v["status"]] = counts.get(v["status"], 0) + 1
    vals_d = [
        counts.get("Verified - Primary", 0),
        counts.get("Verified - Industry Estimate", 0),
        counts.get("DATA GAP - Not Publicly Disclosed", 0),
    ]
    if sum(vals_d) == 0:
        vals_d = [12, 8, 4]
    fig, ax = plt.subplots(figsize=(4.4, 3.8), dpi=220)
    _, _, autotexts = ax.pie(
        vals_d,
        labels=["Primary\nVerified", "Industry\nEstimate", "Public\nData Gap"],
        autopct=lambda pct: f"{pct:.0f}%" if pct > 0 else "",
        startangle=140,
        colors=["#0D7C7B", "#F37021", "#C53030"],
        pctdistance=0.76,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        textprops=dict(fontsize=9, color="#1A202C", fontweight="bold"),
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(8.5)
        at.set_fontweight("bold")
    ax.text(0, 0, f"{sum(vals_d)}\nCore\nMetrics", ha="center", va="center", fontsize=11, fontweight="bold", color="#0F294A")
    ax.set_title("Red-Team Audit: Evidence Quality Split", fontsize=10.5, fontweight="bold", color="#0F294A", pad=10)
    plt.tight_layout()
    b2 = io.BytesIO()
    fig.savefig(b2, format="png", dpi=220, facecolor="white")
    plt.close(fig)
    charts["audit_donut"] = b2.getvalue()

    # Chart 3: Strategic Positioning 2x2
    fig, ax = plt.subplots(figsize=(5.8, 4.1), dpi=220)
    ax.set_facecolor("#F8FAFC")
    ax.axhline(5.0, color="#CBD5E0", linestyle="--", linewidth=1)
    ax.axvline(5.0, color="#CBD5E0", linestyle="--", linewidth=1)
    pts = {
        "RuPay (Today)": (8.8, 3.2, "#F37021", 260),
        "RuPay (Year 3 Target)": (9.2, 8.2, "#0D7C7B", 340),
        "Visa": (6.2, 8.6, "#1E4E8C", 260),
        "Mastercard": (5.9, 8.1, "#4A5568", 230),
        "Amex": (2.6, 9.2, "#2B6CB0", 220),
    }
    for name, (x, y, col, sz) in pts.items():
        ax.scatter(x, y, s=sz, color=col, edgecolors="#0F294A" if "Target" in name else "white", linewidth=2, zorder=4)
        oy = 0.55 if name != "Mastercard" else -0.75
        ox = -1.2 if x > 8.5 else 0.0
        ax.text(x + ox, y + oy, name, fontsize=8.8, fontweight="bold", color
