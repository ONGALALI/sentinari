"""§79 — 5-Stage (15-Indicator) R&D Progression Engine & 10-Section Research Paper.

Drives both:
1. "New pattern recognition in progress" (0% -> 100% across 5 stages / 15 indicators)
   in the Pattern Discovery workspace, and
2. The published 10-section R&D paper (front matter, benefits, introduction, methodology,
   assessment, global PESTEL, recommendations, conclusions, analytics, references).
   The five workflow stages / fifteen indicators remain a separate progress measure.
"""

from __future__ import annotations

import html as _html
import ast
import json
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any

from . import assessment_math as am
from .assessment_math import DIMENSIONS, LEVEL_BANDS, WEIGHTS, evaluate_pattern_matrix
from .llm_gateway import LLMGatewayError, get_gateway
from .pattern_report import _citation_items_for_pattern, _citations_for_pattern, _load_fields
from .pattern_store import _connect as _store_connect, ensure_pattern_store, get_pattern, get_pattern_graph
from .text_pdf import build_pdf_bytes

RD_STAGES: list[dict[str, Any]] = [
    {
        "stage": 1,
        "key": "front_matter",
        "name": "1. Front Matter",
        "short_name": "Front Matter",
        "indicators": [
            {"key": "title", "label": "Title (R&D Objective)"},
            {"key": "abstract", "label": "Abstract (150–250 words)"},
            {"key": "keywords", "label": "Keywords (4–6 terms)"},
        ],
    },
    {
        "stage": 2,
        "key": "introduction_framework",
        "name": "2. Introduction & Framework",
        "short_name": "Intro & Framework",
        "indicators": [
            {"key": "problem_statement", "label": "Problem Statement & Hypothesis"},
            {"key": "literature_review", "label": "Background / Literature Review"},
            {"key": "objectives", "label": "Measurable Objectives & Benefits"},
        ],
    },
    {
        "stage": 3,
        "key": "methodology_design",
        "name": "3. Methodology & System Design",
        "short_name": "Methodology & Design",
        "indicators": [
            {"key": "system_architecture", "label": "System Architecture / Conceptual Design"},
            {"key": "technical_specifications", "label": "Technical Specifications"},
            {"key": "implementation_process", "label": "Development / Implementation Process"},
        ],
    },
    {
        "stage": 4,
        "key": "testing_evaluation",
        "name": "4. Theoretical Testing, Results & Evaluation",
        "short_name": "Testing & Results",
        "indicators": [
            {"key": "experimental_setup", "label": "Experimental Setup / Testbed"},
            {"key": "data_analysis_results", "label": "Data Analysis & Matrix Results"},
            {"key": "discussion", "label": "Discussion & Benchmark Comparison"},
        ],
    },
    {
        "stage": 5,
        "key": "back_matter",
        "name": "5. Back Matter",
        "short_name": "Back Matter",
        "indicators": [
            {"key": "conclusion", "label": "Conclusion & Viability"},
            {"key": "future_scope", "label": "Future Scope & Scaling"},
            {"key": "references_appendices", "label": "References & Appendices"},
        ],
    },
]

TOTAL_INDICATORS = 15

# Published-paper structure. Workflow stages remain five stages / fifteen indicators;
# these numbered sections organise the final research document independently.
REPORT_SECTION_ORDER = {
    "front_matter": 1,
    "benefits": 2,
    "introduction": 3,
    "methodology": 4,
    "assessment": 5,
    "pestel": 6,
    "recommendations": 7,
    "conclusions": 8,
    "analytics": 9,
    "references": 10,
}

_PAPER_CSS = """
  /* Interactive Educational Tooltips & Pop-up Tags */
  .eng-tag {
    position: relative;
    display: inline-block;
    border-bottom: 1.5px dotted #6366f1;
    cursor: help;
    font-weight: 600;
    color: #1e293b;
    padding: 0 2px;
    border-radius: 3px;
    transition: all 0.15s ease;
  }
  .eng-tag:hover {
    background: #eef2ff;
    color: #312e81;
    border-bottom-color: #4338ca;
    border-bottom-style: solid;
  }
  .eng-badge-tag {
    cursor: help;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
  }
  .eng-badge-tag:hover {
    transform: translateY(-1px);
    box-shadow: 0 2px 6px rgba(99, 102, 241, 0.2);
  }
  #engTooltipModal {
    position: absolute;
    display: none;
    max-width: 320px;
    background: #0f172a;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px 14px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.3);
    z-index: 999999;
    font-size: 12px;
    line-height: 1.5;
    pointer-events: none;
    transition: opacity 0.15s ease;
  }
  #engTooltipModal .tt-header {
    display: flex;
    align-items: center;
    gap: 6px;
    font-weight: 700;
    font-size: 13px;
    color: #38bdf8;
    margin-bottom: 4px;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 4px;
  }
  #engTooltipModal .tt-body {
    color: #e2e8f0;
  }
  #engTooltipModal .tt-role {
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px dashed #334155;
    font-size: 11px;
    color: #94a3b8;
    font-style: italic;
  }

  /* Theoretical Engineering Workbench */
  .eng-step-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; box-shadow: 0 1px 2px rgba(15,23,42,0.03); }
  .eng-step-head { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; border-bottom: 1px solid #f1f5f9; padding-bottom: 8px; }
  .eng-step-num { font-weight: 800; font-size: 11px; background: #fef3c7; color: #92400e; border: 1px solid #fde68a; padding: 2px 8px; border-radius: 999px; }
  .eng-step-title { font-weight: 700; font-size: 13.5px; color: #0f172a; }
  .eng-step-body { font-size: 13px; line-height: 1.65; color: #334155; white-space: pre-wrap; word-break: break-word; overflow-wrap: break-word; padding: 2px 0; margin: 0; }

  /* Parameter Guide Card & Math Legend */
  .param-guide-card { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 14px; padding: 18px 20px; margin: 18px 0; box-shadow: 0 1px 3px rgba(15,23,42,0.04); }
  .param-guide-header { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid #f1f5f9; }
  .guide-icon { font-size: 24px; line-height: 1; }
  .guide-title { font-weight: 700; font-size: 14px; color: #0f172a; }
  .guide-subtitle { font-size: 12px; color: #64748b; margin-top: 2px; line-height: 1.5; }
  .param-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .param-card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 10px 12px; }
  .param-badge { display: inline-block; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-bottom: 5px; font-family: Consolas, monospace; }
  .badge-blue { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; }
  .badge-indigo { background: #eef2ff; color: #4338ca; border: 1px solid #c7d2fe; }
  .badge-purple { background: #faf5ff; color: #7e22ce; border: 1px solid #e9d5ff; }
  .badge-emerald { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
  .badge-amber { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
  .badge-cyan { background: #ecfeff; color: #0e7490; border: 1px solid #a5f3fc; }
  .badge-teal { background: #f0fdfa; color: #0f766e; border: 1px solid #99f6e4; }
  .badge-rose { background: #fff1f2; color: #be123c; border: 1px solid #fecdd3; }
  .param-desc { font-size: 11.5px; line-height: 1.5; color: #475569; margin: 0; }
  .band-legend-strip { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding-top: 10px; border-top: 1px solid #f1f5f9; font-size: 11.5px; }
  .band-legend-title { font-weight: 700; color: #334155; }
  .band-chip { padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 600; display: inline-flex; align-items: center; gap: 4px; }
  .chip-level-1 { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
  .chip-level-2 { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
  .chip-level-3 { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }

  /* 7-Dimension Assessment Matrix: Minimalist Thin Row Line Separation (No Block/Table Box) */
  .assessment-matrix-wrap { margin-top: 18px; border: none; background: transparent; }
  .rubric-table { width: 100%; border-collapse: collapse; border: none; margin: 12px 0; font-size: 12px; line-height: 1.55; }
  .rubric-table th { padding: 10px 8px; font-weight: 700; text-align: left; border-top: 1px solid #cbd5e1; border-bottom: 1.5px solid #0f172a; border-left: none; border-right: none; background: transparent; color: #0f172a; }
  .rubric-table td { padding: 14px 8px; vertical-align: top; border-top: none; border-left: none; border-right: none; border-bottom: 1px solid #e2e8f0; background: transparent; }
  .rubric-dim-head { font-weight: 700; font-size: 13px; color: #0f172a; margin-bottom: 3px; }
  .rubric-dim-scores { font-size: 11px; color: #64748b; line-height: 1.4; }
  .rubric-active-high { color: #065f46; font-weight: 600; background: rgba(16, 185, 129, 0.05) !important; border: none !important; border-bottom: 1px solid #e2e8f0 !important; }
  .rubric-active-med { color: #92400e; font-weight: 600; background: rgba(245, 158, 11, 0.05) !important; border: none !important; border-bottom: 1px solid #e2e8f0 !important; }
  .rubric-active-low { color: #334155; background: transparent !important; border: none !important; border-bottom: 1px solid #e2e8f0 !important; }
  .active-badge-tag { display: inline-block; font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.5px; padding: 2px 6px; border-radius: 4px; margin-bottom: 4px; }
  .active-tag-high { background: #10b981; color: #fff; }
  .active-tag-med { background: #f59e0b; color: #fff; }
  .active-tag-low { background: #64748b; color: #fff; }
  .overall-impact-badge { font-weight: 700; font-size: 12px; padding: 4px 12px; border-radius: 999px; }
  .overall-high { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
  .overall-med { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
  .overall-low { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }

  /* Measured dimension card (replaces black box) */
  .measured-card { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 14px 16px; margin: 12px 0; }
  .measured-card-title { font-weight: 700; font-size: 12.5px; color: #0f172a; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.8px; }
  .measured-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; }
  .measured-item { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px 10px; font-size: 11.5px; }
  .measured-item-head { display: flex; justify-content: space-between; font-weight: 700; color: #1e293b; margin-bottom: 4px; }

  /* Section 2: Benefits Cards */
  .benefits-grid { display: flex; flex-direction: column; gap: 12px; margin-top: 14px; }
  .benefit-card { display: flex; gap: 14px; background: #ffffff; border: 1px solid #e2e8f0; border-left: 4px solid #10b981; border-radius: 10px; padding: 14px 18px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); align-items: flex-start; }
  .benefit-num { font-weight: 800; font-size: 16px; color: #000000; min-width: 24px; text-align: left; line-height: 1.4; }
  .benefit-body { flex: 1; min-width: 0; font-size: 13.5px; line-height: 1.65; color: #1e293b; }

  :root { color-scheme: light; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: #f1f5f9; color: #1e293b; }
  .wrap { max-width: 980px; margin: 0 auto; padding: 24px 22px 60px; }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 24px 26px; margin-top: 18px; box-shadow: 0 1px 3px rgba(15,23,42,0.05); word-break: break-word; overflow-wrap: anywhere; }
  .head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; border-bottom: 1px solid #f1f5f9; padding-bottom: 20px; margin-bottom: 20px; }
  .badge { display: inline-block; font-size: 11px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; background: #eef2ff; color: #4338ca; padding: 4px 12px; border-radius: 8px; }
  h1 { font-size: 25px; margin: 12px 0 0; letter-spacing: -0.4px; line-height: 1.3; }
  .pid { font-family: Consolas, monospace; font-size: 12px; background: #f8fafc; border: 1px solid #e2e8f0; padding: 4px 10px; border-radius: 6px; white-space: nowrap; }
  .label { font-size: 11px; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase; color: #64748b; margin: 14px 0 6px; }
  .abstract { font-style: italic; font-family: Georgia, serif; font-size: 14px; line-height: 1.75; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px 20px; text-align: justify; }
  .hyp-box { background: #eef2ff; border-left: 4px solid #4f46e5; border-radius: 10px; padding: 14px 18px; margin: 10px 0 14px; font-size: 13.5px; line-height: 1.7; color: #1e1b4b; }
  h3.sec { font-size: 18px; border-left: 4px solid #4f46e5; padding-left: 12px; margin: 0 0 16px; color: #0f172a; }
  h4.pestel-dimension { font-size: 14px; text-transform: none; letter-spacing: 0; color: #0f766e; margin: 18px 0 8px; }
  h5.pestel-field { font-size: 12.5px; font-weight: 700; color: #475569; margin: 10px 0 4px; }
  h4.subsec { font-size: 13.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; color: #334155; margin: 18px 0 8px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  h4.subsec .ind-tag { font-size: 10.5px; background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; padding: 1px 7px; border-radius: 999px; font-family: Consolas, monospace; }
  p.body { font-size: 13px; line-height: 1.7; white-space: pre-wrap; margin: 0 0 10px; color: #334155; word-break: break-word; overflow-wrap: anywhere; }
  .step-list { margin: 8px 0 14px 20px; padding: 0; line-height: 1.7; font-size: 13px; color: #334155; word-break: break-word; overflow-wrap: anywhere; }
  .step-list li { margin-bottom: 6px; }
  .kw-list { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
  .kw-pill { font-size: 12px; font-weight: 600; background: #eef2ff; color: #3730a3; border: 1px solid #c7d2fe; padding: 4px 11px; border-radius: 999px; }
  .stage-strip { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-top: 14px; }
  .stage-box { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 8px 10px; font-size: 11.5px; }
  .stage-box.done { background: #f0fdf4; border-color: #86efac; color: #14532d; }
  .stage-box b { display: block; font-size: 12px; margin-bottom: 2px; }
  .arch-flow { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; background: #0f172a; color: #f8fafc; padding: 16px 18px; border-radius: 12px; margin: 10px 0 14px; font-family: Consolas, monospace; font-size: 12px; }
  .arch-node { background: #1e293b; border: 1px solid #38bdf8; color: #e0f2fe; padding: 8px 12px; border-radius: 8px; font-weight: 600; }
  .arch-arrow { color: #38bdf8; font-weight: 800; font-size: 15px; }
  .katexbox { background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 12px; padding: 12px 18px; text-align: center; overflow-x: auto; margin: 10px 0; max-width: 100%; box-shadow: 0 1px 3px rgba(0,0,0,0.03); }
  .katexbox .katex-display { margin: 6px 0; font-size: 0.96em; overflow-x: auto; overflow-y: hidden; }
  .katexbox .katex { color: #0f172a !important; font-weight: 700 !important; }
  .katexbox .katex .mord, .katexbox .katex .mbin, .katexbox .katex .mrel, .katexbox .katex .minner { color: #0f172a !important; font-weight: 700 !important; }
  .katex-error { color: #0f172a !important; font-weight: 700 !important; background: #f1f5f9; padding: 4px 8px; border-radius: 4px; font-family: Consolas, monospace; }
  .katexbox .katex-display { margin: 6px 0; overflow-x: auto; overflow-y: hidden; }
  .computed { font-family: Consolas, 'Courier New', monospace; font-size: 12px; background: #0f172a; color: #a5f3fc; border-radius: 12px; padding: 16px 18px; overflow-x: auto; line-height: 1.65; white-space: pre-wrap; }
  .computed .k { color: #fbbf24; }
  .computed .c { color: #64748b; }
  table.calc { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 12px; font-family: Consolas, monospace; border: none; }
  table.calc th, table.calc td { border-top: none; border-left: none; border-right: none; border-bottom: 1px solid #e2e8f0; padding: 7px 10px; text-align: right; }
  table.calc th { border-top: 1px solid #cbd5e1; border-bottom: 1.5px solid #0f172a; background: transparent; font-weight: 700; color: #0f172a; }
  table.calc td:first-child, table.calc th:first-child { text-align: left; }
  .band-1 { color: #64748b; } .band-2 { color: #b45309; font-weight: 700; } .band-3 { color: #15803d; font-weight: 700; }
  .cite-keys { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 10px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 10px 14px; }
  .cite-key { font-family: Consolas, monospace; font-size: 11.5px; font-weight: 700; background: #eef2ff; color: #4338ca; border: 1px solid #c7d2fe; padding: 2px 8px; border-radius: 6px; text-decoration: none; }
  .cite-key:hover { background: #e0e7ff; }
  a.inline-cite { font-family: Consolas, monospace; font-size: 12px; font-weight: 700; color: #4338ca; background: #eef2ff; padding: 1px 5px; border-radius: 4px; text-decoration: none; margin: 0 1px; }
  a.inline-cite:hover { text-decoration: underline; background: #e0e7ff; }
  ul.benefits { list-style: none; padding: 0; margin: 0; }
  ul.benefits li { display: flex; gap: 10px; font-size: 13.5px; line-height: 1.65; margin: 8px 0; color: #334155; }
  ul.benefits li::before { content: "\\2022"; color: #4f46e5; font-size: 18px; line-height: 1.2; }
  /* Appendix entries must remain a single normal text flow: flex children split inline citation links into a far-right column. */
  ul.appendix-list { list-style: none; padding: 0; margin: 0; }
  ul.appendix-list li { display: block; position: relative; padding-left: 18px; font-size: 13.5px; line-height: 1.65; margin: 8px 0; color: #334155; overflow-wrap: anywhere; }
  ul.appendix-list li::before { content: "\\2022"; position: absolute; left: 0; top: 0; color: #4f46e5; font-size: 18px; line-height: 1.2; }
  ul.appendix-list a.inline-cite { display: inline; white-space: nowrap; vertical-align: baseline; }
  .bib-toggle { width: 100%; display: flex; justify-content: space-between; align-items: center; background: #f8fafc; border: 0; border-bottom: 1px solid #e2e8f0; font: inherit; font-weight: 700; font-size: 15px; padding: 16px 20px; cursor: pointer; text-align: left; }
  .bib-toggle:hover { background: #f1f5f9; }
  .bib-item { display: flex; gap: 12px; padding: 10px 16px; font-size: 12.5px; align-items: flex-start; }
  .bib-item + .bib-item { border-top: 1px solid #f1f5f9; }
  .bib-num { font-weight: 700; color: #000000; font-size: 13px; min-width: 24px; text-align: left; line-height: 1.5; font-family: inherit; }
  .bib-content { flex: 1; min-width: 0; }
  .bib-ref { font-family: Georgia, serif; text-align: left; line-height: 1.6; color: #1e293b; margin: 0 0 4px 0; word-break: break-word; overflow-wrap: anywhere; font-size: 12.5px; }
  .bib-ref a { color: #2563eb; text-decoration: none; font-family: Consolas, monospace; font-size: 11.5px; word-break: break-all; }
  .bib-ref a:hover { text-decoration: underline; }
  .bib-role { font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; background: #f0fdf4; color: #166534; border: 1px solid #bbf7d0; padding: 2px 7px; border-radius: 999px; font-family: system-ui, sans-serif; display: inline-block; }
  .chartbox { position: relative; height: 360px; margin-top: 10px; }
  .chart-note { font-size: 11.5px; color: #64748b; margin-top: 8px; line-height: 1.6; }
  .graphs-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 22px; margin-top: 14px; }
  .graph-panel { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 18px 20px; }
  .sdrow { margin: 11px 0; }
  .sdhead { display: flex; justify-content: space-between; font-size: 11.5px; font-weight: 700; letter-spacing: 0.6px; text-transform: uppercase; color: #475569; margin-bottom: 5px; }
  .sdhead .val { font-family: Consolas, monospace; color: #0f172a; }
  .track { height: 9px; background: #e2e8f0; border-radius: 999px; overflow: hidden; border: 1px solid #cbd5e1; }
  .fill { height: 100%; background: linear-gradient(90deg, #6366f1, #4f46e5); border-radius: 999px; }
  .band { font-size: 10px; font-weight: 700; padding: 1px 7px; border-radius: 6px; background: #f1f5f9; color: #64748b; margin-left: 8px; letter-spacing: 0.4px; }
  .top-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
  .top-btn { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 8px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; text-decoration: none; cursor: pointer; }
  .top-btn:hover { background: #f8fafc; border-color: #94a3b8; }
  .top-btn.primary { background: #4f46e5; color: #fff; border-color: #4f46e5; }
  .foot { font-size: 11.5px; color: #94a3b8; margin-top: 20px; text-align: center; line-height: 1.7; }
  /* Dialectical Source-by-Source Thesis Evaluation Table */
  .dialectical-table { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 12.5px; }
  .dialectical-table th { background: #0f172a; color: #f8fafc; text-align: left; padding: 10px 12px; font-weight: 700; font-size: 11.5px; letter-spacing: 0.4px; }
  .dialectical-table td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; vertical-align: top; line-height: 1.55; color: #1e293b; }
  .dialectical-table tr:nth-child(even) td { background: #f8fafc; }
  .stance-badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap; }
  .stance-support { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
  .stance-qualify { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
  .stance-oppose { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
  @media print {
    body { background: #fff !important; position: relative !important; font-size: 11pt !important; }
    .wrap { max-width: none !important; width: 100% !important; margin: 0 !important; padding: 0 !important; }
    .card { box-shadow: none !important; border: 1px solid #cbd5e1 !important; break-inside: auto !important; page-break-inside: auto !important; margin-top: 14px !important; margin-bottom: 14px !important; }
    .subsec, h3.sec { break-after: avoid !important; page-break-after: avoid !important; }
    .rubric-table, table.calc, .dialectical-table { break-inside: auto !important; page-break-inside: auto !important; }
    tr { break-inside: avoid !important; page-break-inside: avoid !important; }
    thead { display: table-header-group !important; }
    .chartbox { height: 260px !important; break-inside: avoid !important; }
    .graph-panel { break-inside: avoid !important; }
    .top-actions { display: none !important; }
    .automated-hypothesis-panel { break-inside: avoid !important; page-break-inside: avoid !important; }
    .decision-stamp-box, #hypothesisDecisionStamp { break-inside: avoid !important; page-break-inside: avoid !important; }
    .param-guide-card { break-inside: avoid !important; }
    .eng-step-card { break-inside: avoid !important; }
    

    /* Keep print/PDF-to-Word layout clean without CSS blur filters */
    .code-box-wrap { display: none !important; }


  }

"""


def _cite_key(index: int) -> str:
    return f"[{index}]"


def _llm_json(messages: list[dict[str, str]], max_tokens: int) -> dict[str, Any]:
    import logging
    import time
    started = time.perf_counter()
    try:
        response_text = get_gateway().chat(messages, temperature=0.2, max_tokens=max_tokens)
    finally:
        logging.getLogger("sentinari.rd_paper").info(
            "R&D LLM request completed in %.2fs (max_tokens=%s)",
            time.perf_counter() - started, max_tokens,
        )
    text = response_text
    text = str(text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("Model did not return a JSON object.")
    candidate = text[start : end + 1]
    try:
        return json.loads(candidate, strict=False)
    except Exception:
        fixed = re.sub(r'\\(?![/\"\\bfnrt]|u[0-9a-fA-F]{4})', r'\\\\', candidate)
        return json.loads(fixed, strict=False)




def _canonical_latex() -> str:
    return (
        r"\begin{aligned}"
        r"\text{SD}_{i}(\%) &= \left(\frac{W_{i}\cdot S_{i}(x)}{\sum_{j=1}^{n}W_{j}\cdot S_{j}(x)}\right)\times 100\% \\[3pt]"
        r"G_{i}(x) &= A_{i}\cdot\exp\!\left(-\frac{(x-\mu_{i})^{2}}{2\sigma_{i}^{2}}\right) \qquad \text{NSIS} = \sum_{j=1}^{n} W_{j}\cdot S_{j}(x)"
        r"\end{aligned}"
    )


def _computed_formalism_latex(evaluation: dict[str, Any]) -> str:
    x = evaluation.get("x_levels") or {}
    s = evaluation.get("s_scores") or {}
    sd = evaluation.get("sd_percent") or {}
    nsis = float(evaluation.get("nsis") or 0.0)
    dims = evaluation.get("dimensions") or DIMENSIONS
    x_vals = r",\; ".join(f"{float(x.get(d, 0)):.2f}" for d in dims)
    s_vals = r",\; ".join(f"{float(s.get(d, 0)):.3f}" for d in dims)
    sd_vals = r",\; ".join(fr"{float(sd.get(d, 0)):.1f}\%" for d in dims)
    return (
        r"\begin{aligned}"
        + r"\text{NSIS} &= \sum_{j=1}^{7} W_{j}\cdot S_{j}(x) = " + f"{nsis:.4f}" + r" \\[3pt]"
        + r"\mathbf{x} &= \left[" + x_vals + r"\right] \\[3pt]"
        + r"\mathbf{S}(x) &= \left[" + s_vals + r"\right] \\[3pt]"
        + r"\mathbf{SD}(\%) &= \left[" + sd_vals + r"\right]"
        + r"\end{aligned}"
    )


def _parse_rd_json(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {}


def _is_indicator_done(stage_key: str, ind_key: str, rd_data: dict[str, Any]) -> bool:
    sec = rd_data.get(stage_key)
    if not isinstance(sec, dict):
        return False
    val = sec.get(ind_key)
    if isinstance(val, list):
        return len(val) > 0
    if isinstance(val, dict):
        return bool(val)
    return len(str(val or "").strip()) >= 15


def evaluate_rd_indicators(
    pattern: dict[str, Any] | None = None,
    rd_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate a pattern's progress across the 5 R&D Stages (15 indicators)."""
    if rd_data is None:
        rd_data = _parse_rd_json((pattern or {}).get("rd_indicators_json"))

    stages_out: list[dict[str, Any]] = []
    completed_total = 0
    first_incomplete_stage = 5
    found_incomplete = False

    for st in RD_STAGES:
        st_num = int(st["stage"])
        st_key = str(st["key"])
        ind_list: list[dict[str, Any]] = []
        st_done_count = 0
        for ind in st["indicators"]:
            ikey = str(ind["key"])
            done = _is_indicator_done(st_key, ikey, rd_data)
            if done:
                st_done_count += 1
                completed_total += 1
            ind_list.append(
                {
                    "key": ikey,
                    "label": str(ind["label"]),
                    "done": done,
                }
            )
        st_total = len(st["indicators"])
        st_done = st_done_count == st_total
        if not st_done and not found_incomplete:
            first_incomplete_stage = st_num
            found_incomplete = True
        stages_out.append(
            {
                "stage": st_num,
                "key": st_key,
                "name": str(st["name"]),
                "short_name": str(st["short_name"]),
                "completed": st_done_count,
                "total": st_total,
                "percent": round(100.0 * st_done_count / max(1, st_total), 1),
                "done": st_done,
                "indicators": ind_list,
            }
        )

    progress_pct = round(100.0 * completed_total / TOTAL_INDICATORS, 1)
    if completed_total >= TOTAL_INDICATORS:
        stage_label = "All 5 R&D Stages Complete (15/15 indicators)"
    else:
        active_st = RD_STAGES[first_incomplete_stage - 1]
        stage_label = f"Developing {active_st['name']} ({completed_total}/{TOTAL_INDICATORS} indicators)"

    return {
        "completed_indicators": completed_total,
        "total_indicators": TOTAL_INDICATORS,
        "progress_pct": progress_pct,
        "current_stage": first_incomplete_stage,
        "stage_label": stage_label,
        "stages": stages_out,
    }


def _ensure_abstract_word_range(text: str, pattern: dict[str, Any], field_pretty: str, evaluation: dict[str, Any]) -> str:
    """Keep generated abstract prose, or provide a transparent status summary."""
    words = text.split()
    if 150 <= len(words) <= 250:
        return text
    stmt = str(pattern.get("statement") or "").strip()
    title = str(pattern.get("title") or "").strip()
    del field_pretty, evaluation
    statement = f" The pattern record describes: {stmt}" if stmt else ""
    return (
        f"This report presents a preliminary review of the recorded pattern "
        f"“{title}.”{statement} The generated material is a research draft, not "
        "an independently verified finding. Its assessment-matrix scores are "
        "internal heuristic indicators; they do not establish causal effects, "
        "statistical significance, or a solution to an open problem. Source "
        "records are listed separately and must be checked for relevance and "
        "support before they are cited. No claim of an experiment, formal proof, "
        "peer review, or deployment is made unless that work is documented in "
        "the report with verifiable evidence. A valid conclusion requires a "
        "problem-specific method, relevant primary sources or data, and "
        "independent validation. Where these are absent, the result remains "
        "undetermined and the report should be treated as a starting point for "
        "further investigation, not as evidence that the stated challenge has "
        "been solved."
    )


RECOMMENDED_SOLUTIONS_FALLBACK = (
    "No thesis-relevant uploaded source was assessed as supporting the thesis, so an evidence-backed recommendation cannot be made from the current library; no cited recommendation was generated. Proposed recommendation methodology (not a research finding): verify source relevance, gather primary evidence for the thesis, and define a reproducible test before recommending an intervention."
)


def _is_thesis_relevant_source(item: dict[str, Any]) -> bool:
    relevance = str(item.get("relevance") or item.get("relevance_status") or "").strip().lower()
    return relevance in {"directly relevant", "partially relevant"}


def _is_supporting_source(item: dict[str, Any]) -> bool:
    stance = str(item.get("stance") or "").strip().lower()
    return _is_thesis_relevant_source(item) and stance in {
        "supports thesis",
        "supports",
        "supporting",
    }


_ASSESSED_STANCES = {
    "supports thesis",
    "supports",
    "supporting",
    "partially supports / qualifies",
    "does not support / contradicts thesis",
}


def _has_assessed_stance(item: dict[str, Any]) -> bool:
    return str(item.get("stance") or "").strip().lower() in _ASSESSED_STANCES


def _discussion_stance_tally(items: list[dict[str, Any]], cited_nums: set[int]) -> dict[str, int]:
    """Deterministic count of the sources actually cited in the discussion, by assessed stance."""
    tally = {"strengthen": 0, "qualify": 0, "challenge": 0}
    for item in items:
        if not (str(item.get("source_num") or "").isdigit() and int(item["source_num"]) in cited_nums):
            continue
        stance = str(item.get("stance") or "").strip().lower()
        if stance in {"supports thesis", "supports", "supporting"}:
            tally["strengthen"] += 1
        elif stance == "partially supports / qualifies":
            tally["qualify"] += 1
        elif stance == "does not support / contradicts thesis":
            tally["challenge"] += 1
    return tally


def _is_constructive_source(item: dict[str, Any]) -> bool:
    """Relevant sources that support OR qualify the thesis; usable as a basis for recommendations."""
    stance = str(item.get("stance") or "").strip().lower()
    return _is_thesis_relevant_source(item) and stance in {
        "supports thesis", "supports", "supporting", "partially supports / qualifies",
    }


def _constructive_source_nums(items: list[dict[str, Any]]) -> set[int]:
    return {
        int(item["source_num"])
        for item in items
        if _is_constructive_source(item) and str(item.get("source_num") or "").isdigit()
    }


def _supporting_source_nums(items: list[dict[str, Any]]) -> set[int]:
    return {
        int(item["source_num"])
        for item in items
        if _is_supporting_source(item) and str(item.get("source_num") or "").isdigit()
    }


def _relevant_source_nums(items: list[dict[str, Any]]) -> set[int]:
    return {
        int(item["source_num"])
        for item in items
        if _is_thesis_relevant_source(item) and str(item.get("source_num") or "").isdigit()
    }


def _limit_source_nums(source_nums: set[int], bibliography_size: int) -> set[int]:
    return {num for num in source_nums if 1 <= num <= bibliography_size}


_PESTEL_DIMENSIONS = [
    ("political", "Political"),
    ("economic", "Economic"),
    ("social", "Social"),
    ("technological", "Technological"),
    ("environmental", "Environmental"),
    ("legal", "Legal"),
]
_PESTEL_FIELD_LABELS = [
    ("global_implications", "Global implications"),
    ("implications_for_proposed_solution", "Implications for the proposed solution"),
    ("opportunities", "Opportunities"),
    ("risks_constraints", "Risks and constraints"),
    ("interactions", "Interactions with other PESTEL dimensions"),
]

def _parse_pestel_structure(raw: str) -> dict[str, dict[str, str]]:
    """Parse structured PESTEL output while accepting older plain-text reports."""
    value: Any = None
    text = str(raw or "").strip()
    if text:
        try:
            value = json.loads(text)
        except Exception:
            try:
                value = ast.literal_eval(text)
            except Exception:
                value = None
    if not isinstance(value, dict):
        return {}
    parsed: dict[str, dict[str, str]] = {}
    for key, _label in _PESTEL_DIMENSIONS:
        item = value.get(key)
        if isinstance(item, dict):
            parsed[key] = {str(k): str(v).strip() for k, v in item.items() if str(v).strip()}
        elif isinstance(item, str) and item.strip():
            parsed[key] = {"global_implications": item.strip()}
    return parsed

def _pestel_html(raw: str, citation_nums: set[int]) -> str:
    structured = _parse_pestel_structure(raw)
    if not structured:
        paragraphs = _evidence_scoped_prose(
            raw,
            citation_nums,
            "No relevant cited evidence is available for a defensible global PESTEL assessment.",
        )
        return "".join(
            f"<p class='body'>{_format_prose_with_inline_citations(paragraph, citation_nums)}</p>"
            for paragraph in paragraphs.split("\n\n") if paragraph.strip()
        )
    chunks = []
    for idx, (key, label) in enumerate(_PESTEL_DIMENSIONS, start=1):
        item = structured.get(key)
        if not item:
            continue
        chunks.append(f"<h4 class='subsec pestel-dimension'>{6}.{3}.{idx} {label}</h4>")
        for field_idx, (field_key, field_label) in enumerate(_PESTEL_FIELD_LABELS, start=1):
            paragraph = item.get(field_key, "").strip()
            if not paragraph:
                continue
            safe = _evidence_scoped_prose(
                paragraph,
                citation_nums,
                "No source-cited assessment is available for this subdimension.",
            )
            chunks.append(f"<h5 class='pestel-field'>{field_label}</h5>")
            for part in safe.split("\n\n"):
                if part.strip():
                    chunks.append(f"<p class='body'>{_format_prose_with_inline_citations(part, citation_nums)}</p>")
    return "".join(chunks)

def _pestel_pdf_lines(raw: str, citation_nums: set[int]) -> list[str]:
    structured = _parse_pestel_structure(raw)
    if not structured:
        return _w(_evidence_scoped_prose(
            raw, citation_nums,
            "No relevant cited evidence is available for a defensible global PESTEL assessment.",
        ))
    lines: list[str] = ["6.3 PESTEL DIMENSIONS"]
    for idx, (key, label) in enumerate(_PESTEL_DIMENSIONS, start=1):
        item = structured.get(key)
        if not item:
            continue
        lines.extend([f"6.3.{idx} {label.upper()}", ""])
        for field_key, field_label in _PESTEL_FIELD_LABELS:
            paragraph = item.get(field_key, "").strip()
            if not paragraph:
                continue
            safe = _evidence_scoped_prose(
                paragraph, citation_nums,
                "No source-cited assessment is available for this subdimension.",
            )
            lines.extend([f"{field_label}:", *_w(safe), ""])
    return lines


def _e_join(items: list[str]) -> str:
    return _html.escape(", ".join(items))


def _cited_source_nums(text: str) -> set[int]:
    return {
        int(match.group(1))
        for match in re.finditer(r"\[(\d+)\]", text)
    }


def _relevant_bibliography(
    bibliography: list[dict[str, Any]],
    source_evaluations: list[dict[str, Any]],
    discussion: str | None = None,
) -> list[dict[str, Any]]:
    available_nums = _bibliography_citation_nums(bibliography)
    relevant_nums = _relevant_source_nums(source_evaluations) & available_nums
    if discussion is not None:
        relevant_nums &= _cited_source_nums(discussion)
    return [
        {**item, "_citation_num": int(item.get("_citation_num") or num)}
        for num, item in enumerate(bibliography, start=1)
        if int(item.get("_citation_num") or num) in relevant_nums
    ]


def _bibliography_citation_nums(bibliography: list[dict[str, Any]]) -> set[int]:
    return {
        int(item.get("_citation_num") or idx)
        for idx, item in enumerate(bibliography, start=1)
    }


def _discussion_gap_fallback(relevant_nums: set[int]) -> str:
    if not relevant_nums:
        return (
            "No source-cited discussion is available. The thesis remains unresolved pending "
            "discussion of relevant supporting and challenging evidence."
        )
    return (
        "Thesis-relevant sources were assessed, but no source-cited discussion was generated. "
        "The thesis remains unresolved until supporting and challenging evidence is discussed."
    )


def _source_evaluations(intro: dict[str, Any]) -> list[dict[str, Any]]:
    raw = intro.get("source_evaluations") or []
    return [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []


def _evidence_gap_fallback(section: str, supporting_nums: set[int]) -> str:
    if not supporting_nums:
        if section == "recommendation":
            return RECOMMENDED_SOLUTIONS_FALLBACK
        if section == "conclusion":
            return (
                "No thesis-relevant uploaded source was assessed as supporting the thesis; "
                "no cited conclusion was generated, and the conclusion remains undetermined pending "
                "relevant evidence and independent validation."
            )
        return (
            "No thesis-relevant uploaded source was assessed as supporting the thesis; "
            "the available evidence does not establish a discussion argument."
        )

    refs = " ".join(f"[{num}]" for num in sorted(supporting_nums))
    if section == "recommendation":
        return (
            f"Relevant source(s) {refs} were assessed, but the available excerpts do not establish a defensible intervention. "
            f"No specific solution should be presented as proven; the next step is to compare the supporting and contradictory evidence and validate candidate interventions against the research question."
        )
    if section == "conclusion":
        return (
            f"Relevant supporting source(s) {refs} are recorded, but no cited conclusion was generated. "
            "The thesis remains undetermined pending source verification and independent validation."
        )
    return (
        f"Relevant supporting source(s) {refs} are recorded, but no cited discussion was generated. "
        "Do not infer a thesis argument beyond the evidence stated in the cited sources."
    )


def _report_evidence_gap_fallback(
    section: str,
    cited_supporting_nums: set[int],
    assessed_supporting_nums: set[int],
) -> str:
    if not cited_supporting_nums and assessed_supporting_nums:
        if section == "recommendation":
            return (
                "Relevant supporting sources were assessed, but none is cited in the discussion; "
                "no cited recommendation was generated."
            )
        if section == "conclusion":
            return (
                "Relevant supporting sources were assessed, but none is cited in the discussion; "
                "no cited conclusion was generated, and the thesis remains undetermined."
            )
    return _evidence_gap_fallback(section, cited_supporting_nums)


def _narrative_gap_fallback(section: str, relevant_nums: set[int]) -> str:
    refs = " ".join(f"[{num}]" for num in sorted(relevant_nums))
    if section == "objectives":
        return (
            "Proposed research objective (work plan, not a finding): define a test for the thesis, "
            "verify primary evidence, and document a reproducible evaluation."
        )
    if section == "implementation":
        return (
            "Proposed validation methodology (not an implemented system or research finding): define the "
            "question, verify primary evidence, specify reproducible methods, record results, and seek independent review."
        )
    if section == "future scope":
        return (
            "Proposed validation methodology (not a research finding): verify primary evidence, document a "
            "reproducible test, and seek independent review."
        )
    if section == "setup":
        return "No source-cited experiment or proof-verification setup is documented in this report."
    if section == "results":
        return "No source-cited empirical result or verified proof is available; heuristic scores are not empirical findings."
    if section == "benefits":
        return "No source-cited benefits can be presented; recorded potential benefits remain unverified."
    if section == "thesis":
        if relevant_nums:
            return (
                f"Relevant source(s) {refs} were assessed, but no sentence-attached citation was generated "
                "for the recorded thesis claim; it remains unverified."
            )
        return "The recorded thesis claim has no sentence-attached citation to an audited supporting source; it remains unverified."
    if relevant_nums:
        return (
            f"Relevant source(s) {refs} were assessed, but no sentence-attached, auditable citation was generated "
            f"for the {section} prose; no claim is reported here."
        )
    if section == "abstract":
        return "No evidence-grounded abstract can be generated because no thesis-relevant source has a sentence-attached citation."
    return (
        f"No thesis-relevant uploaded source was assessed for the {section} claims; "
        "no claim is reported here."
    )


def _sentence_paragraphs(text: str) -> list[list[str]]:
    sentence_re = re.compile(r".*?[.!?]+(?:\s*\[\d+\])*(?=\s|$)|.+$", re.DOTALL)
    paragraphs: list[list[str]] = []
    for paragraph in re.split(r"\n\s*\n", str(text or "").strip()):
        sentences: list[str] = []
        for line in paragraph.splitlines():
            for match in sentence_re.finditer(line.strip()):
                sentence = match.group(0).strip()
                if not sentence:
                    continue
                sentences.append(sentence)
        if sentences:
            paragraphs.append(sentences)
    return paragraphs


def _sentence_chunks(text: str) -> list[str]:
    return [
        sentence
        for paragraph in _sentence_paragraphs(text)
        for sentence in paragraph
    ]


def _evidence_scoped_prose(text: str, allowed_source_nums: set[int], fallback: str) -> str:
    """Keep only sentences with their own citation to an allowed audited source."""
    retained: list[str] = []
    omitted = False
    for paragraph in _sentence_paragraphs(text):
        retained_sentences = []
        for sentence in paragraph:
            cited_nums = {
                int(cite.group(1))
                for cite in re.finditer(r"\[(\d+)\]", sentence)
                if int(cite.group(1)) in allowed_source_nums
            }
            if not cited_nums:
                omitted = True
                continue
            sentence = re.sub(
                r"\[(\d+)\]",
                lambda cite: cite.group(0) if int(cite.group(1)) in allowed_source_nums else "",
                sentence,
            )
            retained_sentences.append(sentence)
        if retained_sentences:
            retained.append(" ".join(retained_sentences))
    if not retained:
        return fallback
    if omitted:
        retained.append("Uncited or unverified sentence(s) were omitted.")
    return "\n\n".join(retained)


def _source_audit_cited_text(text: str, source_num: int) -> str:
    """Attach the row's own source reference to each sentence in its audit summary."""
    sentences = [
        re.sub(r"\[\d+\]", "", sentence).strip()
        for sentence in _sentence_chunks(text)
    ]
    return " ".join(
        f"{sentence} [{source_num}]"
        for sentence in sentences
        if sentence.strip()
    )


def _generate_substantive_recommended_solutions(
    pattern: dict[str, Any],
    field_pretty: str,
    problem_statement: str = "",
    abstract: str = "",
    bibliography: list[dict[str, str]] | None = None,
    evaluation: dict[str, Any] | None = None,
) -> str:
    """Avoid recommendations that are not grounded in relevant supporting sources."""
    del pattern, field_pretty, problem_statement, abstract, bibliography, evaluation
    return RECOMMENDED_SOLUTIONS_FALLBACK


def _synthesize_recommended_solutions(
    pattern: dict[str, Any],
    field_pretty: str,
    problem_statement: str,
    literature_review: str,
    discussion: str,
    evidence_excerpts: list[str],
    bibliography: list[dict[str, str]],
    llm_sections: dict[str, Any],
    *,
    use_llm: bool = True,
) -> str:
    """Generate evidence-limited recommendations after weighing supportive and opposing evidence."""
    substantive_fallback = _generate_substantive_recommended_solutions(
        pattern,
        field_pretty,
        problem_statement,
        abstract=literature_review,
        bibliography=bibliography,
    )

    raw_evaluations = llm_sections.get("source_evaluations") or []
    supporting = [
        item for item in raw_evaluations
        if isinstance(item, dict) and _is_thesis_relevant_source(item) and _has_assessed_stance(item)
    ] if isinstance(raw_evaluations, list) else []
    supporting_nums = {
        int(item["source_num"])
        for item in supporting
        if str(item.get("source_num") or "").isdigit()
    }
    supporting_nums = _limit_source_nums(supporting_nums, len(bibliography))
    if not supporting_nums:
        return substantive_fallback
    evidence_fallback = _evidence_gap_fallback("recommendation", supporting_nums)
    supporting_excerpts = [
        excerpt for excerpt in evidence_excerpts
        if (match := re.match(r"\[(\d+)\]", excerpt))
        and int(match.group(1)) in supporting_nums
    ]

    candidate = str(llm_sections.get("recommended_solutions") or "").strip()
    if not candidate and use_llm:
        try:
            raw_resp = get_gateway().chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "Develop practical, evidence-grounded recommendations by weighing ALL thesis-relevant assessed sources, "
                            "including supporting, qualifying and contradictory evidence. Explicitly explain how opposing evidence "
                            "changes, limits or rules out an intervention. Use only claims and recommendations directly supported by "
                            "their supplied excerpts. Cite a valid source number at the end of EVERY sentence. "
                            "Do not use the heuristic assessment matrix as evidence or invent facts, results, or citations. "
                            "If an actionable recommendation is not supported, say so and state the limitation."
                            " Provide enough cited detail to explain the rationale and feasible next steps; "
                            "there is no fixed paragraph limit."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Pattern Title: {pattern.get('title')}\n"
                            f"Scientific Fields: {field_pretty}\n"
                            f"Problem Statement & Hypothesis: {problem_statement}\n"
                            f"Thesis-relevant Literature Review: {literature_review}\n"
                            f"Thesis-relevant Discussion: {discussion}\n"
                            f"All Relevant Source Evaluations (including contradictory evidence):\n" + "\n".join(
                                f"[{item['source_num']}] {item.get('key_evidence_and_arguments', '')}"
                                for item in supporting
                            )
                            + "\nPrimary Evidence Excerpts:\n"
                            + "\n".join(f"- {ex[:500]}" for ex in supporting_excerpts)
                        ),
                    },
                ],
                temperature=0.2,
                max_tokens=4096,
            )
            candidate = str(raw_resp or "").strip().strip('"')
        except Exception:
            candidate = ""

    if not candidate or len(candidate) < 30:
        return evidence_fallback
    return _evidence_scoped_prose(candidate, supporting_nums, evidence_fallback)


def _build_stage_data(
    stage_num: int,
    pattern: dict[str, Any],
    existing_rd: dict[str, Any],
    *,
    fields: list[str],
    field_pretty: str,
    evidence_excerpts: list[str],
    evaluation: dict[str, Any],
    bibliography: list[dict[str, str]],
    llm_sections: dict[str, Any],
) -> dict[str, Any]:
    """Build one stage's 3 indicators, combining LLM synthesis with deterministic library/matrix data."""
    title = str(pattern.get("title") or "Untitled Pattern").strip()
    stmt = str(pattern.get("statement") or "").strip()
    ptype = str(pattern.get("pattern_type") or "cross_domain_bridge").replace("_", " ")
    nsis = float(evaluation.get("nsis") or 0.0)
    sd = evaluation.get("sd_percent") or {}
    x_levels = evaluation.get("x_levels") or {}
    if stage_num == 1:
        raw_title = str(llm_sections.get("title") or "").strip()
        final_title = raw_title if len(raw_title) >= 18 else f"Preliminary Review of {title}"
        raw_abs = str(llm_sections.get("abstract") or "").strip()
        source_evals = llm_sections.get("source_evaluations") or []
        source_evals = [item for item in source_evals if isinstance(item, dict)] if isinstance(source_evals, list) else []
        relevant_nums = _limit_source_nums(_relevant_source_nums(source_evals), len(bibliography))
        supporting_nums = _limit_source_nums(_supporting_source_nums(source_evals), len(bibliography))
        final_abs = _evidence_scoped_prose(
            raw_abs,
            relevant_nums,
            _narrative_gap_fallback("abstract", relevant_nums),
        )
        raw_kw = llm_sections.get("keywords")
        kw_list: list[str] = []
        if isinstance(raw_kw, list):
            kw_list = [str(k).strip() for k in raw_kw if str(k).strip()]
        elif isinstance(raw_kw, str) and raw_kw.strip():
            kw_list = [k.strip() for k in re.split(r"[,;]+", raw_kw) if k.strip()]
        default_kws = [
            *[f.replace("-", " ").title() for f in fields[:2]],
            ptype.title(),
            "Preliminary research",
            "Evidence review",
            "Validation required",
        ]
        for dk in default_kws:
            if len(kw_list) >= 6:
                break
            if dk.lower() not in {k.lower() for k in kw_list}:
                kw_list.append(dk)
        kw_list = kw_list[:6]
        return {
            "title": final_title,
            "abstract": final_abs,
            "abstract_word_count": len(final_abs.split()),
            "keywords": kw_list,
        }

    if stage_num == 2:
        raw_diags = llm_sections.get("source_evaluations")
        source_evals = raw_diags if isinstance(raw_diags, list) else []
        if not source_evals:
            comprehensive = existing_rd.get("_comprehensive_sources") or {}
            source_records = comprehensive.get("source_records") or []
            if isinstance(source_records, list):
                source_evals = [
                    {
                        "source_num": int(source.get("num") or 0),
                        "source_title": str(source.get("title") or "Uploaded source"),
                        "field": str(source.get("field") or ""),
                        "stance": "Unassessed / Insufficient Evidence",
                        "relevance": "Insufficient Evidence",
                        "relevance_reason": "Automated relevance review was not completed; verify this source against the thesis.",
                        "relationship_to_thesis": "Not assessed.",
                        "key_evidence_and_arguments": "No thesis-specific evidence claim has been assessed.",
                    }
                    for source in source_records
                    if isinstance(source, dict)
                ]
        source_evals = [item for item in source_evals if isinstance(item, dict)]
        relevant_nums = _limit_source_nums(_relevant_source_nums(source_evals), len(bibliography))
        supporting_nums = _limit_source_nums(_supporting_source_nums(source_evals), len(bibliography))
        prob = str(llm_sections.get("problem_statement") or "").strip()
        if not prob:
            prob = (
                f"The pattern record is titled “{title}” and states: “{stmt}”. "
                "This is a record of the supplied claim, not an independent analysis or validation. "
                "The report generator has not established that the claim is true or that it resolves "
                f"a research problem in {field_pretty}."
            )
        prob = _evidence_scoped_prose(
            prob,
            supporting_nums,
            _narrative_gap_fallback("problem statement", relevant_nums),
        )
        lit = str(llm_sections.get("literature_review") or "").strip()
        if not lit:
            lit = (
                "No claim-level literature review was generated. Source records, if present, "
                "are listed separately and have not been verified as relevant support for the "
                "problem statement. Review primary literature and connect each source only to "
                "claims it directly substantiates before treating this section as a literature review."
            )
        lit = _evidence_scoped_prose(
            lit,
            relevant_nums,
            _narrative_gap_fallback("literature review", relevant_nums),
        )
        raw_obj = llm_sections.get("objectives")
        obj_list: list[str] = []
        if isinstance(raw_obj, list):
            obj_list = [str(o).strip() for o in raw_obj if len(str(o).strip()) >= 15]
        if len(obj_list) < 3:
            obj_list = [
                "Objective 1: Define the research question, scope, assumptions, and criteria for a valid result.",
                "Objective 2: Identify and review primary sources or datasets directly relevant to the stated question.",
                "Objective 3: Design and document an appropriate reproducible validation, then report limitations and unresolved questions.",
            ]
        objectives_text = _evidence_scoped_prose(
            "\n\n".join(obj_list),
            supporting_nums,
            _narrative_gap_fallback("objectives", relevant_nums),
        )
        for source in source_evals:
            source_num = int(source.get("source_num") or 0)
            if not 1 <= source_num <= len(bibliography):
                source["relevance"] = "Insufficient Evidence"
                source["stance"] = "Unassessed / Insufficient Evidence"
                source["relevance_reason"] = "No matching bibliography record is available for this source."
                source["relationship_to_thesis"] = "No matching bibliography record is available."
                source["key_evidence_and_arguments"] = "No matching bibliography record is available."
                continue
            for key in ("relevance_reason", "relationship_to_thesis", "key_evidence_and_arguments", "domain_contribution"):
                source[key] = _source_audit_cited_text(str(source.get(key) or ""), source_num)
        return {
            "problem_statement": prob,
            "hypothesis_formulation": _evidence_scoped_prose(
                stmt or prob,
                supporting_nums,
                _narrative_gap_fallback("thesis", relevant_nums),
            ),
            "literature_review": lit,
            "source_evaluations": source_evals,
            "inline_citations": [],
            "objectives": [objectives_text],
        }

    if stage_num == 3:
        source_evals = llm_sections.get("source_evaluations") or []
        source_evals = [item for item in source_evals if isinstance(item, dict)] if isinstance(source_evals, list) else []
        relevant_nums = _limit_source_nums(_relevant_source_nums(source_evals), len(bibliography))
        supporting_nums = _limit_source_nums(_supporting_source_nums(source_evals), len(bibliography))
        arch = str(llm_sections.get("system_architecture") or "").strip()
        if not arch:
            arch = (
                "No discipline-specific system architecture is established by the available report evidence. "
                "A conceptual framework should be proposed only if it is relevant to the research question "
                "and clearly distinguished from an implemented or validated system."
            )
        arch = _evidence_scoped_prose(
            arch,
            supporting_nums,
            _narrative_gap_fallback("system architecture", relevant_nums),
        )
        arch_nodes = llm_sections.get("architecture_nodes")
        if not isinstance(arch_nodes, list) or len(arch_nodes) < 3:
            arch_nodes = [
                "Proposed: define the question",
                "Review cited evidence",
                "Design reproducible validation",
                "Seek independent review",
            ]
        else:
            arch_nodes = [
                _evidence_scoped_prose(str(node), supporting_nums, "").strip()
                for node in arch_nodes
            ]
            arch_nodes = [
                node for node in arch_nodes
                if node and node != "Uncited or unverified sentence(s) were omitted."
            ] or [
                "Proposed: define the question",
                "Review cited evidence",
                "Design reproducible validation",
                "Seek independent review",
            ]
        specs = str(llm_sections.get("technical_specifications") or "").strip()
        if not specs:
            specs = (
                "No verified technical specifications or implemented system are documented for this research question."
            )
        specs = _evidence_scoped_prose(
            specs,
            supporting_nums,
            _narrative_gap_fallback("technical specifications", relevant_nums),
        )
        proc = str(llm_sections.get("implementation_process") or "").strip()
        if not proc:
            proc = (
                _narrative_gap_fallback("implementation", relevant_nums)
            )
        proc = _evidence_scoped_prose(
            proc,
            supporting_nums,
            _narrative_gap_fallback("implementation", relevant_nums),
        )
        return {
            "system_architecture": arch,
            "architecture_nodes": [str(n) for n in arch_nodes[:5]],
            "technical_specifications": specs,
            "implementation_process": proc,
        }

    if stage_num == 4:
        source_evals = llm_sections.get("source_evaluations") or []
        source_evals = [item for item in source_evals if isinstance(item, dict)] if isinstance(source_evals, list) else []
        relevant_nums = _limit_source_nums(_relevant_source_nums(source_evals), len(bibliography))
        supporting_nums = _limit_source_nums(_supporting_source_nums(source_evals), len(bibliography))
        setup = str(llm_sections.get("experimental_setup") or "").strip()
        if not setup:
            setup = (
                "No experiment or formal proof verification is documented. The validation method must be "
                "specified for the discipline and question before results can be reported."
            )
        setup = _evidence_scoped_prose(
            setup,
            supporting_nums,
            _narrative_gap_fallback("setup", relevant_nums),
        )
        results_summary = str(llm_sections.get("data_analysis_results") or "").strip()
        if not results_summary:
            results_summary = (
                "No empirical result or proof is established in this report. Any Sentinari assessment-matrix "
                "score is a heuristic and must not be interpreted as validation of the research claim."
            )
        results_summary = _evidence_scoped_prose(
            results_summary,
            supporting_nums,
            _narrative_gap_fallback("results", relevant_nums),
        )
        disc = _evidence_scoped_prose(
            str(llm_sections.get("discussion") or "").strip(),
            relevant_nums,
            _discussion_gap_fallback(relevant_nums),
        )
        return {
            "experimental_setup": setup,
            "data_analysis_results": results_summary,
            "discussion": disc,
            "nsis": nsis,
            "sd_percent": {d: round(float(sd.get(d, 0.0)), 1) for d in DIMENSIONS},
            "x_levels": {d: round(float(x_levels.get(d, 0.0)), 2) for d in DIMENSIONS},
        }

    # Stage 5: Back Matter
    source_evals = llm_sections.get("source_evaluations") or []
    source_evals = [item for item in source_evals if isinstance(item, dict)] if isinstance(source_evals, list) else []
    relevant_nums = _limit_source_nums(_relevant_source_nums(source_evals), len(bibliography))
    supporting_nums = _limit_source_nums(_supporting_source_nums(source_evals), len(bibliography))
    conclusion_fallback = _evidence_gap_fallback("conclusion", supporting_nums or relevant_nums)
    conc = _evidence_scoped_prose(
        str(llm_sections.get("conclusion") or "").strip(),
        relevant_nums,
        conclusion_fallback,
    )
    future = str(llm_sections.get("future_scope") or "").strip()
    if not future:
        future = _narrative_gap_fallback("future scope", relevant_nums)
    future = _evidence_scoped_prose(
        future,
        supporting_nums,
        _narrative_gap_fallback("future scope", relevant_nums),
    )
    pestel_raw = str(llm_sections.get("pestel_analysis") or "").strip()
    if not pestel_raw:
        pestel_raw = (
            "A source-grounded PESTEL assessment could not be generated from the current evidence. "
            "Political, economic, social, technological, environmental and legal implications remain undetermined; "
            "do not infer global impacts without relevant evidence."
        )
    pestel = _evidence_scoped_prose(
        pestel_raw,
        relevant_nums,
        "A source-grounded PESTEL assessment is not available because no relevant cited evidence was established.",
    )
    intro_saved = existing_rd.get("introduction_framework") if isinstance(existing_rd.get("introduction_framework"), dict) else {}
    test_saved = existing_rd.get("testing_evaluation") if isinstance(existing_rd.get("testing_evaluation"), dict) else {}
    prob_for_sol = str(intro_saved.get("problem_statement") or llm_sections.get("problem_statement") or stmt or "")
    lit_for_sol = str(intro_saved.get("literature_review") or llm_sections.get("literature_review") or "")
    disc_for_sol = str(test_saved.get("discussion") or llm_sections.get("discussion") or "")
    rec_solutions = _synthesize_recommended_solutions(
        pattern,
        field_pretty,
        prob_for_sol,
        lit_for_sol,
        disc_for_sol,
        evidence_excerpts,
        bibliography,
        llm_sections,
        use_llm=bool(llm_sections),
    )
    discussion_nums = relevant_nums & _cited_source_nums(
        str(llm_sections.get("discussion") or test_saved.get("discussion") or "")
    )
    appendices_list: list[str] = []
    for idx, ex in enumerate(evidence_excerpts, start=1):
        source_match = re.match(r"\[(\d+)\]\s*(.*)", ex, re.DOTALL)
        if source_match and int(source_match.group(1)) in discussion_nums:
            source_num = int(source_match.group(1))
            excerpt = _source_audit_cited_text(source_match.group(2)[:480], source_num)
            appendices_list.append(f"Appendix C.{idx} — Primary Evidence Excerpt: {excerpt}")
    if not appendices_list:
        appendices_list.append("No primary evidence excerpts are recorded for this pattern.")

    return {
        "conclusion": conc,
        "future_scope": future,
        "pestel_analysis": pestel,
        "recommended_solutions": rec_solutions,
        "references": bibliography,
        "appendices": appendices_list,
        "references_appendices": f"{len(discussion_nums)} thesis-relevant source(s) cited in the discussion and {len(appendices_list)} related appendix item(s) compiled.",
    }


def _rd_source_limit(default: int = 40) -> int:
    """Configurable evidence-source ceiling; default preserves existing workload."""
    import os
    try:
        return max(10, min(200, int(os.getenv("SENTINARI_RD_MAX_SOURCES", str(default)))))
    except (TypeError, ValueError):
        return default


def _gather_comprehensive_sources(
    pattern: dict[str, Any],
    fields: list[str],
    *,
    max_docs: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[str]]:
    """Collect pattern evidence and topic/field-matched library datasets with aligned citations."""
    import logging
    import time
    retrieval_started = time.perf_counter()
    max_docs = _rd_source_limit() if max_docs is None else max(10, min(200, int(max_docs)))
    from .db import library_connection
    from .pattern_report import _apa_reference, _library_doc

    doc_buckets: dict[str, dict[str, Any]] = {}
    ordered_keys: list[str] = []

    def _add_source(
        doc_id: int,
        title: str,
        excerpt: str,
        field_name: str,
        role: str,
        source_url: str = "",
        doc_meta: dict[str, Any] | None = None,
    ) -> None:
        key = f"doc:{doc_id}" if doc_id > 0 else f"title:{title.strip().lower()[:100]}"
        clean_ex = str(excerpt or "").strip()
        if key not in doc_buckets:
            if len(ordered_keys) >= max_docs:
                return
            meta = dict(doc_meta or (_library_doc(doc_id) if doc_id > 0 else {}))
            if not meta.get("title"):
                meta["title"] = title or f"Uploaded Source #{doc_id or len(ordered_keys) + 1}"
            if source_url and not meta.get("source_url"):
                meta["source_url"] = source_url
            if field_name and not meta.get("scientific_field"):
                meta["scientific_field"] = field_name
            ref = _apa_reference(
                meta,
                fallback_title=str(meta.get("title") or title),
                fallback_url=str(meta.get("source_url") or source_url),
            )
            url = str(meta.get("source_url") or (f"/api/skill-review/documents/{doc_id}/download" if doc_id > 0 else "")).strip()
            doc_buckets[key] = {
                "document_id": doc_id,
                "title": str(meta.get("title") or title),
                "field": str(meta.get("scientific_field") or field_name or "interdisciplinary"),
                "role": role,
                "source_url": url,
                "full_reference": ref,
                "excerpts": [],
                "seen_prefixes": set(),
            }
            ordered_keys.append(key)
        bucket = doc_buckets[key]
        if clean_ex:
            pref = clean_ex[:90].lower()
            if pref not in bucket["seen_prefixes"] and len(bucket["excerpts"]) < 3:
                bucket["seen_prefixes"].add(pref)
                bucket["excerpts"].append(clean_ex[:700])

    # 1. All stored pattern evidence items (never truncated at 15)
    for ev in (pattern.get("evidence") or []):
        ev = ev or {}
        did = int(ev.get("document_id") or 0)
        lbl = str(ev.get("source_title") or ev.get("document_title") or ev.get("title") or f"Document #{did}").strip()
        txt = str(ev.get("chunk_text") or "").strip()
        fld = str(ev.get("field_slug") or ev.get("field") or (fields[0] if fields else "interdisciplinary")).strip()
        url = str(ev.get("source_url") or "").strip()
        if txt or lbl:
            _add_source(did, lbl, txt, fld, "Primary Pattern Evidence", url)

    # 2. Topic/Thesis-wide retrieval across ALL matching uploaded library sources (no same-field skipping)
    try:
        from .retrieval import search_chunks
        query_seed = f"{pattern.get('title') or ''} {pattern.get('statement') or ''}".strip()
        hits = search_chunks(query=query_seed, limit=max_docs, mode="knowledge")
        for hit in hits:
            did = int(hit.get("document_id") or 0)
            h_text = str(hit.get("content") or "").strip()
            h_field = str(hit.get("scientific_field") or "general").strip()
            h_title = str(hit.get("title") or f"Library Source #{did}").strip()
            if h_text:
                _add_source(did, h_title, h_text, h_field, "Topic-Matched Library Dataset")
    except Exception:
        pass

    # 3. Direct SQL topic-keyword + field dataset sweep so no uploaded source on the thesis is missed
    try:
        title_str = str(pattern.get("title") or "")
        tokens = [
            w.lower()
            for w in re.findall(r"[A-Za-z0-9]{4,}", title_str)
            if w.lower() not in {
                "with", "from", "that", "this", "discuss", "develop", "solution", "solutions",
                "analysis", "study", "paper", "research", "review", "thesis", "topic",
                "system", "impact", "global", "index", "report", "using", "based",
            }
        ][:5]
        with library_connection("gemma") as conn:
            if tokens:
                like_clauses = " OR ".join(
                    "(LOWER(COALESCE(d.title, '')) LIKE ? OR LOWER(COALESCE(d.topic, '')) LIKE ?)"
                    for _ in tokens
                )
                params: list[Any] = []
                for tok in tokens:
                    params.extend([f"%{tok}%", f"%{tok}%"])
                doc_rows = conn.execute(
                    f"""
                    SELECT d.id, d.title, d.authors, d.publisher, d.published_date,
                           d.source_url, d.source_type, d.scientific_field, d.module, d.topic
                    FROM documents d
                    WHERE ({like_clauses}) AND COALESCE(d.title, '') <> ''
                    ORDER BY d.id DESC
                    LIMIT ?
                    """,
                    [*params, max_docs],
                ).fetchall()
            else:
                doc_rows = []

            # Also include top field datasets if needed
            if len(ordered_keys) < min(12, max(4, max_docs // 3)) and fields:
                f_marks = ",".join("?" for _ in fields[:3])
                f_rows = conn.execute(
                    f"""
                    SELECT d.id, d.title, d.authors, d.publisher, d.published_date,
                           d.source_url, d.source_type, d.scientific_field, d.module, d.topic
                    FROM documents d
                    WHERE LOWER(COALESCE(d.scientific_field, '')) IN ({f_marks})
                      AND COALESCE(d.title, '') <> ''
                    ORDER BY CASE WHEN COALESCE(d.authors, '') <> '' THEN 0 ELSE 1 END, d.id DESC
                    LIMIT ?
                    """,
                    [*[f.lower() for f in fields[:3]], max_docs],
                ).fetchall()
                doc_rows = [*doc_rows, *f_rows]

            for r in doc_rows:
                if len(ordered_keys) >= max_docs:
                    break
                d = dict(r)
                did = int(d.get("id") or 0)
                key = f"doc:{did}"
                if key in doc_buckets and doc_buckets[key]["excerpts"]:
                    continue
                crow = conn.execute(
                    """
                    SELECT content FROM chunks
                    WHERE document_id = ? AND LENGTH(COALESCE(content, '')) >= 80
                    ORDER BY chunk_index ASC LIMIT 2
                    """,
                    (did,),
                ).fetchall()
                excerpt_join = "\n".join(str(c["content"] or "").strip()[:500] for c in crow)
                _add_source(
                    did,
                    str(d.get("title") or f"Dataset #{did}"),
                    excerpt_join,
                    str(d.get("scientific_field") or "interdisciplinary"),
                    "Topic / Field Corpus Dataset",
                    str(d.get("source_url") or ""),
                    doc_meta=d,
                )
    except Exception:
        pass

    source_records: list[dict[str, Any]] = []
    bibliography: list[dict[str, str]] = []
    evidence_excerpts: list[str] = []

    for idx, key in enumerate(ordered_keys, start=1):
        b = doc_buckets[key]
        combined_ex = "\n".join(b["excerpts"]) if b["excerpts"] else f"Document title: {b['title']}"
        source_records.append(
            {
                "num": idx,
                "document_id": b["document_id"],
                "title": b["title"],
                "field": b["field"],
                "role": b["role"],
                "excerpt": combined_ex[:1200],
            }
        )
        bibliography.append(
            {
                "citation_key": _cite_key(idx),
                "full_reference": str(b["full_reference"] or b["title"]),
                "title": b["title"],
                "source_url": b["source_url"],
                "role": b["role"],
                "document_id": str(b["document_id"] or ""),
            }
        )
        evidence_excerpts.append(f"[{idx}] {b['title']} ({b['field']}): {combined_ex[:800]}")

    logging.getLogger("sentinari.rd_paper").info(
        "R&D evidence retrieval completed in %.2fs (%s source records; configured limit=%s)",
        time.perf_counter() - retrieval_started, len(source_records), max_docs,
    )
    return source_records, bibliography, evidence_excerpts


def _synthesize_dialectical_source_reviews(
    pattern: dict[str, Any],
    field_pretty: str,
    source_records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Evaluate EVERY uploaded source/dataset in batches against the Thesis:
    how it relates to the Thesis, and whether it Supports, Qualifies, or Does Not Support it."""
    import logging
    log = logging.getLogger("sentinari.rd_paper")
    evaluations: list[dict[str, Any]] = []
    if not source_records:
        return evaluations

    thesis_title = str(pattern.get("title") or "").strip()
    thesis_stmt = str(pattern.get("statement") or "").strip()

    batch_size = 8
    for start in range(0, len(source_records), batch_size):
        batch = source_records[start : start + batch_size]
        batch_text = "\n\n".join(
            f"[{sr['num']}] Title: {sr['title']} (Field: {sr['field']} | Role: {sr['role']})\n"
            f"Dataset Excerpt: {sr['excerpt'][:900]}"
            for sr in batch
        )
        try:
            resp = _llm_json(
                [
                    {
                        "role": "system",
                        "content": (
                            "You are a rigorous academic peer reviewer conducting a dialectical thesis audit. "
                            "For EVERY numbered source in the batch below, critically evaluate:\n"
                            "1. Whether its supplied excerpt is DIRECTLY RELEVANT, PARTIALLY RELEVANT, NOT RELEVANT, "
                            "or has INSUFFICIENT EVIDENCE to assess relevance to the exact thesis. The thesis is tested ACROSS "
                            "scientific domains: a source from another discipline (for example an AI/machine-learning method "
                            "for a medical problem) is PARTIALLY or DIRECTLY RELEVANT when its method, technology, mechanism or "
                            "finding could plausibly enhance, support, enable or solve the problem, or limit how well it can be solved. "
                            "Do not mark such a source Not Relevant merely because it uses different vocabulary.\n"
                            "2. Its exact relationship to the Thesis / Topic and why it is or is not relevant.\n"
                            "3. Whether the source's evidence SUPPORTS the Thesis, PARTIALLY SUPPORTS / QUALIFIES the Thesis, "
                            "or DOES NOT SUPPORT / CONTRADICTS the Thesis (be honest and challenging—never force agreement).\n"
                            "4. Specific arguments, findings, or caveats found in the excerpt only; do not infer missing results.\n"
                            "Return ONLY valid JSON: {\"evaluations\": [{\"source_num\": <int>, \"stance\": "
                            "\"Supports Thesis\" | \"Partially Supports / Qualifies\" | \"Does Not Support / Contradicts Thesis\", "
                            "\"relevance\": \"Directly Relevant\" | \"Partially Relevant\" | \"Not Relevant\" | \"Insufficient Evidence\", "
                            "\"relevance_reason\": \"...\", "
                            "\"relationship_to_thesis\": \"...\", \"key_evidence_and_arguments\": \"...\", "
                            "\"domain_contribution\": \"how this source's scientific domain could enhance, support, enable, "
                            "limit or fail to solve the problem, stated only from the excerpt\"}]}"
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Thesis / Topic: {thesis_title}\n"
                            f"Fields: {field_pretty}\n"
                            f"Thesis Statement: {thesis_stmt}\n\n"
                            f"UPLOADED SOURCES BATCH:\n{batch_text}"
                        ),
                    },
                ],
                max_tokens=3000,
            )
            items = resp.get("evaluations") if isinstance(resp, dict) else []
            by_num: dict[int, dict[str, Any]] = {}
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get("source_num") is not None:
                        try:
                            by_num[int(item["source_num"])] = item
                        except Exception:
                            pass
            for sr in batch:
                num = int(sr["num"])
                found = by_num.get(num) or {}
                stance = str(found.get("stance") or "Unassessed / Insufficient Evidence").strip()
                allowed_stances = {
                    "supports thesis",
                    "partially supports / qualifies",
                    "does not support / contradicts thesis",
                }
                if stance.lower() not in allowed_stances:
                    stance = "Unassessed / Insufficient Evidence"
                relevance = str(found.get("relevance") or "").strip()
                allowed_relevance = {
                    "directly relevant",
                    "partially relevant",
                    "not relevant",
                    "insufficient evidence",
                }
                if relevance.lower() not in allowed_relevance:
                    relevance = "Insufficient Evidence"
                rel = str(found.get("relationship_to_thesis") or "").strip()
                arg = str(found.get("key_evidence_and_arguments") or "").strip()
                relevance_reason = str(found.get("relevance_reason") or "").strip()
                if not relevance_reason:
                    relevance_reason = (
                        "No defensible relevance assessment was returned; source support is unverified."
                    )
                if not rel:
                    rel = "No source-specific relationship to the thesis was established."
                if not arg:
                    arg = "No source-specific evidence or argument was established."
                evaluations.append(
                    {
                        "source_num": num,
                        "source_title": sr["title"],
                        "field": sr["field"],
                        "stance": stance,
                        "relevance": relevance,
                        "relevance_reason": relevance_reason,
                        "relationship_to_thesis": rel,
                        "domain_contribution": str(found.get("domain_contribution") or "").strip(),
                        "key_evidence_and_arguments": arg,
                    }
                )
        except Exception as ex:
            log.warning("Dialectical batch %s-%s failed: %s", start + 1, start + len(batch), ex)
            for sr in batch:
                evaluations.append(
                    {
                        "source_num": int(sr["num"]),
                        "source_title": sr["title"],
                        "field": sr["field"],
                        "stance": "Unassessed / Insufficient Evidence",
                        "relevance": "Insufficient Evidence",
                        "relevance_reason": "The source relevance review failed; do not treat this record as thesis evidence.",
                        "relationship_to_thesis": "No source-specific relationship to the thesis was established.",
                        "key_evidence_and_arguments": "No source-specific evidence or argument was established.",
                    }
                )
    return evaluations


def _synthesize_llm_all_stages(
    pattern: dict[str, Any],
    field_pretty: str,
    evidence_text: str,
    evaluation: dict[str, Any],
    source_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run dialectical source-by-source audit + 3 focused LLM passes enforcing Thesis -> Supporting & Opposing Evidence -> Conclusions -> Recommendations."""
    import logging
    log = logging.getLogger("sentinari.rd_paper")
    combined: dict[str, Any] = {}

    # STEP 0: Systematic Source-by-Source Dialectical Audit across ALL uploaded sources
    source_evals: list[dict[str, Any]] = []
    if source_records:
        source_evals = _synthesize_dialectical_source_reviews(pattern, field_pretty, source_records)
        combined["source_evaluations"] = source_evals

    relevant_evals = [ev for ev in source_evals if _is_thesis_relevant_source(ev)]
    supporting_evals = [ev for ev in relevant_evals if _is_supporting_source(ev)]
    relevant_nums = {int(ev["source_num"]) for ev in relevant_evals}
    supporting_nums = _supporting_source_nums(supporting_evals)
    relevant_records = [
        sr for sr in (source_records or []) if int(sr["num"]) in relevant_nums
    ]
    supporting_records = [
        sr for sr in (source_records or []) if int(sr["num"]) in supporting_nums
    ]
    relevant_text = "\n\n".join(
        f"[{sr['num']}] {sr['title']} (Field: {sr['field']})\nExcerpt: {sr['excerpt']}"
        for sr in relevant_records
    ) or "(no thesis-relevant source excerpts were established)"
    supporting_text = "\n\n".join(
        f"[{sr['num']}] {sr['title']} (Field: {sr['field']})\nExcerpt: {sr['excerpt']}"
        for sr in supporting_records
    ) or "(no thesis-relevant supporting source excerpts were established)"
    # Only sources that are thesis-relevant AND have an assessed stance may shape the
    # discussion. Irrelevant / unassessed sources are never shown to the model, so they
    # cannot be enumerated in section 5.3.
    discussion_evals = [ev for ev in relevant_evals if _has_assessed_stance(ev)]
    discussion_nums = {int(ev["source_num"]) for ev in discussion_evals}
    discussion_records = [
        sr for sr in (source_records or []) if int(sr["num"]) in discussion_nums
    ]
    discussion_text = "\n\n".join(
        f"[{sr['num']}] {sr['title']} (Field: {sr['field']})\nExcerpt: {sr['excerpt']}"
        for sr in discussion_records
    ) or "(no thesis-relevant source with an assessed stance was established)"
    _stance_order = {"supports thesis": 0, "partially supports / qualifies": 1, "does not support / contradicts thesis": 2}
    constructive_nums_llm = _constructive_source_nums(source_evals)
    constructive_text = "\n\n".join(
        f"[{sr['num']}] {sr['title']} (Field: {sr['field']})\nExcerpt: {sr['excerpt']}"
        for sr in (source_records or [])
        if int(sr["num"]) in constructive_nums_llm
    ) or "(no source that supports or qualifies the thesis was established)"
    dialectical_digest = "\n".join(
        f"[{ev['source_num']}] DOMAIN: {str(ev.get('field') or 'interdisciplinary').title()} — {ev['source_title']} — STANCE: {ev['stance']}\n"
        f"    Evidence/Arguments: {ev['key_evidence_and_arguments']}\n"
        f"    What this domain contributes: {ev.get('domain_contribution') or 'not stated'}"
        for ev in sorted(
            discussion_evals,
            key=lambda e_: (
                str(e_.get("field") or "").lower(),
                _stance_order.get(str(e_.get("stance") or "").strip().lower(), 9),
            ),
        )
    )

    base_context = (
        f"Research Topic / Pattern Title: {pattern.get('title')}\n"
        f"Scientific Fields: {field_pretty}\n"
        f"Core Thesis Statement: {pattern.get('statement')}\n\n"
        f"THESIS-RELEVANT SOURCES ONLY (cite exact [n] numbers):\n"
        f"{relevant_text[:18000]}\n"
    )
    if dialectical_digest:
        base_context += f"\nTHESIS-RELEVANT EVIDENCE GROUPED BY SCIENTIFIC DOMAIN (then by stance):\n{dialectical_digest[:12000]}\n"

    # PASS 1: Thesis Statement, Problem Formulation & Comprehensive Multi-Paragraph Literature Review
    try:
        p1 = _llm_json(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a challenging academic R&D synthesizer. Length of pages is of NO concern—completeness is mandatory. "
                        "First formulate a rigorous Thesis Statement in problem_statement. "
                        "Then synthesize only thesis-relevant sources in literature_review; do not dump a source inventory here. "
                        "Distinguish support from qualification or contradiction and cite a relevant [n] at the end of EVERY sentence. "
                        "If no source is relevant, state that evidence is insufficient and do not infer support. "
                        "Return ONLY valid JSON with keys: "
                        "\"title\" (string), \"abstract\" (180-240 words), \"keywords\" (list of 5-6 terms), "
                        "\"problem_statement\" (multi-paragraph problem formulation and explicit Thesis Statement citing [n]), "
                        "\"literature_review\" (multi-paragraph synthesis of thesis-relevant evidence, with sentence-level citations), "
                        "\"objectives\" (list of 4-5 measurable objectives)."
                    ),
                },
                {"role": "user", "content": base_context},
            ],
            max_tokens=4096,
        )
        if isinstance(p1, dict):
            combined.update(p1)
    except Exception as ex:
        log.error(f"R&D Synthesis Pass 1 (Literature Review) failed: {ex}")

    # PASS 2: Methodology, Framework, Analytical Results & Dialectical Discussion
    try:
        p2 = _llm_json(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a challenging academic R&D synthesizer. Use only thesis-relevant source excerpts below, "
                        "detail the conceptual/system framework, operational/policy specifications, implementation process, "
                        "analytical evaluation, and a discussion that fairly compares relevant evidence supporting, qualifying, "
                        "or contradicting the Thesis. In the discussion, cite the source viewpoint at the end of EVERY sentence "
                        "and do not treat relevance alone as support. If there are no relevant excerpts, state that evidence is insufficient. "
                        "Return ONLY valid JSON with keys: "
                        "\"system_architecture\" (multi-paragraph framework citing [n]), "
                        "\"architecture_nodes\" (list of 4-5 concise stage names), "
                        "\"technical_specifications\" (multi-paragraph operational/policy specs citing [n]), "
                        "\"implementation_process\" (detailed multi-step phased process citing [n]), "
                        "\"experimental_setup\" (evaluation methodology grounded in the datasets citing [n]), "
                        "\"data_analysis_results\" (summary of reported metrics from relevant excerpts only, cited [n])."
                        "Do not write a discussion here; it is produced in a separate pass."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        base_context
                        + f"\nTHESIS-RELEVANT EXCERPTS:\n{relevant_text[:12000]}\n"
                        + f"\nHeuristic Matrix NSIS: {evaluation['nsis']:.4f} | SD%: {evaluation['sd_percent']}"
                    ),
                },
            ],
            max_tokens=4096,
        )
        if isinstance(p2, dict):
            combined.update(p2)
    except Exception as ex:
        log.error(f"R&D Synthesis Pass 2 (Methodology & Discussion) failed: {ex}")

    # PASS 2b: Cross-domain Discussion (own pass, no length or paragraph cap)
    try:
        pd = _llm_json(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a challenging academic R&D synthesizer writing the Discussion of a thesis-testing paper. "
                        "The Thesis is a real-world problem that is examined across scientific domains (for example AI together "
                        "with medicine). The goal is NEW KNOWLEDGE: determine how, and whether, each domain can enhance, support, "
                        "enable or solve the problem, and where the evidence limits or contradicts that. "
                        "DISCUSSION RULES: (a) Never list or enumerate sources, never write one paragraph per source, never open "
                        "sentences with 'Source [n] states'; sources are evidence for arguments, not the subject. "
                        "(b) Organise by argument: for each scientific domain represented, what it contributes and by what mechanism; "
                        "then the cross-domain interactions that matter (what happens when these domains are combined, and where they conflict); "
                        "then evidence that qualifies, limits or contradicts the Thesis; then a weighed verdict "
                        "(Supported, Partially supported, Not supported or Inconclusive) with the reasons. "
                        "(c) There is NO limit on the number of paragraphs or on length: write as much as the evidence needs so that "
                        "the conclusions and recommendations that follow are fully justified. Do not pad. "
                        "(d) Where you go beyond what a single source states, put the sentence under the prefix 'Proposed cross-domain "
                        "inference:' and cite every source it is built from; never present an inference as an established finding. "
                        "(e) Group sources that make the same point and cite them together, e.g. [2][5]. Omit any source that adds nothing to the argument. "
                        "(f) EVERY sentence, including the verdict, ends with at least one [n] from the supplied sources; never invent sources or facts. "
                        "Return ONLY valid JSON: {\"discussion\": \"...\"}."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Thesis: {pattern.get('title')}\nCore claim: {pattern.get('statement')}\nFields: {field_pretty}\n\n"
                        f"EVIDENCE BY DOMAIN AND STANCE:\n{dialectical_digest[:14000]}\n\n"
                        f"EXCERPTS (assessed-stance sources only):\n{discussion_text[:14000]}"
                    ),
                },
            ],
            max_tokens=8192,
        )
        if isinstance(pd, dict) and pd.get("discussion"):
            combined["discussion"] = pd["discussion"]
    except Exception as ex:
        log.error(f"R&D Synthesis Pass 2b (Discussion) failed: {ex}")

    # PASS 3: Exhaustive Thesis Conclusions & Source-Motivated Recommended Solutions
    try:
        p3 = _llm_json(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a challenging academic R&D synthesizer. The Discussion below already weighs the evidence across scientific domains; "
                        "your conclusion and recommendations must follow from it. "
                        "In \"conclusion\", state whether the thesis is supported, partially supported, not supported or inconclusive, weighing supporting, "
                        "qualifying AND contradicting evidence, and cite [n] at the end of EVERY sentence. "
                        "State that the thesis remains unverified unless the evidence directly establishes it. "
                        "In \"recommended_solutions\", provide actionable recommendations based on ALL relevant assessed evidence, "
                        "including supporting, qualifying and contradictory findings. Compare plausible alternatives, explain why the preferred "
                        "option is better supported, and state when evidence is insufficient to recommend an intervention. Cite [n] at the end "
                        "of EVERY factual sentence. Use as many paragraphs as the evidence warrants; no fixed paragraph limit. "
                        "Also produce \"pestel_analysis\": a global-first Political, Economic, Social, Technological, Environmental and Legal "
                        "assessment. For EACH dimension explain (1) evidence-backed global implications, (2) implications for the proposed "
                        "solution, (3) opportunities, (4) risks/constraints, and (5) interactions with other PESTEL dimensions. Distinguish "
                        "global evidence from regional/national/local applicability. Do not assume South Africa is the only context; mention "
                        "it only where source evidence or the research question makes it relevant. Cite every factual claim with [n]. "
                        "Where evidence does not cover a dimension or geography, explicitly say so rather than inventing an assessment. "
                        "Return ONLY valid JSON with keys: "
                        "\"conclusion\" (detailed evidence-grounded thesis evaluation with sentence-level citations), "
                        "\"future_scope\" (feasible validation steps and gaps; cite sources only where directly supported), "
                        "\"recommended_solutions\" (feasible evidence-grounded actions with sentence-level citations), "
                        "\"pestel_analysis\" (six clearly labelled dimensions, evidence-grounded, with sentence-level citations)."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Thesis: {pattern.get('title')}\nCore claim: {pattern.get('statement')}\n"
                        f"ALL THESIS-RELEVANT SOURCE EXCERPTS (supporting, qualifying and contradictory):\n{relevant_text[:16000]}\n"
                        + f"\nALL ASSESSED EVIDENCE BY DOMAIN AND STANCE:\n{dialectical_digest[:8000]}\n"
                        + f"\nProblem & Thesis Statement:\n{str(combined.get('problem_statement') or '')[:3500]}\n"
                        + f"\nRelevant Literature Review:\n{str(combined.get('literature_review') or '')[:3000]}\n"
                        + f"\nDiscussion:\n{str(combined.get('discussion') or '')[:12000]}"
                    ),
                },
            ],
            max_tokens=8192,
        )
        if isinstance(p3, dict):
            combined.update(p3)
    except Exception as ex:
        log.error(f"R&D Synthesis Pass 3 (Conclusions & Recommendations) failed: {ex}")

    return combined


def advance_pattern_rd_stage(
    pattern_id: int,
    *,
    target_stage: int | None = None,
    force: bool = False,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Advance a pattern's 15 R&D indicators by one stage (or up to target_stage=5) and persist to DB."""
    ensure_pattern_store()
    pattern = get_pattern(int(pattern_id))
    if pattern is None:
        raise ValueError(f"Pattern {pattern_id} not found.")

    existing_rd = {} if force else _parse_rd_json(pattern.get("rd_indicators_json"))
    report_synthesis_version = 10
    if int(existing_rd.get("_report_synthesis_version") or 0) < report_synthesis_version:
        existing_rd = {}
    status_before = evaluate_rd_indicators(pattern, existing_rd)

    # Older generated stages contain unsupported claims and must be regenerated.
    back_existing = (existing_rd.get("back_matter") or {}) if isinstance(existing_rd, dict) else {}
    needs_cite_refresh = int(existing_rd.get("_report_synthesis_version") or 0) < report_synthesis_version
    needs_solutions_refresh = not bool(str(back_existing.get("recommended_solutions") or "").strip())

    if status_before["completed_indicators"] >= TOTAL_INDICATORS and not force and not needs_cite_refresh and not needs_solutions_refresh:
        return {
            "ok": True,
            "pattern_id": int(pattern_id),
            "advanced": False,
            "completed_count": status_before["completed_indicators"],
            "total_count": status_before["total_indicators"],
            "progress_pct": status_before["progress_pct"],
            "current_stage": status_before["current_stage"],
            "indicators": status_before,
            "rd_data": existing_rd,
        }

    next_stage = status_before["current_stage"]
    max_stage = int(target_stage) if target_stage is not None else next_stage
    max_stage = max(1, min(5, max_stage))

    fields = _load_fields(str(pattern.get("fields_involved") or "[]"))
    field_pretty = ", ".join(f.replace("-", " ").title() for f in fields) or "Interdisciplinary"

    source_records, bibliography, evidence_excerpts = _gather_comprehensive_sources(pattern, fields, max_docs=_rd_source_limit())
    evidence_text = (
        "\n\n".join(
            f"[{sr['num']}] {sr['title']} (Field: {sr['field']} | Role: {sr['role']})\nExcerpt: {sr['excerpt']}"
            for sr in source_records
        )
        or "(no evidence chunks recorded)"
    )

    graph = get_pattern_graph(int(pattern_id))
    n_relations = len(graph.get("relations") or [])
    n_entities = len(
        {(r.get("source_name"), r.get("source_type")) for r in graph.get("relations") or []}
        | {(r.get("target_name"), r.get("target_type")) for r in graph.get("relations") or []}
    )
    evaluation = evaluate_pattern_matrix(
        pattern, graph={"entities": n_entities, "relations": n_relations}
    )

    llm_cache = existing_rd.get("_llm_synthesis") if isinstance(existing_rd.get("_llm_synthesis"), dict) else {}
    if use_llm and not llm_cache:
        llm_cache = _synthesize_llm_all_stages(
            pattern, field_pretty, evidence_text, evaluation, source_records=source_records
        )
        if llm_cache:
            existing_rd["_llm_synthesis"] = llm_cache
    if source_records:
        existing_rd["_comprehensive_sources"] = {
            "bibliography": bibliography,
            "evidence_excerpts": evidence_excerpts,
            "source_records": source_records,
        }

    for st_num in range(1, max_stage + 1):
        st_key = RD_STAGES[st_num - 1]["key"]
        st_done = all(
            _is_indicator_done(st_key, str(ind["key"]), existing_rd)
            for ind in RD_STAGES[st_num - 1]["indicators"]
        )
        if st_done and not force and not (needs_cite_refresh and st_num in (2, 5)) and not (needs_solutions_refresh and st_num == 5):
            continue
        existing_rd[st_key] = _build_stage_data(
            st_num,
            pattern,
            existing_rd,
            fields=fields,
            field_pretty=field_pretty,
            evidence_excerpts=evidence_excerpts,
            evaluation=evaluation,
            bibliography=bibliography,
            llm_sections=llm_cache,
        )

    existing_rd["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if llm_cache or not use_llm:
        existing_rd["_report_synthesis_version"] = report_synthesis_version

    status_after = evaluate_rd_indicators(pattern, existing_rd)
    pct = float(status_after["progress_pct"])

    with _store_connect() as conn:
        conn.execute(
            "UPDATE patterns SET rd_indicators_json = ?, rd_progress_pct = ? WHERE id = ?",
            (json.dumps(existing_rd, ensure_ascii=False), pct, int(pattern_id)),
        )
        conn.commit()

    return {
        "ok": True,
        "pattern_id": int(pattern_id),
        "advanced": True,
        "completed_count": status_after["completed_indicators"],
        "total_count": status_after["total_indicators"],
        "progress_pct": status_after["progress_pct"],
        "current_stage": status_after["current_stage"],
        "indicators": status_after,
        "rd_data": existing_rd,
    }


def _derive_economic_analytics(
    pattern: dict[str, Any],
    fields: list[str],
    evaluation: dict[str, Any],
) -> dict[str, Any]:
    """Create illustrative rubric-based projections, not empirical measurements."""
    nsis = float(evaluation.get("nsis") or 0.5)
    sd = evaluation.get("sd_percent") or {}
    x_levels = evaluation.get("x_levels") or {}

    knowledge_x = float(x_levels.get("Knowledge", 5.0))
    sci_x = float(x_levels.get("Scientific", 5.0))
    risk_sd = float(sd.get("Risk", 12.0))
    agency_sd = float(sd.get("Human Agency", 12.0))
    societal_sd = float(sd.get("Societal", 12.0))

    # 1. Projected Supplementary Research Yield (% Lift)
    supp_yield_pct = round(min(96.0, max(24.0, (knowledge_x * 4.2 + sci_x * 3.8 + (100.0 - risk_sd) * 0.35))), 1)

    # 2. Systemic Resource Allocation Efficiency
    res_eff_base = round(44.0 + max(0.0, (10.0 - sci_x) * 1.6), 1)
    res_eff_target = round(min(96.5, res_eff_base + supp_yield_pct * 0.44), 1)
    res_eff_delta = round(res_eff_target - res_eff_base, 1)

    # 3. Macroeconomic Cost-to-Benefit Ratio (BCR)
    bcr_base = "1.15 : 1"
    bcr_mult = round(min(7.8, max(2.2, 1.25 + nsis * 4.6)), 2)
    bcr_target = f"{bcr_mult:.2f} : 1"

    # 4. Downside Risk & Volatility Containment Threshold
    risk_base_val = max(32.0, round(risk_sd * 2.2, 1))
    risk_target_val = max(6.5, round(risk_sd * 0.65, 1))
    risk_reduction = round(risk_base_val - risk_target_val, 1)

    # 5. Socio-Economic Welfare & Equitable Access Index
    gini_base = "0.48 (Fragmented)"
    gini_target_num = max(0.20, round(0.48 - (agency_sd + societal_sd) * 0.005, 2))
    gini_target = f"{gini_target_num:.2f} (Equitable)"
    gini_delta_pct = round((0.48 - gini_target_num) / 0.48 * 100.0, 1)

    metrics = [
        {
            "metric": "Projected Supplementary Research Value Yield",
            "baseline": "Base Model (1.0x)",
            "target": f"Coupled Study (+{supp_yield_pct}%)",
            "delta": f"+{supp_yield_pct}% Value Lift",
            "significance": "Not tested",
            "impact": "Potential acceleration of discovery translation; requires validation with measured data.",
        },
        {
            "metric": "Systemic Capital & Resource Efficiency",
            "baseline": f"{res_eff_base}% utilization",
            "target": f"{res_eff_target}% utilization",
            "delta": f"+{res_eff_delta}% efficiency",
            "significance": "Not tested",
            "impact": "Potential reduction in duplicated work; requires operational measurement.",
        },
        {
            "metric": "Cost-to-Benefit Ratio (BCR)",
            "baseline": bcr_base,
            "target": bcr_target,
            "delta": f"{bcr_mult:.1f}x Multiplier",
            "significance": "Not tested",
            "impact": "Illustrative cost-to-benefit scenario; requires actual cost and outcome data.",
        },
        {
            "metric": "Systemic Downside Risk & Volatility Exposure",
            "baseline": f"{risk_base_val:.1f}% variance",
            "target": f"{risk_target_val:.1f}% variance",
            "delta": f"-{risk_reduction}% Risk Reduction",
            "significance": "Not tested",
            "impact": "Potential risk-reduction scenario; requires a defined risk model and observed outcomes.",
        },
        {
            "metric": "Societal Equitable Access & Adoption Index",
            "baseline": gini_base,
            "target": gini_target,
            "delta": f"+{gini_delta_pct}% scenario difference",
            "significance": "Not tested",
            "impact": "Illustrative access scenario; requires representative distributional data.",
        },
    ]

    years = ["Year 0 (Baseline)", "Year 1 (Pilot)", "Year 2 (Field Adoption)", "Year 3 (Scaled R&D)", "Year 5 (Maturity)"]
    status_quo_trend = [100.0, 103.5, 106.8, 110.2, 115.0]
    growth_rate = 1.0 + (supp_yield_pct / 100.0) * 0.42
    sentinari_trend = [
        100.0,
        round(100.0 * (1.0 + 0.18 * growth_rate), 1),
        round(100.0 * (1.0 + 0.44 * growth_rate), 1),
        round(100.0 * (1.0 + 0.88 * growth_rate), 1),
        round(100.0 * (1.0 + 1.62 * growth_rate), 1),
    ]

    return {
        "metrics": metrics,
        "supp_yield_pct": supp_yield_pct,
        "trajectory": {
            "labels": years,
            "status_quo": status_quo_trend,
            "sentinari_rd": sentinari_trend,
            "status": "illustrative formula scenario; not observed data or a forecast",
        },
    }


def _renumber_report_citations(report: dict[str, Any]) -> dict[str, Any]:
    """Renumber citations [n] and the reference list in order of first appearance in the Discussion.

    Library numbers (e.g. [3], [7], [12]) become [1], [2], [3]. Sources not cited in the discussion
    are already excluded from the bibliography; any stray [n] that no longer maps is removed so a
    citation can never silently point at a different source.
    """
    import copy

    out = copy.deepcopy(report)
    bib = list(out.get("bibliography") or [])
    if not bib:
        return out
    old_nums = [int(b.get("_citation_num") or i) for i, b in enumerate(bib, start=1)]
    discussion = str((out.get("testing_evaluation") or {}).get("discussion") or "")
    order: list[int] = []
    for m in re.finditer(r"\[(\d+)\]", discussion):
        n = int(m.group(1))
        if n in old_nums and n not in order:
            order.append(n)
    order += [n for n in old_nums if n not in order]
    mapping = {old: new for new, old in enumerate(order, start=1)}

    def _fix(text: str) -> str:
        return re.sub(
            r"\[(\d+)\]",
            lambda m: f"[{mapping[int(m.group(1))]}]" if int(m.group(1)) in mapping else "",
            text,
        )

    def _walk(value: Any) -> Any:
        if isinstance(value, str):
            return _fix(value)
        if isinstance(value, list):
            return [_walk(v) for v in value]
        if isinstance(value, dict):
            return {k: _walk(v) for k, v in value.items()}
        return value

    skip = {"bibliography", "_meta", "matrix_evaluation", "matrix_scores", "economic_analytics", "indicators"}
    out = {k: (v if k in skip else _walk(v)) for k, v in out.items()}

    new_bib: list[dict[str, Any]] = []
    for item, old in zip(bib, old_nums):
        new = mapping[old]
        new_bib.append({**item, "_citation_num": new, "citation_key": f"[{new}]"})
    new_bib.sort(key=lambda b: int(b["_citation_num"]))
    out["bibliography"] = new_bib
    if isinstance(out.get("back_matter"), dict):
        out["back_matter"]["references"] = new_bib

    intro = out.get("introduction_framework")
    if isinstance(intro, dict) and isinstance(intro.get("source_evaluations"), list):
        kept = []
        for ev in intro["source_evaluations"]:
            if isinstance(ev, dict) and str(ev.get("source_num") or "").isdigit() and int(ev["source_num"]) in mapping:
                kept.append({**ev, "source_num": mapping[int(ev["source_num"])]})
        intro["source_evaluations"] = kept
    out.setdefault("_meta", {})["citations_renumbered"] = True
    return out


def generate_rd_report(pattern_id: int, *, force: bool = False, use_llm: bool = True) -> dict[str, Any]:
    """Build the 10-section published paper and its separate 5-stage / 15-indicator progress data."""
    adv = advance_pattern_rd_stage(int(pattern_id), target_stage=5, force=force, use_llm=use_llm)
    rd_data = adv["rd_data"]
    indicators_eval = adv["indicators"]

    pattern = get_pattern(int(pattern_id))
    if pattern is None:
        raise ValueError(f"Pattern {pattern_id} not found.")

    fields = _load_fields(str(pattern.get("fields_involved") or "[]"))
    field_pretty = ", ".join(f.replace("-", " ").title() for f in fields) or "Interdisciplinary"

    graph = get_pattern_graph(int(pattern_id))
    n_relations = len(graph.get("relations") or [])
    n_entities = len(
        {(r.get("source_name"), r.get("source_type")) for r in graph.get("relations") or []}
        | {(r.get("target_name"), r.get("target_type")) for r in graph.get("relations") or []}
    )
    evaluation = evaluate_pattern_matrix(
        pattern, graph={"entities": n_entities, "relations": n_relations}
    )

    fm = rd_data.get("front_matter") or {}
    intro = rd_data.get("introduction_framework") or {}
    meth = rd_data.get("methodology_design") or {}
    test_ev = rd_data.get("testing_evaluation") or {}
    back = dict(rd_data.get("back_matter") or {})

    comp_saved = rd_data.get("_comprehensive_sources") if isinstance(rd_data.get("_comprehensive_sources"), dict) else {}
    bibliography = list(comp_saved.get("bibliography") or back.get("references") or [])
    if not bibliography:
        _, bibliography, _ = _gather_comprehensive_sources(pattern, fields, max_docs=_rd_source_limit())

    relevant_nums = _limit_source_nums(
        _relevant_source_nums(_source_evaluations(intro)),
        len(bibliography),
    )
    supporting_nums = _limit_source_nums(
        _supporting_source_nums(_source_evaluations(intro)),
        len(bibliography),
    )
    source_refs_by_document = {
        str(item.get("document_id") or ""): idx
        for idx, item in enumerate(bibliography, start=1)
        if str(item.get("document_id") or "")
    }
    evidence_excerpts = []
    for item in (pattern.get("evidence") or []):
        if not str((item or {}).get("chunk_text") or "").strip():
            continue
        document_id = str(item.get("document_id") or "")
        source_num = source_refs_by_document.get(document_id)
        if source_num is None:
            continue
        cited_excerpt = _source_audit_cited_text(str(item.get("chunk_text") or ""), source_num)
        if cited_excerpt:
            evidence_excerpts.append(
                {
                    "document_id": document_id,
                    "source_title": str(
                        item.get("source_title")
                        or item.get("document_title")
                        or item.get("title")
                        or ""
                    ),
                    "field": str(item.get("field_slug") or item.get("field") or ""),
                    "chunk_text": cited_excerpt,
                }
            )
    bibliography = _relevant_bibliography(
        bibliography,
        _source_evaluations(intro),
        str(test_ev.get("discussion") or ""),
    )
    relevant_nums &= _bibliography_citation_nums(bibliography)
    supporting_nums &= _bibliography_citation_nums(bibliography)
    constructive_nums = _constructive_source_nums(_source_evaluations(intro)) & _bibliography_citation_nums(bibliography)
    relevant_document_ids = {
        str(item.get("document_id") or "")
        for item in bibliography
        if str(item.get("document_id") or "")
    }
    evidence_excerpts = [
        item for item in evidence_excerpts
        if str(item.get("document_id") or "") in relevant_document_ids
    ]
    back["references"] = bibliography
    rec_val = str(back.get("recommended_solutions") or "").strip()
    if not rec_val or "not possible to render any recommendations" in rec_val.lower() or "further analysis and in-depth study" in rec_val.lower():
        back["recommended_solutions"] = _evidence_gap_fallback(
            "recommendation",
            relevant_nums,
        )
    else:
        back["recommended_solutions"] = _evidence_scoped_prose(
            rec_val,
            relevant_nums,
            _evidence_gap_fallback("recommendation", relevant_nums),
        )

    documented: list[str] = []
    benefits_text = str(pattern.get("benefits") or "").strip()
    if benefits_text:
        for line in re.split(r"\n+|\d+\.\s", benefits_text):
            line = line.strip().lstrip("-\u2022 ")
            if len(line) > 20:
                cited_benefit = _evidence_scoped_prose(
                    line[:400],
                    supporting_nums,
                    "",
                )
                if cited_benefit:
                    documented.append(cited_benefit)

    econ_analytics = _derive_economic_analytics(pattern, fields, evaluation)

    report_out = {
        "paper_title": str(fm.get("title") or f"Preliminary Review of {pattern.get('title')}"),
        "pattern_id": int(pattern_id),
        "pattern_title": str(pattern.get("title") or ""),
        "pattern_statement": str(intro.get("hypothesis_formulation") or ""),
        "abstract": _evidence_scoped_prose(
            str(fm.get("abstract") or ""),
            relevant_nums,
            _narrative_gap_fallback("abstract", relevant_nums),
        ),
        "keywords": list(fm.get("keywords") or []),
        "front_matter": fm,
        "introduction_framework": intro,
        "methodology_design": meth,
        "testing_evaluation": test_ev,
        "back_matter": back,
        "recommended_solutions": str(back.get("recommended_solutions") or RECOMMENDED_SOLUTIONS_FALLBACK),
        "economic_analytics": econ_analytics,
        "indicators": indicators_eval,
        # Unified Request R&D Paper keys
        "hypothesis_formulation": str(intro.get("hypothesis_formulation") or ""),
        "mathematical_proof_or_formalism": "No problem-specific proof or formalism is generated or verified by the assessment matrix.",
        "computed_formalism": "The following calculations are rubric outputs only; they are not a formalization or proof of the research claim.",
        "literature_review": {
            "historical_context": str(intro.get("literature_review") or ""),
            "inline_citations": [],
        },
        "documented_benefits": documented[:6],
        "bibliography": bibliography,
        "evidence_excerpts": evidence_excerpts,
        "matrix_scores": {d: round(evaluation["sd_percent"][d], 1) for d in DIMENSIONS},
        "matrix_evaluation": evaluation,
        "_meta": {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "report_version": 11,
            "pattern_status": str(pattern.get("status") or "candidate"),
            "fields": fields,
            "llm_assisted": bool(rd_data.get("_llm_synthesis")),
            "engine": "app/assessment_math.py — generated report sections and heuristic assessment matrix; not an independent validation engine",
        },
    }
    return _renumber_report_citations(report_out)


def get_or_generate_rd_report(pattern_id: int, force: bool = False, use_llm: bool = True) -> dict[str, Any]:
    """Generate once (completing all 5 R&D stages / 15 indicators), cache in the pattern store, and return."""
    ensure_pattern_store()
    if not force:
        with _store_connect() as conn:
            rows = conn.execute(
                "SELECT note FROM future_requests WHERE kind = 'rd_paper' AND pattern_id = ? AND LENGTH(COALESCE(note, '')) > 100 ORDER BY id DESC LIMIT 3",
                (int(pattern_id),),
            ).fetchall()
        for row in rows:
            try:
                cached = json.loads(str(row["note"] or ""))
                if (
                    isinstance(cached, dict)
                    and int((cached.get("_meta") or {}).get("report_version") or 0) >= 11
                    and bool(str((cached.get("back_matter") or {}).get("pestel_analysis") or "").strip())
                    and cached.get("front_matter")
                    and cached.get("back_matter")
                    and bool(str((cached.get("back_matter") or {}).get("recommended_solutions") or "").strip())
                    and isinstance(cached.get("bibliography"), list)
                ):
                    return cached
            except Exception:
                pass
    report = generate_rd_report(int(pattern_id), force=force, use_llm=use_llm)
    payload = json.dumps(report, ensure_ascii=False)
    with _store_connect() as conn:
        conn.execute(
            """
            INSERT INTO future_requests (kind, pattern_id, topic, fields, note, status, updated_at)
            VALUES ('rd_paper', ?, ?, ?, ?, 'generated', datetime('now'))
            """,
            (
                int(pattern_id),
                str(report.get("paper_title") or "")[:300],
                json.dumps(report.get("_meta", {}).get("fields") or []),
                payload,
            ),
        )
        conn.commit()
    return report


_CURVE_COLORS = ["#4f46e5", "#0891b2", "#b45309", "#be185d", "#15803d", "#7c3aed", "#dc2626"]


def _format_prose_with_inline_citations(text: str, max_cite: int | set[int]) -> str:
    """Format prose and math, linking numeric citations to bibliography entries."""
    raw = str(text or "")

    # 1. Extract and preserve mermaid code blocks
    mermaid_blocks: list[str] = []
    def _save_mermaid(m: re.Match[str]) -> str:
        idx = len(mermaid_blocks)
        code = m.group(1).strip()
        mermaid_blocks.append(
            f'<div class="mermaid-diagram-wrap" style="margin:16px 0;background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:16px;text-align:center;">'
            f'<pre class="mermaid">{_html.escape(code)}</pre>'
            f'</div>'
        )
        return f"__MERMAID_BLOCK_{idx}__"

    raw = re.sub(r"```(?:mermaid)?\s*([\s\S]*?)```", _save_mermaid, raw)

    # 2. Extract and preserve display and inline LaTeX math
    math_blocks: list[str] = []
    def _save_math(m: re.Match[str]) -> str:
        idx = len(math_blocks)
        math_content = m.group(0)
        math_blocks.append(math_content)
        return f"__MATH_BLOCK_{idx}__"

    raw = re.sub(r"(\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|\$(?:\\\$|[^\$\n])+\$)", _save_math, raw)

    # 3. Remove model-generated citation markers; listed sources are not proof
    # that an individual sentence is supported by them.
    pass  # Keep [n] markers to link after HTML escaping

    # 4. Escape HTML on prose and hyperlink, [2] citations to bibliography
    escaped = _html.escape(raw)
    allowed_citations = (
        set(range(1, max_cite + 1))
        if isinstance(max_cite, int)
        else max_cite
    )
    if allowed_citations:
        def _link_cite(m: re.Match[str]) -> str:
            num = int(m.group(1))
            if num in allowed_citations:
                return f'<a href="#bib-item-{num}" class="inline-cite">[{num}]</a>'
            return m.group(0)
        escaped = re.sub(r"\[(\d+)\]", _link_cite, escaped)

    # 5. Restore math and mermaid blocks
    for idx, mb in enumerate(math_blocks):
        escaped = escaped.replace(f"__MATH_BLOCK_{idx}__", mb)
    for idx, mm in enumerate(mermaid_blocks):
        escaped = escaped.replace(f"__MERMAID_BLOCK_{idx}__", mm)

    return escaped


def _format_recommended_solutions_html(text: str, max_cite: int | set[int]) -> str:
    """Format recommended solutions with left-aligned black numbering and fitted margins."""
    raw = str(text or "").strip()
    if (
        not raw
        or "not possible to render any recommendations" in raw.lower()
        or "further analysis and in-depth study" in raw.lower()
    ):
        raw = RECOMMENDED_SOLUTIONS_FALLBACK

    items: list[str] = []
    if "\n" in raw:
        items = [line.strip() for line in raw.split("\n") if line.strip()]
    elif re.search(r"\d+\.\s", raw):
        items = [p.strip() for p in re.split(r"\d+\.\s", raw) if p.strip()]
    else:
        sentences = [s.strip() for s in re.split(r"(?<=\.)\s+(?=[A-Z])", raw) if s.strip()]
        if len(sentences) >= 2:
            items = sentences
        else:
            items = [raw]

    html_parts = []
    for idx, item in enumerate(items, start=1):
        clean_item = re.sub(r"^\d+[\.\)]\s*", "", item).strip()
        formatted_prose = _format_prose_with_inline_citations(clean_item, max_cite)
        html_parts.append(
            f"<div class='rec-item' style='display:flex;gap:10px;margin-bottom:10px;align-items:flex-start;font-size:13px;line-height:1.65;color:#1e293b;word-break:break-word;overflow-wrap:anywhere;'>"
            f"<span style='font-weight:700;color:#000000;font-size:13px;min-width:20px;text-align:left;line-height:1.65;'>{idx}.</span>"
            f"<div style='flex:1;min-width:0;'>{formatted_prose}</div>"
            f"</div>"
        )
    return "".join(html_parts)


def _format_apa_ref_html(ref: str, source_url: str = "") -> str:
    """Escape APA reference text and hyperlink any trailing URL or attach a dataset link."""
    escaped = _html.escape(str(ref or ""))
    url_re = re.compile(r"(https?://[^\s<]+|/api/skill-review/documents/\d+/download)")
    if url_re.search(escaped):
        return url_re.sub(r"<a href='\1' target='_blank' rel='noopener'>\1</a>", escaped)
    if source_url:
        s_esc = _html.escape(source_url)
        return f"{escaped} <a href='{s_esc}' target='_blank' rel='noopener'>{s_esc}</a>"
    return escaped


def generate_appendices_zip_bytes(report: dict[str, Any]) -> bytes:
    """Package the full technical appendices into a clean downloadable .zip archive."""
    import io
    import json
    import zipfile
    import hashlib

    pid = report.get("pattern_id") or report.get("id") or "unassigned"
    title = str(report.get("paper_title") or report.get("pattern_title") or "Technical Appendices")
    ev = report.get("evaluation") or {}
    econ = report.get("economic_analytics") or {}
    intro = report.get("introduction_framework") or {}
    source_evals = _source_evaluations(intro)
    test_ev = report.get("testing_evaluation") or {}
    bib = _relevant_bibliography(
        report.get("bibliography") or [],
        source_evals,
        str(test_ev.get("discussion") or ""),
    )
    cited_nums = _bibliography_citation_nums(bib)
    excerpts = [
        item
        for item in (report.get("evidence_excerpts") or [])
        if _cited_source_nums(str(item.get("chunk_text") or "")) & cited_nums
    ]

    # 1. Appendix A: Generic assessment rubric equations, not a proof.
    app_a = (
        "% Sentinari Assessment Matrix - generic rubric equations\n"
        f"% Pattern ID: {pid} - {title}\n\n"
        "\\documentclass[11pt,a4paper]{article}\n"
        "\\usepackage{amsmath,amssymb,amsfonts}\n"
        "\\begin{document}\n\n"
        "\\section*{Appendix A: Generic Assessment Rubric Equations}\n\n"
        "\\textbf{Important:} These equations describe the Sentinari scoring rubric only. "
        "They are not a formalization, proof, or validation of the research claim in this report. "
        "The rubric scores are heuristic and are not empirical measurements.\\\\\n\n"
        "\\subsection*{1. The Dynamic Coupled Gaussian Bell Curve}\n"
        "The baseline sustainability impact $G_i(x)$ for each dimension $i$ across operational scale $x \\in [0, 10]$:\n"
        "\\begin{equation}\n"
        "G_i(x) = A_i \\cdot \\exp\\left( -\\frac{(x - \\mu_i)^2}{2\\sigma_i^2} \\right)\n"
        "\\end{equation}\n"
        "where $\\mu_i$ represents the systemic sweet-spot equilibrium, $\\sigma_i$ denotes systemic tolerance variance, and $A_i$ represents amplitude capacity.\n\n"
        "\\subsection*{2. Standardised Dimension Sustainability Score}\n"
        "\\begin{equation}\n"
        "S_i(x) = \\min\\left(1.0, \\; \\frac{G_i(x)}{A_i}\\right) \\in [0.0, 1.0]\n"
        "\\end{equation}\n\n"
        "\\subsection*{3. Net Sustainable Impact Score (NSIS)}\n"
        "\\begin{equation}\n"
        "\\text{NSIS} = \\sum_{j=1}^{n} W_j \\cdot S_j(x_j), \\quad \\text{with } \\sum_{j=1}^{n} W_j = 1.0\n"
        "\\end{equation}\n\n"
        "\\subsection*{4. Normalized Dimension Impact Percentage}\n"
        "\\begin{equation}\n"
        "\\text{SD}_i(\\%) = \\left( \\frac{W_i \\cdot S_i(x_i)}{\\sum_{j=1}^{n} W_j \\cdot S_j(x_j)} \\right) \\times 100\\%\n"
        "\\end{equation}\n\n"
        "\\subsection*{5. Interdependence Coupling Rules}\n"
        "\\begin{itemize}\n"
        "  \\item \\textbf{Rule A (Intelligence $\\to$ Human Agency):} If $x_{\\text{Intel}} > 7.0$, then $\\mu_{\\text{Agency}} \\leftarrow \\mu_{\\text{Agency}} - 0.4 \\cdot (x_{\\text{Intel}} - 7.0)$ and $\\sigma_{\\text{Agency}} \\leftarrow \\sigma_{\\text{Agency}} - 0.15 \\cdot (x_{\\text{Intel}} - 7.0).\n"
        "  \\item \\textbf{Rule B (Risk $\\to$ Societal/Decision):} If $x_{\\text{Risk}} > 5.0$, then $\\sigma_{\\text{Soc}} \\leftarrow \\sigma_{\\text{Soc}} + 0.3 \\cdot (x_{\\text{Risk}} - 5.0)$ and $\\mu_{\\text{Dec}} \\leftarrow \\mu_{\\text{Dec}} - 0.25 \\cdot (x_{\\text{Risk}} - 5.0).\n"
        "  \\item \\textbf{Rule C (Scientific $\\to$ Knowledge):} If $x_{\\text{Sci}} > 7.0$, then $A_{\\text{Know}} \\leftarrow \\min(1.0, A_{\\text{Know}} + 0.05).\n"
        "\\end{itemize}\n\n"
        "\\end{document}\n"
    )

    # 2. Appendix B: Instantiated Parameters
    app_b_data = {
        "pattern_id": pid,
        "pattern_title": title,
        "nsis": ev.get("nsis"),
        "dimensions": ev.get("dimensions") or DIMENSIONS,
        "operational_levels_x": ev.get("x_levels"),
        "dynamic_parameters": ev.get("dynamic_params"),
        "sustainability_scores_s": ev.get("s_scores"),
        "weights_w": ev.get("weights"),
        "normalized_impact_sd_percent": ev.get("sd_percent"),
        "impact_level_bands": ev.get("level_bands"),
        "rubric_contributions": ev.get("measured"),
        "sustainability_envelope_summary": {
            "mean_envelope": round(sum(ev.get("envelope") or [0]) / max(1, len(ev.get("envelope") or [1])), 4)
        }
    }
    app_b = json.dumps(app_b_data, indent=2, ensure_ascii=False)

    # 3. Appendix C: Recorded source excerpts (not independently verified)
    app_c_lines = [
        "SENTINARI RECORDED SOURCE EXCERPTS - APPENDIX C (NOT INDEPENDENTLY VERIFIED)",
        f"Pattern ID: {pid}",
        f"Title: {title}",
        f"Total Evidence Chunks: {len(excerpts)}",
        "=" * 72,
        "",
    ]
    for i, ex in enumerate(excerpts, start=1):
        app_c_lines.append(f"--- [CHUNK #{i}] Document ID: {ex.get('document_id', 'N/A')} | Field: {ex.get('field', 'General')} ---")
        app_c_lines.append(str(ex.get("chunk_text") or "").strip())
        app_c_lines.append("")
    app_c = "\n".join(app_c_lines)

    # 4. Appendix D: Illustrative formula scenarios, not observed telemetry.
    app_d = json.dumps(econ, indent=2, ensure_ascii=False)

    # 5. References cited in the thesis discussion.
    bib_lines = [
        "SENTINARI REFERENCES (APA-STYLE WORKS CITED)",
        f"Pattern ID: {pid}",
        f"Source record count: {len(bib)}",
        "=" * 72,
        "",
    ]
    for b in bib:
        ckey = b.get("citation_key") or f"[{b.get('_citation_num')}]"
        fref = b.get("full_reference") or ""
        surl = b.get("source_url") or ""
        bib_lines.append(f"{ckey} {fref}")
        if surl:
            bib_lines.append(f"    Source URL/DOI: {surl}")
        bib_lines.append("")
    bib_text = "\n".join(bib_lines)

    # 6. Verification Manifest
    files = {
        "APPENDIX_A_ASSESSMENT_RUBRIC_EQUATIONS.tex": app_a.encode("utf-8"),
        "APPENDIX_B_INSTANTIATED_PARAMETERS.json": app_b.encode("utf-8"),
        "APPENDIX_C_RECORDED_EVIDENCE_EXCERPTS.txt": app_c.encode("utf-8"),
        "APPENDIX_D_ILLUSTRATIVE_SCENARIOS.json": app_d.encode("utf-8"),
        "BIBLIOGRAPHY_APA7_WORKS_CITED.txt": bib_text.encode("utf-8"),
    }

    manifest_lines = [
        "SENTINARI CRYPTOGRAPHIC VERIFICATION & AUDIT MANIFEST",
        f"Generated for Pattern ID: {pid}",
        "=" * 72,
        "",
    ]
    for fname, data in files.items():
        sha = hashlib.sha256(data).hexdigest()
        manifest_lines.append(f"SHA256 ({fname}) = {sha}")
    manifest_lines.append("")
    manifest_lines.append("Author: Dr. Pierre C. Wepener (Inspirari Research Initiative)")
    manifest_lines.append("SHA-256 hashes support file-integrity checks; they do not certify scientific validity.")
    files["VERIFICATION_SHA256_MANIFEST.txt"] = "\n".join(manifest_lines).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for fname, data in files.items():
            z.writestr(fname, data)
    return buf.getvalue()


def render_rd_report_html(report: dict[str, Any], is_admin: bool = False) -> str:
    """Render the unified 7-Section (15-Indicator) + Request R&D Validation Paper with Section 2 Benefits and Full Assessment Matrix Rubric."""
    e = _html.escape
    fm = report.get("front_matter") or {}
    intro = report.get("introduction_framework") or {}
    meth = report.get("methodology_design") or {}
    test_ev = report.get("testing_evaluation") or {}
    back = report.get("back_matter") or {}
    ind_info = report.get("indicators") or {}

    lit = report.get("literature_review") or {}
    source_evals = _source_evaluations(intro)
    assessed_supporting_nums = _supporting_source_nums(source_evals)
    bib = _relevant_bibliography(
        report.get("bibliography") or back.get("references") or [],
        source_evals,
        str(test_ev.get("discussion") or ""),
    )
    bib_citation_nums = _bibliography_citation_nums(bib)
    relevant_nums = _relevant_source_nums(source_evals) & bib_citation_nums
    supporting_nums = _supporting_source_nums(source_evals) & bib_citation_nums
    constructive_nums = _constructive_source_nums(source_evals) & bib_citation_nums
    assessed_constructive_nums = _constructive_source_nums(source_evals)
    meta = report.get("_meta") or {}
    ev = report.get("matrix_evaluation") or {}
    sd: dict[str, float] = report.get("matrix_scores") or {}

    pid = int(report.get("pattern_id") or 0)
    keywords = report.get("keywords") or fm.get("keywords") or []
    kw_pills = "".join(f"<span class='kw-pill'>{e(str(k))}</span>" for k in keywords)

    stages = ind_info.get("stages") or []
    stage_boxes = "".join(
        f"<div class='stage-box{' done' if s.get('done') else ''}'>"
        f"<b>{e(str(s.get('name') or ''))}</b>"
        f"<span>{int(s.get('completed') or 0)}/{int(s.get('total') or 3)} indicators ({float(s.get('percent') or 0):.0f}%)</span>"
        "</div>"
        for s in stages
    )

    objectives = intro.get("objectives") or []

    # 1. Calibrate Assessment Matrix Rubric & Dynamic Bands from new-assessment-matrix.xlsx
    s_scores_dict = ev.get("s_scores") or {}
    bands = {
        d: am._level_band(float(s_scores_dict.get(d, 0.0)) * 100.0)
        for d in DIMENSIONS
    }
    nsis = float(ev.get("nsis") or 0.0)
    overall_band = am._level_band(nsis * 100.0)
    overall_band_class = "overall-high" if "Level 3" in overall_band else ("overall-med" if "Level 2" in overall_band else "overall-low")

    def band_class(label: str) -> str:
        return "band-3" if "Level 3" in label else ("band-2" if "Level 2" in label else "band-1")

    # 2. Section 2: Documented Benefits of Challenging In-Depth Analysis
    documented_benefits = report.get("documented_benefits") or []
    if not documented_benefits:
        raw_b = str((report.get("pattern") or {}).get("benefits") or "")
        if raw_b:
            documented_benefits = [line.strip().lstrip("-• 0123456789.") for line in re.split(r"\n+|\d+\.\s", raw_b) if len(line.strip()) > 15]

    benefit_cards = []
    for idx, b_text in enumerate(documented_benefits, start=1):
        clean_text = re.sub(r"^\d+[\.\)]\s*", "", str(b_text)).strip()
        val_text = _evidence_scoped_prose(
            clean_text,
            supporting_nums,
            _narrative_gap_fallback("benefits", relevant_nums),
        )
        fmt_text = _format_prose_with_inline_citations(val_text, bib_citation_nums)
        benefit_cards.append(
            f"<div class='benefit-card'>"
            f"<span class='benefit-num'>{idx}.</span>"
            f"<div class='benefit-body'>{fmt_text}</div>"
            f"</div>"
        )
    benefits_cards_html = "".join(benefit_cards)
    if not benefits_cards_html:
        benefits_cards_html = (
            f"<div class='benefit-card'><span class='benefit-num'>1.</span>"
            f"<div class='benefit-body'>No source-cited benefits can be presented; recorded potential benefits remain unverified.</div></div>"
        )

    # 3. Parameter Guide & Explanatory Tag Legend
    param_guide_html = f"""
    <div class="param-guide-card">
      <div class="param-guide-header">
        <span class="guide-icon">&#128218;</span>
        <div>
          <div class="guide-title">Academic Mathematical Parameter Guide &amp; Variable Definitions</div>
          <div class="guide-subtitle">A demystified, plain-language reference explaining each mathematical abbreviation in the Sentinari Assessment Matrix to make the formal evaluation accessible and transparent.</div>
        </div>
      </div>
      <div class="param-grid">
        <div class="param-card">
          <span class="param-badge badge-blue">x<sub>i</sub> &bull; Operational Evidence Level</span>
          <p class="param-desc">Measures the real empirical evidence depth, knowledge graph mass (entities &amp; relations), source breadth, and extraction pipeline confidence on an objective 0 to 10 scale.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-indigo">&mu;<sub>i</sub> (u<sub>i</sub>) &bull; Equilibrium Sweet Spot</span>
          <p class="param-desc">The dynamic target mean center where dimension sustainability reaches optimal equilibrium. Deviations trigger non-linear feedback adjustments under coupling rules.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-purple">&sigma;<sub>i</sub> (o<sub>i</sub>) &bull; Sensitivity Bandwidth</span>
          <p class="param-desc">The tolerance bandwidth governing drop-off. Narrower values enforce strict stability, while wider values permit flexible exploratory operation without steep penalty.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-emerald">A<sub>i</sub> &bull; Peak Capacity Ceiling</span>
          <p class="param-desc">The theoretical maximum capacity amplitude achievable for this dimension under non-linear systemic coupling and cross-disciplinary interaction dynamics.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-amber">S<sub>i</sub>(x) &bull; Sustainability Capacity Function</span>
          <p class="param-desc">Standardized 0% to 100% capacity score evaluated as G<sub>i</sub>(x) / A<sub>i</sub> at the measured operational level, representing systemic health and longevity.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-cyan">W<sub>i</sub> &bull; Dimensional Policy Weight</span>
          <p class="param-desc">The strategic governance weight assigned to each dimension (all 7 weights sum strictly to 1.0), emphasizing foundational Knowledge (0.20) and Scientific Discovery (0.18).</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-teal">SD<sub>i</sub>(%) &bull; Normalized Impact Share</span>
          <p class="param-desc">The dimension's proportional percentage share of total Net Sustainable Impact (W<sub>i</sub> &middot; S<sub>i</sub>(x) / NSIS &times; 100). Across all 7 dimensions, these shares sum to 100%.</p>
        </div>
        <div class="param-card">
          <span class="param-badge badge-rose">NSIS &bull; Net Sustainable Impact Score</span>
          <p class="param-desc">The unified composite impact index (&sum; W<sub>j</sub> &middot; S<sub>j</sub>(x)). Ranging 0.0 to 1.0 (or 0% to 100%), it benchmarks the overarching transformative impact of the R&amp;D study.</p>
        </div>
      </div>
      <div class="band-legend-strip">
        <span class="band-legend-title">Authoritative Impact Bands (Calibrated from new-assessment-matrix.xlsx):</span>
        <span class="band-chip chip-level-1"><b>Level 1 (Low Impact):</b> 1 &ndash; 15%</span>
        <span class="band-chip chip-level-2"><b>Level 2 (Medium Impact):</b> 16 &ndash; 50%</span>
        <span class="band-chip chip-level-3"><b>Level 3 (High Impact):</b> 51 &ndash; 100%</span>
      </div>
    </div>
    """

    # 4. Full Comprehensive Assessment Matrix Rubric Table
    rubric_rows_list = []
    for d in DIMENSIONS:
        r_info = am.ASSESSMENT_MATRIX_RUBRIC.get(d, {})
        full_title = r_info.get("title", f"{d} Impact")
        low_t = r_info.get("low", "")
        med_t = r_info.get("med", "")
        high_t = r_info.get("high", "")
        ind_t = r_info.get("indicators", "")

        x_val = float((ev.get("x_levels") or {}).get(d, 0.0))
        s_val = float(s_scores_dict.get(d, 0.0))
        w_val = float(am.WEIGHTS.get(d, 0.0))
        sd_val = float(sd.get(d, 0.0))

        active_b = bands.get(d, "Low Impact (Level 1)")
        low_cls = "rubric-active-low" if active_b == "Low Impact (Level 1)" else ""
        med_cls = "rubric-active-med" if active_b == "Medium Impact (Level 2)" else ""
        high_cls = "rubric-active-high" if active_b == "High Impact (Level 3)" else ""

        low_tag = "<div class='active-badge-tag active-tag-low'>&#9679; Active Level 1</div>" if low_cls else ""
        med_tag = "<div class='active-badge-tag active-tag-med'>&#10003; Active Level 2</div>" if med_cls else ""
        high_tag = "<div class='active-badge-tag active-tag-high'>&#10003; Active Level 3</div>" if high_cls else ""

        rubric_rows_list.append(
            f"<tr>"
            f"<td>"
            f"<div class='rubric-dim-head'>{e(full_title)}</div>"
            f"<div class='rubric-dim-scores'>"
            f"<b>x<sub>i</sub>:</b> {x_val:.2f} (Level)<br>"
            f"<b>S<sub>i</sub>(x):</b> {s_val*100:.1f}% (Cap)<br>"
            f"<b>W<sub>i</sub>:</b> {w_val:.2f} &middot; <b>SD<sub>i</sub>:</b> {sd_val:.1f}%"
            f"</div>"
            f"<div style='margin-top:4px;'><span class='band {band_class(active_b)}' style='font-size:11px;font-weight:700;'>{e(active_b)}</span></div>"
            f"</td>"
            f"<td class='{low_cls}'>{low_tag}{e(low_t)}</td>"
            f"<td class='{med_cls}'>{med_tag}{e(med_t)}</td>"
            f"<td class='{high_cls}'>{high_tag}{e(high_t)}</td>"
            f"<td style='font-size:11px;color:#475569;'>{e(ind_t)}</td>"
            f"</tr>"
        )
    rubric_rows_html = "".join(rubric_rows_list)

    # 5. Clean Measured Contributions Breakdown (replaces black box)
    measured_items = []
    for d in DIMENSIONS:
        m_data = (ev.get("measured") or {}).get(d, {}) or {}
        contribs = m_data.get("contributions", {})
        x_level = float((ev.get("x_levels") or {}).get(d, 0.0))
        contrib_chips = " &middot; ".join(f"<span style='color:#334155;'>{e(k.replace('_', ' ').title())}: <b>{v:.2f}</b></span>" for k, v in contribs.items())
        measured_items.append(
            f"<div class='measured-item'>"
            f"<div class='measured-item-head'><span>{e(d)}</span><span style='color:#0284c7;font-family:Consolas,monospace;'>x<sub>i</sub> = {x_level:.2f}</span></div>"
            f"<div style='font-size:11px;color:#64748b;'>{contrib_chips}</div>"
            f"</div>"
        )
    measured_html = (
        f"<div class='measured-card'>"
        f"<div class='measured-card-title'>Empirical Operational Level Contributions (Extracted from Knowledge Store)</div>"
        f"<div class='measured-grid'>{''.join(measured_items)}</div>"
        f"</div>"
    )

    # 6. Universal Prose Citation Validation
    hypothesis_text = str(report.get("hypothesis_formulation") or report.get("pattern_statement") or intro.get("problem_statement") or "")
    problem_text = str(intro.get("problem_statement") or hypothesis_text)
    lit_raw_text = str(intro.get("literature_review") or lit.get("historical_context") or "")
    problem_text_val = _evidence_scoped_prose(
        problem_text,
        supporting_nums,
        _narrative_gap_fallback("problem statement", relevant_nums),
    )
    problem_html = _format_prose_with_inline_citations(problem_text_val, bib_citation_nums)

    hyp_text_val = _evidence_scoped_prose(
        hypothesis_text,
        supporting_nums,
        _narrative_gap_fallback("thesis", relevant_nums),
    )
    hyp_html = _format_prose_with_inline_citations(hyp_text_val, bib_citation_nums)

    lit_val = _evidence_scoped_prose(
        lit_raw_text,
        relevant_nums,
        _narrative_gap_fallback("literature review", relevant_nums),
    )
    lit_html = _format_prose_with_inline_citations(lit_val, bib_citation_nums)

    objectives_val = _evidence_scoped_prose(
        "\n\n".join(str(o) for o in objectives),
        supporting_nums,
        _narrative_gap_fallback("objectives", relevant_nums),
    )
    objectives_html = f"<li>{_format_prose_with_inline_citations(objectives_val, bib_citation_nums)}</li>"

    arch_val = _evidence_scoped_prose(
        str(meth.get("system_architecture") or ""),
        supporting_nums,
        _narrative_gap_fallback("system architecture", relevant_nums),
    )
    arch_html = _format_prose_with_inline_citations(arch_val, bib_citation_nums)

    specs_val = _evidence_scoped_prose(
        str(meth.get("technical_specifications") or ""),
        supporting_nums,
        _narrative_gap_fallback("technical specifications", relevant_nums),
    )
    specs_html = _format_prose_with_inline_citations(specs_val, bib_citation_nums)

    setup_val = _evidence_scoped_prose(
        str(test_ev.get("experimental_setup") or ""),
        supporting_nums,
        _narrative_gap_fallback("setup", relevant_nums),
    )
    setup_html = _format_prose_with_inline_citations(setup_val, bib_citation_nums)

    results_val = _evidence_scoped_prose(
        str(test_ev.get("data_analysis_results") or ""),
        supporting_nums,
        _narrative_gap_fallback("results", relevant_nums),
    )
    results_html = _format_prose_with_inline_citations(results_val, bib_citation_nums)

    discussion_fallback = _discussion_gap_fallback(relevant_nums)
    disc_val = _evidence_scoped_prose(
        str(test_ev.get("discussion") or ""),
        relevant_nums,
        discussion_fallback,
    )
    disc_html = _format_prose_with_inline_citations(disc_val, bib_citation_nums)
    _tally = _discussion_stance_tally(source_evals, _cited_source_nums(disc_val) & bib_citation_nums)
    if sum(_tally.values()):
        disc_html += (
            "</p><p class='body' style='font-size:12px;color:#475569;border-top:1px solid #e2e8f0;padding-top:8px;'>"
            f"<b>Evidence weighed:</b> {_tally['strengthen']} source(s) strengthen, "
            f"{_tally['qualify']} qualify and {_tally['challenge']} challenge the thesis. "
            "Stances come from an automated per-source review and are unverified; only sources cited above are counted."
        )
        _cited_for_domains = _cited_source_nums(disc_val) & bib_citation_nums
        _domains = sorted({
            str(it.get("field") or "").replace("-", " ").title()
            for it in source_evals
            if str(it.get("source_num") or "").isdigit() and int(it["source_num"]) in _cited_for_domains and it.get("field")
        })
        if _domains:
            disc_html += f" Scientific domains represented in the cited evidence: {_e_join(_domains)}."

    conc_raw = str(back.get("conclusion") or "").strip()
    prereq_raw = str(back.get("deployment_prerequisites") or "").strip()
    viab_combined = conc_raw
    if prereq_raw and prereq_raw not in conc_raw:
        viab_combined = f"{conc_raw}\n\n{prereq_raw}".strip() if conc_raw else prereq_raw
    conclusion_fallback = _report_evidence_gap_fallback(
        "conclusion",
        relevant_nums,
        assessed_supporting_nums,
    )
    viab_val = _evidence_scoped_prose(
        viab_combined,
        relevant_nums,
        conclusion_fallback,
    )
    viab_html = "".join(
        f"<p class='body'>{_format_prose_with_inline_citations(paragraph, bib_citation_nums)}</p>"
        for paragraph in viab_val.split("\n\n")
        if paragraph.strip()
    ) or "<p class='body'>Conclusion pending independent review.</p>"

    future_val = _evidence_scoped_prose(
        str(back.get("future_scope") or ""),
        supporting_nums,
        _narrative_gap_fallback("future scope", relevant_nums),
    )
    future_html = _format_prose_with_inline_citations(future_val, bib_citation_nums)

    rec_sol_raw = str(
        report.get("recommended_solutions")
        or back.get("recommended_solutions")
        or ""
    ).strip()
    if (
        not rec_sol_raw
        or "not possible to render any recommendations" in rec_sol_raw.lower()
        or "further analysis and in-depth study" in rec_sol_raw.lower()
    ):
        # `pattern` / `field_pretty` are not defined in the render scope (previous NameError).
        rec_sol_raw = RECOMMENDED_SOLUTIONS_FALLBACK
    rec_sol_raw = _evidence_scoped_prose(
        rec_sol_raw,
        relevant_nums,
        _report_evidence_gap_fallback(
            "recommendation",
            relevant_nums,
            assessed_supporting_nums,
        ),
    )
    rec_sol_html = _format_recommended_solutions_html(rec_sol_raw, bib_citation_nums)

    pestel_raw = str(back.get("pestel_analysis") or report.get("pestel_analysis") or "").strip()
    if not pestel_raw:
        pestel_raw = (
            "A source-grounded PESTEL assessment could not be generated from the current evidence. "
            "The six dimensions and their global implications remain undetermined pending relevant sources."
        )
    pestel_val = _evidence_scoped_prose(
        pestel_raw,
        relevant_nums,
        "No relevant cited evidence is available for a defensible global PESTEL assessment.",
    )
    pestel_html = _pestel_html(pestel_raw, bib_citation_nums)

    raw_arch_nodes = meth.get("architecture_nodes") or []
    arch_nodes = [
        _evidence_scoped_prose(str(node), supporting_nums, "").strip()
        for node in raw_arch_nodes
    ]
    arch_nodes = [
        node for node in arch_nodes
        if node and node != "Uncited or unverified sentence(s) were omitted."
    ] or [
        "Proposed: define the question",
        "Review cited evidence",
        "Design reproducible validation",
        "Seek independent review",
    ]
    arch_flow_html = "<span class='arch-arrow'>&rarr;</span>".join(
        f"<span class='arch-node'>{e(str(n))}</span>" for n in arch_nodes
    )

    bib_rows_list: list[str] = []
    for idx, b in enumerate(bib, start=1):
        citation_num = int(b.get("_citation_num") or idx)
        role = str(b.get("role") or "Cited Library Dataset")
        fref = _format_apa_ref_html(str(b.get("full_reference") or ""), str(b.get("source_url") or ""))
        bib_rows_list.append(
            f"<div class='bib-item' id='bib-item-{citation_num}'>"
            f"<div class='bib-num'>{citation_num}.</div>"
            f"<div class='bib-content'>"
            f"<p class='bib-ref'>{fref}</p>"
            f"<span class='bib-role'>{e(role)}</span>"
            f"</div>"
            f"</div>"
        )
    bib_rows = "".join(bib_rows_list)
    if not bib_rows:
        bib_rows = "<div class='bib-item'><p class='bib-ref'>No citation-ready source documents recorded for this pattern's evidence yet.</p></div>"

    appendices = back.get("appendices") or []
    appendices_html = "".join(
        f"<li>{_format_prose_with_inline_citations(str(a), bib_citation_nums)}</li>"
        for a in appendices
    )

    sd_rows = "".join(
        "<div class='sdrow'>"
        f"<div class='sdhead'><span>{e(d)}<span class='band {band_class(str(bands.get(d, '')))}'>{e(str(bands.get(d, '')))}</span></span>"
        f"<span class='val'>x = {float((ev.get('x_levels') or {}).get(d, 0)):.2f} &middot; SD = {float(sd.get(d, 0)):.1f}%</span></div>"
        f"<div class='track'><div class='fill' style='width:{max(0.0, min(100.0, float(sd.get(d, 0)))):.0f}%'></div></div>"
        "</div>"
        for d in DIMENSIONS
    )

    calc_rows = "".join(
        "<tr>"
        f"<td><b>{e(d)}</b></td>"
        f"<td>{float((ev.get('x_levels') or {}).get(d, 0)):.2f}</td>"
        f"<td>{float((ev.get('dynamic_params') or {}).get(d, {}).get('mu', 0)):.2f}</td>"
        f"<td>{float((ev.get('dynamic_params') or {}).get(d, {}).get('sigma', 0)):.2f}</td>"
        f"<td>{float((ev.get('dynamic_params') or {}).get(d, {}).get('A', 0)):.2f}</td>"
        f"<td>{float((ev.get('s_scores') or {}).get(d, 0)):.3f}</td>"
        f"<td>{WEIGHTS.get(d, 0):.2f}</td>"
        f"<td>{float(sd.get(d, 0)):.1f}%</td>"
        f"<td class='{band_class(str(bands.get(d, '')))}'>{e(str(bands.get(d, '')))}</td>"
        "</tr>"
        for d in DIMENSIONS
    )

    formalism = _canonical_latex()
    computed = _computed_formalism_latex(ev)
    abstract_text = _evidence_scoped_prose(
        str(report.get("abstract") or fm.get("abstract") or ""),
        relevant_nums,
        _narrative_gap_fallback("abstract", relevant_nums),
    )
    abs_words = len(abstract_text.split())

    raw_impl = meth.get("implementation_process")
    impl_steps: list[str] = []
    if isinstance(raw_impl, list):
        impl_steps = [str(x).strip() for x in raw_impl if str(x).strip()]
    elif isinstance(raw_impl, str) and raw_impl.strip():
        s = raw_impl.strip()
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    impl_steps = [str(x).strip() for x in parsed if str(x).strip()]
            except Exception:
                pass
        if not impl_steps:
            if "\n" in s:
                impl_steps = [line.strip() for line in s.split("\n") if line.strip()]
            elif re.search(r"['\"], ['\"]", s):
                impl_steps = [part.strip().strip("'\"[]") for part in re.split(r"['\"], ['\"]", s) if part.strip()]
            else:
                impl_steps = [s]

    impl_text = _evidence_scoped_prose(
        "\n\n".join(impl_steps),
        supporting_nums,
        _narrative_gap_fallback("implementation", relevant_nums),
    )
    impl_html = f"<p class='body'>{_format_prose_with_inline_citations(impl_text, bib_citation_nums)}</p>"

    curve_payload = json.dumps(
        {
            "labels": ev.get("curve_x") or [],
            "curves": ev.get("curves") or {},
            "envelope": ev.get("envelope") or [],
            "dimensions": list(DIMENSIONS),
            "x_levels": [float((ev.get("x_levels") or {}).get(d, 0)) for d in DIMENSIONS],
            "mu_levels": [float((ev.get("dynamic_params") or {}).get(d, {}).get("mu", 0)) for d in DIMENSIONS],
            "sd_percent": [float(sd.get(d, 0)) for d in DIMENSIONS],
        },
        ensure_ascii=False,
    )

    econ = report.get("economic_analytics")
    if not econ:
        econ = _derive_economic_analytics(
            {"title": report.get("pattern_title"), "confidence": 0.8},
            list(meta.get("fields") or []),
            ev,
        )

    econ_rows = "".join(
        "<tr>"
        f"<td><b>{e(m.get('metric', ''))}</b></td>"
        f"<td>{e(m.get('baseline', ''))}</td>"
        f"<td>{e(m.get('target', ''))}</td>"
        f"<td style='color:#15803d;font-weight:700;'>{e(m.get('delta', ''))}</td>"
        f"<td><span class='ind-tag'>{e(m.get('significance', ''))}</span></td>"
        f"<td style='text-align:left;font-size:12px;font-family:system-ui,sans-serif;'>{e(m.get('impact', ''))}</td>"
        "</tr>"
        for m in (econ.get("metrics") or [])
    )
    generated = str(meta.get("generated_at") or "")
    pct_done = float(ind_info.get("progress_pct") or 100.0)
    ind_done = int(ind_info.get("completed_indicators") or 15)

    design_applicable = False
    eng_trial = None
    workbench_rec_additions: list[str] = []
    try:
        from .theoretical_engineering import (
            DB_PATH as _ENG_DB_PATH,
            extract_substantive_workbench_recommendations,
            get_theoretical_engineering_trial,
            is_engineering_design_applicable,
        )
        design_applicable = is_engineering_design_applicable(
            pid,
            str(report.get("pattern_title") or report.get("paper_title") or ""),
            str(report.get("pattern_statement") or ""),
            list(meta.get("fields") or []),
        )
        if design_applicable:
            # CAD generation is intentionally queued from the report UI. Do not
            # invoke Gemma or CadQuery while rendering the R&D paper.
            eng_trial = None
        else:
            # Read any cached workbench row read-only so valid architectural/operational arguments
            # can be folded into Section 6 Recommendations without rendering the Engineering Workbench
            try:
                with sqlite3.connect(f"file:///{_ENG_DB_PATH.as_posix()}?mode=ro", uri=True) as _econn:
                    _econn.row_factory = sqlite3.Row
                    _erow = _econn.execute(
                        "SELECT steps_json FROM theoretical_engineering WHERE pattern_id = ?",
                        (int(pid),),
                    ).fetchone()
                    if _erow and _erow["steps_json"]:
                        workbench_rec_additions = extract_substantive_workbench_recommendations(
                            {"steps": json.loads(str(_erow["steps_json"]))}
                        )
            except Exception:
                pass
    except Exception:
        pass

    if workbench_rec_additions:
        extra_block = "\n".join(workbench_rec_additions)
        rec_sol_raw = f"{rec_sol_raw}\n\n{extra_block}".strip() if rec_sol_raw else extra_block
        rec_sol_raw = _evidence_scoped_prose(
            rec_sol_raw,
            relevant_nums,
            _report_evidence_gap_fallback(
                "recommendation",
                relevant_nums,
                assessed_supporting_nums,
            ),
        )
    rec_sol_html = _format_recommended_solutions_html(rec_sol_raw, bib_citation_nums)

    workbench_section_html = ""
    workbench_nav_btn_html = ""
    has_mermaid_diagram = False

    if design_applicable and eng_trial:
        eng_steps_html_parts = []
        if eng_trial.get("steps"):
            steps_dict = eng_trial["steps"]
            step_keys = [
                ("define_need", "1. Define the Need"),
                ("establish_requirements", "2. Establish Requirements"),
                ("generate_concepts", "3. Generate Concepts"),
                ("select_architecture", "4. Select an Architecture"),
                ("preliminary_design", "5. Develop Preliminary Design"),
                ("critical_behavior", "6. Analyze Critical Behavior"),
                ("detailed_design", "7. Complete Detailed Design"),
                ("prototype_and_test", "8. Prototype and Test"),
                ("verify", "9. Verify"),
                ("validate_and_release", "10. Validate and Release"),
            ]
            for key, label in step_keys:
                st = steps_dict.get(key) or {}
                st_title = st.get("title") or label
                st_content = str(st.get("content") or "").strip()
                st_content = re.sub(r"^(?:#{1,4}\s*)?(?:Step\s*)?\d+[\.\:\-\s]*[^\n\r]*\n", "", st_content).strip()
                fmt_content = _format_prose_with_inline_citations(st_content, bib_citation_nums)
                eng_steps_html_parts.append(
                    f"<div class='eng-step-card' id='eng-step-{key}'>"
                    f"<div class='eng-step-head'>"
                    f"<span class='eng-step-num'>{label.split('.')[0]}</span>"
                    f"<span class='eng-step-title'>{e(st_title)}</span>"
                    f"</div>"
                    f"<div class='eng-step-body'>{fmt_content}</div>"
                    f"</div>"
                )
        eng_steps_html = "".join(eng_steps_html_parts)

        eng_cad_svg = str((eng_trial or {}).get("cad_svg") or "").strip()
        eng_openscad_code = str((eng_trial or {}).get("openscad_code") or "").strip()
        cad_drawing_html = ""
        if eng_cad_svg:
            cad_drawing_html = (
                f'<div class="cad-drawing-wrap" style="margin:20px 0;background:#070e1b;border:1px solid #1e3a5f;border-radius:10px;padding:16px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;padding-bottom:10px;border-bottom:1px solid #1e293b;flex-wrap:wrap;gap:8px;">'
                f'<div style="font-weight:700;font-size:13px;color:#38bdf8;">Engineering CAD Technical Drawing &mdash; ISO 128-3 / BS 8888 Orthographic Blueprint</div>'
                f'<div style="display:flex;gap:8px;align-items:center;">'
                f'<a class="top-btn" href="/api/patterns/{pid}/theoretical-engineering/download-svg" download="pattern_{pid}_cad_drawing.svg" style="background:#0284c7;color:#fff;font-size:11.5px;padding:5px 12px;text-decoration:none;border-radius:6px;font-weight:600;">Download SVG Vector</a>'
                f'<a class="top-btn" href="/api/patterns/{pid}/theoretical-engineering/download-cad" download="pattern_{pid}_cad_model.scad" style="background:#059669;color:#fff;font-size:11.5px;padding:5px 12px;text-decoration:none;border-radius:6px;font-weight:600;">Download 3D OpenSCAD (.scad)</a>'
                f'</div></div>'
                f'<div style="width:100%;overflow-x:auto;text-align:center;background:#040812;border-radius:6px;padding:8px 0;border:1px solid #0f1f38;">{eng_cad_svg}</div>'
                f'</div>'
            )

        eng_diagram_html = ""
        diagram_code = str((eng_trial or {}).get("mermaid_diagram") or "").strip()
        if diagram_code:
            has_mermaid_diagram = True
            eng_diagram_html = (
                f'<div class="mermaid-diagram-wrap" style="margin:16px 0;background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;padding:16px;text-align:center;">'
                f'<div style="font-weight:700;font-size:12.5px;color:#334155;margin-bottom:10px;">Conceptual Architecture Flow &mdash; {e(str(report.get("paper_title") or ""))}</div>'
                f'<pre class="mermaid">{_html.escape(diagram_code)}</pre>'
                f'</div>'
            )

        eng_prototype_code = str((eng_trial or {}).get("prototype_code") or "")
        eng_matlab_code = str((eng_trial or {}).get("matlab_code") or "")
        eng_status_summary = e(
            str((eng_trial or {}).get("summary") or
                "Engineering draft unavailable; no execution or validation is implied.")
        )

        handbook_registry_html = ""
        try:
            from .engineering_formulas import detect_engineering_vocations, generate_handbook_formulas_html
            vocs = detect_engineering_vocations(
                str(report.get("paper_title") or ""),
                str(report.get("domain") or "")
            )
            handbook_registry_html = generate_handbook_formulas_html(vocs)
        except Exception:
            pass

        workbench_nav_btn_html = (
            '<a class="top-btn" href="#theoretical-engineering-section" '
            'style="background:#fef3c7;color:#92400e;border-color:#fde68a;font-weight:700;">'
            '&#9881;&#65039; Engineer in Theory</a>'
        )
        workbench_section_html = f"""
  <!-- THEORETICAL ENGINEERING WORKBENCH: "ENGINEER THIS SYSTEM IN THEORY" -->
  <section class="card" id="theoretical-engineering-section" style="border-top:4px solid #f59e0b;">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px;">
      <div>
        <h3 class="sec" style="margin:0;">&#9881;&#65039; Theoretical Engineering Workbench: "Engineer this System in Theory"</h3>
        <p class="body" style="font-size:13px;color:#475569;margin-top:4px;">Gemma drafted a 10-step engineering walkthrough, ISO 128 CAD drawing, and parametric simulation code for this design-applicable pattern.</p>
      </div>
      <div style="display:flex;align-items:center;gap:8px;">
        <span class="ind-tag" style="background:#fffbeb;color:#92400e;border-color:#fde68a;font-weight:700;">Engineering Design Blueprint</span>
      </div>
    </div>

    <div style="margin-top:14px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;" class="top-actions">
      <button type="button" class="top-btn" onclick="runEngineeringTrial()" style="background:#0f172a;color:#fff;font-weight:700;border:none;cursor:pointer;padding:8px 16px;">Generate Engineering Draft with Gemma</button>
      <a class="top-btn" href="/api/patterns/{pid}/theoretical-engineering/download-prototype" download="pattern_{pid}_prototype_sim.py" onclick="downloadPrototypeFile(); return false;" style="background:#4338ca;color:#fff;border-color:#4338ca;font-weight:700;padding:8px 16px;cursor:pointer;">Download Prototype (.py)</a>
      <a class="top-btn" href="/api/patterns/{pid}/theoretical-engineering/download-matlab" download="pattern_{pid}_sim_model.m" onclick="downloadMatlabFile(); return false;" style="background:#0284c7;color:#fff;border-color:#0284c7;font-weight:700;padding:8px 16px;cursor:pointer;">Download MATLAB (.m)</a>
      <a class="top-btn" href="/api/patterns/{pid}/theoretical-engineering/download-cad" download="pattern_{pid}_cad_model.scad" onclick="downloadCadFile(); return false;" style="background:#059669;color:#fff;border-color:#059669;font-weight:700;padding:8px 16px;cursor:pointer;">Download 3D CAD (.scad)</a>
      <span id="engTrialSpinner" style="display:none;font-size:12px;color:#b45309;font-weight:600;">Gemma is drafting the engineering walkthrough...</span>
    </div>

    <p class="body" style="font-size:12px;color:#7c2d12;background:#fff7ed;border:1px solid #fdba74;border-radius:8px;padding:10px 14px;margin-top:12px;">{eng_status_summary} Treat all steps and code as proposals until independently reviewed and executed.</p>

    <div style="margin-top:18px;">
      {cad_drawing_html}
      {eng_diagram_html}
      {eng_steps_html}
    </div>

    {handbook_registry_html}

    <div class="code-box-wrap" style="margin-top:16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;background:#1e293b;color:#f8fafc;padding:8px 14px;border-top-left-radius:10px;border-top-right-radius:10px;font-size:12px;font-family:Consolas,monospace;flex-wrap:wrap;gap:8px;">
        <div style="display:flex;gap:6px;align-items:center;">
          <button type="button" id="pyTabBtn" onclick="switchCodeTab('py')" style="background:#334155;color:#fff;border:none;padding:5px 12px;border-radius:6px;cursor:pointer;font-weight:700;font-size:11.5px;">draft_prototype_simulator.py</button>
          <button type="button" id="mTabBtn" onclick="switchCodeTab('m')" style="background:transparent;color:#94a3b8;border:none;padding:5px 12px;border-radius:6px;cursor:pointer;font-weight:700;font-size:11.5px;">pattern_{pid}_sim_model.m</button>
          <button type="button" id="cadTabBtn" onclick="switchCodeTab('cad')" style="background:transparent;color:#94a3b8;border:none;padding:5px 12px;border-radius:6px;cursor:pointer;font-weight:700;font-size:11.5px;">pattern_{pid}_cad_model.scad</button>
        </div>
        <div>
          <button type="button" id="copyCurrentCodeBtn" onclick="copyActiveCode()" style="background:#0f172a;color:#38bdf8;border:1px solid #334155;padding:4px 10px;border-radius:6px;cursor:pointer;font-size:11px;font-weight:600;">Copy Active Code</button>
        </div>
      </div>
      <div id="pyCodeContainer">
        <pre id="prototypeCodeBlock" style="margin:0;background:#0f172a;color:#a5f3fc;padding:16px;border-bottom-left-radius:10px;border-bottom-right-radius:10px;font-family:Consolas,monospace;font-size:11.5px;line-height:1.6;overflow-x:auto;max-height:420px;">{e(eng_prototype_code)}</pre>
      </div>
      <div id="mCodeContainer" style="display:none;">
        <pre id="matlabCodeBlock" style="margin:0;background:#0f172a;color:#fed7aa;padding:16px;border-bottom-left-radius:10px;border-bottom-right-radius:10px;font-family:Consolas,monospace;font-size:11.5px;line-height:1.6;overflow-x:auto;max-height:420px;">{e(eng_matlab_code)}</pre>
      </div>
      <div id="cadCodeContainer" style="display:none;">
        <pre id="cadCodeBlock" style="margin:0;background:#0f172a;color:#86efac;padding:16px;border-bottom-left-radius:10px;border-bottom-right-radius:10px;font-family:Consolas,monospace;font-size:11.5px;line-height:1.6;overflow-x:auto;max-height:420px;">{e(eng_openscad_code)}</pre>
      </div>
    </div>
  </section>"""

    cadquery_manifest = None
    blender_animation_available = False
    if design_applicable and str(pid) == "257":
        try:
            from .cadquery_jobs import cadquery_output_dir, read_manifest
            _cad_dir = cadquery_output_dir(int(pid))
            cadquery_manifest = read_manifest(int(pid))
            blender_animation_available = (_cad_dir / "pattern_257_exploded.blend").is_file()
        except Exception:
            cadquery_manifest = None
    cadquery_available = design_applicable and str(pid) == "257"
    cadquery_downloads_html = ""
    if cadquery_manifest:
        blender_link = (
            f' &middot; <button type="button" onclick="openBlenderAnimation()" style="border:0;background:#f97316;color:#fff;border-radius:5px;padding:3px 8px;cursor:pointer;font-weight:700;">Open Blender</button>'
            f' &middot; <a href="/api/patterns/{pid}/cadquery/download/pattern_257_exploded.blend">Download .blend</a>'
            if blender_animation_available else ""
        )
        cadquery_downloads_html = (
            '<div id="cadQueryDownloads" style="display:block;margin-top:14px;padding:12px;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;">'
            '<b>CAD artifacts ready:</b> '
            f'<a href="/api/patterns/{pid}/cadquery/download/pattern_257_assembly.step">Assembly STEP</a> &middot; '
            f'<a href="/api/patterns/{pid}/cadquery/download/manifest.json">Manifest</a> &middot; '
            f'<a href="/api/patterns/{pid}/cadquery/download/enclosure.stl">Enclosure STL</a> &middot; '
            f'<a href="/api/patterns/{pid}/technical-manual.pdf">Technical Manual PDF</a>{blender_link}'
            '</div>'
        )
    if cadquery_available:
        workbench_nav_btn_html = (
            '<a class="top-btn" href="#cadquery-section" '
            'style="background:#dbeafe;color:#1e3a8a;border-color:#93c5fd;font-weight:700;">'
            '&#9881; Engineering CAD Package</a>'
        )
        workbench_section_html = f"""
  <section class="card" id="cadquery-section" style="border-top:4px solid #2563eb;">
    <h3 class="sec" style="margin:0;">Engineering CAD Package</h3>
    <p class="body" style="font-size:13px;color:#475569;margin-top:6px;">
      CAD generation runs outside the R&amp;D report process. The report remains responsive while the
      validated provisional specification is converted into STEP and STL artifacts.
    </p>
    <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px;">
      <button type="button" class="top-btn" onclick="startCadQuery()" style="background:#1d4ed8;color:#fff;border:none;font-weight:700;padding:8px 16px;cursor:pointer;">Generate CAD Package</button>
      <span id="cadQueryStatus" style="font-size:12px;color:#475569;">Not started</span>
    </div>
    {cadquery_downloads_html}
    <p class="body" style="font-size:12px;color:#7c2d12;background:#fff7ed;border:1px solid #fdba74;border-radius:8px;padding:10px 14px;margin-top:12px;">
      Provisional CAD only. Dimensions, materials, tolerances, sealing, electronics, sensor fit and manufacturing remain subject to engineering review.
    </p>
  </section>"""

    hypothesis_stamp_html = ""
    automated_invariant_html = ""
    try:
        from .hypothesis_decision import render_hypothesis_decision_stamp_html, render_automated_hypothesis_invariant_html
        hypothesis_stamp_html = render_hypothesis_decision_stamp_html(report)
        automated_invariant_html = render_automated_hypothesis_invariant_html(report)
    except Exception as ex:
        pass

    admin_actions_html = (
        f'<a class="top-btn primary" href="/api/patterns/{pid}/rd-paper.pdf" target="_blank">&#11015; Download Full Visual R&amp;D Paper (.pdf)</a>\n'
        f'<button class="top-btn" type="button" onclick="window.print()" style="background:#047857;color:#fff;border-color:#047857;font-weight:700;">&#128424; Print / Save Full Visual PDF</button>\n'
        f'<a class="top-btn" href="/api/patterns/{pid}/appendices.zip" style="background:#0f172a;color:#fff;border-color:#0f172a;">&#128230; Download Appendices (.zip)</a>'
    )
    appendices_btn_html = f'<a class="top-btn" href="/api/patterns/{pid}/appendices.zip" style="background:#0f172a;color:#fff;border-color:#0f172a;font-weight:700;padding:8px 16px;">&#128230; Download Technical Appendices (.zip)</a>'

    competitiveness_html = ""
    competitiveness_context = report.get("competitiveness_context")
    if isinstance(competitiveness_context, dict):
        from .gci_index import render_competitiveness_html

        competitiveness_html = render_competitiveness_html(competitiveness_context)

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(str(report.get('paper_title') or ''))} &mdash; Unified R&amp;D Validation Paper</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
{'<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>' if has_mermaid_diagram else ''}
<style>{_PAPER_CSS}</style></head><body>
<div class="wrap">
  <!-- SECTION 1: FRONT MATTER -->
  <section class="card">
    <div class="head">
      <div>
        <span class="badge">1. Front Matter &middot; Unified R&amp;D Validation Paper ({ind_done}/15 Indicators &middot; {pct_done:.0f}%)</span>
        <h1>{e(str(report.get('paper_title') or ''))}</h1>
        <div class="top-actions">
          {admin_actions_html}
          {workbench_nav_btn_html}
          <a class="top-btn" href="#hypothesisDecisionStamp" style="background:#f1f5f9;color:#334155;border-color:#cbd5e1;font-weight:700;">Hypothesis Test Status</a>
          <a class="top-btn" href="#automatedHypothesisInvariant" style="background:#fff7ed;color:#9a3412;border-color:#fdba74;font-weight:700;">Evidence Status</a>
          <a class="top-btn" href="#section-2-benefits">&#128161; Jump to Benefits (Section 2)</a>
          <a class="top-btn" href="#section-5-matrix">&#128202; Assessment Matrix (Section 5)</a>
          <a class="top-btn" href="#pestel-section">Global PESTEL (Section {REPORT_SECTION_ORDER['pestel']})</a>
          <a class="top-btn" href="#recommended-solutions">Recommendations (Section {REPORT_SECTION_ORDER['recommendations']})</a>
          <a class="top-btn" href="#graphs-section">Graphs &amp; Simulator (Section {REPORT_SECTION_ORDER['analytics']})</a>
          <a class="top-btn" href="#bib-section">References (Section {REPORT_SECTION_ORDER['references']}: {len(bib)})</a>
          <a class="top-btn" href="/ui/patterns">&larr; Back to New Pattern Discovery</a>
        </div>
      </div>
      <span class="pid">Pattern ID: {e(str(pid))}</span>
    </div>
    {f'<div class="stage-strip">{stage_boxes}</div>' if stage_boxes else ''}

    <h4 class="subsec">1.1 Title &amp; Core Research Objective <span class="ind-tag">Indicator 1/15 &#10003;</span></h4>
    <p class="body">{e(str(report.get('paper_title') or ''))}</p>

    <h4 class="subsec">1.2 Abstract ({abs_words} words) <span class="ind-tag">Indicator 2/15 &#10003;</span></h4>
    <p class="abstract">{e(abstract_text)}</p>

    <div style="margin-top:14px;padding:12px 16px;background:#fff7ed;border:1px solid #fdba74;border-radius:8px;color:#7c2d12;font-size:12.5px;line-height:1.55;">
      <b>Research-status notice:</b> Indicator completion means report sections were populated; it does not mean the research was independently validated. The assessment matrix is heuristic. Source records are not claim-level citations, and no open problem is considered solved without a verifiable proof or reproducible evidence.
    </div>

    <h4 class="subsec">1.3 Technical Keywords ({len(keywords)}) <span class="ind-tag">Indicator 3/15 &#10003;</span></h4>
    <div class="kw-list">{kw_pills}</div>

    <div style="font-size:12px;color:#64748b;margin-top:14px;">Generated {e(generated)} &middot; pattern status: {e(str(meta.get('pattern_status') or 'candidate'))} &middot; engine: {e(str(meta.get('engine') or ''))}</div>
  </section>

  <!-- SECTION 2: BENEFITS OF CHALLENGING IN-DEPTH ANALYSIS -->
  <section class="card" id="section-2-benefits" style="border-top:4px solid #10b981;">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px;">
      <div>
        <h3 class="sec" style="margin:0;">{REPORT_SECTION_ORDER['benefits']}. Benefits of Challenging In-Depth Analysis</h3>
        <p class="body" style="font-size:13px;color:#475569;margin-top:4px;">Potential benefits recorded in the source pattern. These claims are not independently validated by this report.</p>
      </div>
      <span class="ind-tag" style="background:#ecfdf5;color:#065f46;border-color:#a7f3d0;">Indicator 6/15 &#10003; Documented Benefits</span>
    </div>

    <div class="benefits-grid">
      {benefits_cards_html}
    </div>
  </section>

  <!-- SECTION 3: INTRODUCTION & THEORETICAL FRAMEWORK -->
  <section class="card">
    <h3 class="sec">{REPORT_SECTION_ORDER['introduction']}. Introduction &amp; Theoretical Framework</h3>

    <h4 class="subsec">3.1 Recorded Claim &amp; Research Question <span class="ind-tag">Indicator 4/15 &#10003;</span></h4>
    <div class="hyp-box"><b>Recorded claim (not independently verified):</b> {hyp_html}</div>
    <p class="body">{problem_html}</p>

    <h4 class="subsec">3.2 Background / Literature Review &amp; Historical Context <span class="ind-tag">Indicator 5/15 &#10003;</span></h4>
    <p class="body">{lit_html}</p>

    <h4 class="subsec">3.3 Proposed, Measurable R&amp;D Objectives</h4>
    <div class="label">Measurable Objectives</div>
    <ul class="benefits">{objectives_html or '<li>None recorded.</li>'}</ul>
  </section>

  <!-- SECTION 4: METHODOLOGY & SYSTEM DESIGN -->
  <section class="card">
    <h3 class="sec">{REPORT_SECTION_ORDER['methodology']}. Methodology &amp; System Design</h3>

    <h4 class="subsec">4.1 Cited System Architecture / Proposed Workflow <span class="ind-tag">Indicator 7/15 &#10003;</span></h4>
    <p class="body">Uncited architecture claims are withheld; any displayed fallback workflow is proposed and is not evidence of an implemented system.</p>
    <div class="arch-flow">{arch_flow_html}</div>
    <p class="body">{arch_html}</p>

    <h4 class="subsec">4.2 Technical Specifications <span class="ind-tag">Indicator 8/15 &#10003;</span></h4>
    <p class="body">{specs_html}</p>

    <h4 class="subsec">4.3 Proposed Implementation / Validation Methodology &amp; Mathematical Formalism <span class="ind-tag">Indicator 9/15 &#10003;</span></h4>
    {impl_html}
    <div class="label">Generic Sentinari Rubric Equations &mdash; Not a problem-specific proof</div>
    <div class="katexbox" data-latex="{e(formalism)}"></div>
    <div class="katexbox" data-latex="{e(computed)}"></div>
  </section>

  <!-- SECTION 5: THEORETICAL TESTING, RESULTS & COMPREHENSIVE ASSESSMENT MATRIX -->
  <section class="card" id="section-5-matrix" style="border-top:4px solid #4f46e5;">
    <h3 class="sec">{REPORT_SECTION_ORDER['assessment']}. Research Status &amp; Assessment Matrix</h3>

    <h4 class="subsec">5.1 Experimental Setup / Testbed <span class="ind-tag">Indicator 10/15 &#10003;</span></h4>
    <p class="body">{setup_html}</p>

    <h4 class="subsec">5.2 Data Analysis &amp; Assessment Matrix Results <span class="ind-tag">Indicator 11/15 &#10003;</span></h4>
    <p class="body">{results_html}</p>
    <div class="label">Mathematical Governance &amp; Normalization Equations (True KaTeX Formalism)</div>
    <div class="katexbox" data-latex="\\text{{NSIS}} = \\sum_{{j=1}}^{{n}} W_j \\cdot S_j(x_j) = \\sum_{{j=1}}^{{n}} W_j \\cdot \\frac{{G_j(x_j)}}{{A_j}} \\qquad \\mathbf{{SD}}_i(\\%) = \\left(\\frac{{W_i \\cdot S_i(x_i)}}{{\\text{{NSIS}}}}\\right) \\times 100\\%"></div>
    <div class="katexbox" data-latex="G_i(x_i) = A_i \\cdot \\exp\\!\\left(-\\frac{{(x_i - \\mu_i)^2}}{{2\\sigma_i^2}}\\right) \\qquad S_i(x_i) = \\frac{{G_i(x_i)}}{{A_i}}"></div>

    <!-- PARAMETER GUIDE & TAG LEGEND -->
    {param_guide_html}

    <!-- COMPREHENSIVE 7-DIMENSION ASSESSMENT MATRIX RUBRIC TABLE (FROM new-assessment-matrix.xlsx) -->
    <div class="assessment-matrix-wrap" style="margin-top:18px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px;">
        <div>
          <h4 class="subsec" style="margin:0;font-size:15px;color:#0f172a;">Full 7-Dimension Assessment Matrix Rubric &amp; Calibrated Impact Evaluation</h4>
          <div style="font-size:12px;color:#64748b;margin-top:2px;">Directly calibrated against <code>new-assessment-matrix.xlsx</code> with active dimension highlights and qualitative indicators.</div>
        </div>
        <span class="overall-impact-badge {overall_band_class}">Overall Study Impact: {e(overall_band)} (NSIS: {nsis:.4f})</span>
      </div>
      <div style="overflow-x:auto;">
        <table class="rubric-table">
          <thead>
            <tr>
              <th style="width:16%;">Dimension &amp; Score</th>
              <th style="width:23%;">Low Impact (Level 1)<br><small style="font-weight:400;color:#64748b;">1 &ndash; 15% Impact Value</small></th>
              <th style="width:23%;">Medium Impact (Level 2)<br><small style="font-weight:400;color:#64748b;">16 &ndash; 50% Impact Value</small></th>
              <th style="width:23%;">High Impact (Level 3)<br><small style="font-weight:400;color:#64748b;">51 &ndash; 100% Impact Value</small></th>
              <th style="width:15%;">High Scores Evident Through</th>
            </tr>
          </thead>
          <tbody>
            {rubric_rows_html}
          </tbody>
        </table>
      </div>
    </div>

    <!-- MATHEMATICAL EVALUATION SUMMARY TABLE -->
    <div class="label" style="margin-top:16px;">Dimension Parametric Summary Table</div>
    <table class="calc">
      <thead><tr><th>Dimension</th><th>x&#8202;_i <small>(Level)</small></th><th>&mu;_i <small>(Mean)</small></th><th>&sigma;_i <small>(Tolerance)</small></th><th>A_i <small>(Ceiling)</small></th><th>S_i(x) <small>(Capacity)</small></th><th>W_i <small>(Weight)</small></th><th>SD_i(%) <small>(Share)</small></th><th>Impact Level Band</th></tr></thead>
      <tbody>{calc_rows}</tbody>
    </table>
    <p class="body" style="font-size:12.5px;color:#64748b;">NSIS (Net Sustainable Impact Score) = <b>{nsis:.4f}</b> &middot;
    SD<sub>i</sub>(%) values are normalised against NSIS and sum to 100%. Level bands are evaluated against the document's 0&ndash;100% sustainability capacity S<sub>i</sub>(x). All visual graphs (Systemic Sustainability Matrix bars, Coupled Bell-Curve Simulator, and Operating vs. Target Profile) are consolidated in <a href="#graphs-section" style="color:#4f46e5;font-weight:700;">Section 9 at the bottom of this paper</a>.</p>

    <!-- CLEAN MEASURED DIMENSION LEVEL CONTRIBUTIONS (REPLACES OLD BLACK MONOSPACE BOX) -->
    {measured_html}

    <h4 class="subsec" style="margin-top:22px;">5.2b Illustrative Rubric-Based Scenarios <span class="ind-tag">Not empirical results</span></h4>
    <p class="body">These values are generated from the assessment rubric to illustrate possible scenarios. They are not measurements, forecasts, or findings from the uploaded datasets. The table does not report statistical significance; validate any scenario against relevant, documented observations before drawing conclusions.</p>
    <div class="label" style="font-weight:800;color:#0f172a;margin-top:16px;margin-bottom:8px;font-size:13px;letter-spacing:0.5px;text-transform:uppercase;">Illustrative Scenario Formulas (not validated models)</div>
    <div class="katexbox" data-latex="\\mathbf{{\\Delta Y_{{R\\&D}}}} = \\min\\!\\left(96.0\\%, \\; \\max\\left(24.0\\%, \\; 4.2 \\cdot \\mathbf{{x_{{Knowledge}}}} + 3.8 \\cdot \\mathbf{{x_{{Scientific}}}} + 0.35 \\cdot (100 - \\mathbf{{SD_{{Risk}}}})\\right)\\right)"></div>
    <div class="katexbox" data-latex="\\mathbf{{BCR_{{Target}}}} = \\min\\!\\left(7.8, \\; \\max(2.2, \\; 1.25 + 4.6 \\cdot \\mathbf{{NSIS}})\\right) : 1 \\qquad \\mathbf{{Eff_{{Target}}}} = \\min\\!\\left(96.5\\%, \\; \\mathbf{{Eff_{{Base}}}} + 0.44 \\cdot \\mathbf{{\\Delta Y_{{R\\&D}}}}\\right)"></div>
    <table class="calc">
      <thead><tr><th>Illustrative Metric</th><th>Scenario Baseline</th><th>Scenario Target</th><th>Formula-Derived Difference</th><th>Test Status</th><th>Potential Interpretation (unvalidated)</th></tr></thead>
      <tbody>{econ_rows}</tbody>
    </table>

    <!-- 5.2c AUTOMATED HYPOTHESIS DECISION INVARIANT & SIGNIFICANCE PROOF -->
    {automated_invariant_html}

    <!-- 5.2d OFFICIAL 7-D ASSESSMENT MATRIX HYPOTHESIS DECISION STAMP -->
    {hypothesis_stamp_html}

    <h4 class="subsec" style="margin-top:22px;">5.3 Discussion <span class="ind-tag">Indicator 12/15 &#10003;</span></h4>
    <p class="body">{disc_html}</p>

  </section>

  <!-- SECTION 6: GLOBAL PESTEL ANALYSIS -->
  <section class="card" id="pestel-section" style="border-top:4px solid #0d9488;">
    <h3 class="sec">{REPORT_SECTION_ORDER['pestel']}. Global PESTEL Analysis</h3>
    <p class="body">This assessment is global-first. Geographic applicability is distinguished from global evidence; unsupported country-level assumptions are excluded.</p>
    <h4 class="subsec pestel-dimension">6.3 PESTEL Dimensions</h4>
    {pestel_html}
  </section>

  <!-- SECTION 7: EVIDENCE-BASED RECOMMENDATIONS -->
  <section class="card" id="recommended-solutions" style="border-top:4px solid #4f46e5;">
    <h3 class="sec">{REPORT_SECTION_ORDER['recommendations']}. Evidence-Based Recommendations</h3>
    <p class="body">Recommendations weigh supporting, qualifying and contradictory evidence. Each recommendation should identify its rationale, evidence limits and practical implications; no intervention is presented as proven unless the cited research establishes it.</p>
    <div class="rec-list" style="margin-top:8px;">{rec_sol_html}</div>
  </section>

  <!-- SECTION 8: CONCLUSIONS & NEXT STEPS -->
  <section class="card">
    <h3 class="sec">{REPORT_SECTION_ORDER['conclusions']}. Conclusions &amp; Next Steps</h3>

    <h4 class="subsec">8.1 Conclusion &amp; Thesis Evaluation <span class="ind-tag">Indicator 13/15 &#10003;</span></h4>
    {viab_html}

    <h4 class="subsec">8.2 Proposed Future Validation Methodology <span class="ind-tag">Indicator 14/15 &#10003;</span></h4>
    <p class="body">{future_html}</p>

    <h4 class="subsec">8.3 Appendices (Recorded Evidence Excerpts)</h4>
    <ul class="appendix-list">{appendices_html or '<li>No extended appendices attached.</li>'}</ul>
    <div style="margin-top:14px;padding:14px 18px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
      <div>
        <div style="font-weight:700;font-size:13.5px;color:#0f172a;">Complete Technical Appendices Archive (.zip)</div>
        <div style="font-size:12px;color:#64748b;margin-top:2px;">Includes recorded source excerpts when available. The archive does not contain a verified mathematical proof or independent validation.</div>
      </div>
      {appendices_btn_html}
    </div>

  </section>

  <!-- SECTION 9: CONSOLIDATED VISUAL ANALYTICS & ASSESSMENT MATRIX GRAPHS -->
  <section class="card" id="graphs-section" style="border-top:4px solid #0891b2;">
    <h3 class="sec">{REPORT_SECTION_ORDER['analytics']}. Consolidated Visual Analytics &amp; Assessment Matrix Graphs</h3>
    <p class="body" style="font-size:13px;color:#475569;">All quantitative R&amp;D figures and Assessment Matrix visualizations for <b>{e(str(report.get('pattern_title') or report.get('paper_title') or ''))}</b> are consolidated below for side-by-side inspection.</p>

    <div class="graphs-grid">
      <div class="graph-panel">
        <h4 class="subsec" style="margin-top:0;">Figure 9.1 &mdash; Systemic Sustainability Matrix Assessment (Normalized SD<sub>i</sub>% Share &amp; Level Band)</h4>
        <div>{sd_rows}</div>
      </div>

      <div class="graph-panel">
        <h4 class="subsec" style="margin-top:0;">Figure 9.2 &mdash; Coupled Bell-Curve Simulator (Net Envelope vs. Interdependence Rules)</h4>
        <canvas id="bellCurveChart" width="450" height="260"></canvas>
      </div>

      <div class="graph-panel" style="grid-column: 1 / -1;">
        <h4 class="subsec" style="margin-top:0;">Figure 9.3 &mdash; Rubric Operating-Level Profile (not measured research data)</h4>
        <canvas id="operatingProfileChart" width="920" height="240"></canvas>
      </div>
    </div>

    <!-- RESEARCH STATUS SUMMARY -->
    <div style="margin-top:20px;padding:16px 20px;background:#f8fafc;border:1.5px solid #cbd5e1;border-radius:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
      <div>
        <div style="font-weight:800;font-size:14px;color:#0f172a;display:flex;align-items:center;gap:6px;">
          <span>Research status</span>
        </div>
        <div style="font-size:12px;color:#475569;margin-top:3px;">
          No statistical test, formal proof review, or independent attestation has been performed by this report generator.
        </div>
      </div>
      <a href="#hypothesisDecisionStamp" style="background:#059669;color:#ffffff;padding:8px 16px;border-radius:8px;font-size:12.5px;font-weight:700;text-decoration:none;box-shadow:0 2px 6px rgba(5,150,105,0.25);">
        &uarr; View Hypothesis Test Status
      </a>
    </div>
  </section>

  <!-- SECTION 10: COMPREHENSIVE BIBLIOGRAPHY (WORKS CITED) -->
  <section class="card" id="bib-section">
    <h3 class="sec">{REPORT_SECTION_ORDER['references']}. References</h3>
    <p class="body" style="font-size:13px;color:#475569;">Only sources assessed as relevant to the thesis are listed. Each reference should be checked against the cited source and supporting evidence.</p>
    <div style="border:1px solid #cbd5e1;border-radius:12px;overflow:hidden;margin-top:10px;">
      <button class="bib-toggle" type="button" onclick="const p=document.getElementById('bibBody');p.hidden=!p.hidden;this.querySelector('.t').textContent=p.hidden?'\\u25B2':'\\u25BC'">
        <span>&#128218; {len(bib)} cited source(s)</span><span class="t">&#9660;</span>
      </button>
      <div id="bibBody">{bib_rows}</div>
    </div>
  </section>

  {workbench_section_html}

  <!-- AUTHORSHIP & INSTITUTIONAL ATTESTATION -->
  <section class="card" style="border-top:2px solid #cbd5e1;text-align:center;padding:20px 24px;">
    <div class="authorship">Conceived, Researched &amp; Engineered by Dr. Pierre C. Wepener</div>
    <div class="affiliation">Inspirari Research Initiative &middot; Sentinari Sovereign Intelligence Architecture</div>
    <div class="attestation">AI-generated research draft &middot; Not peer reviewed or independently verified</div>
  </section>

  <!-- EXPERT MODERATION & VERIFICATION NOTICE -->
  <div class="moderation-notice-card" style="margin-top:20px;padding:16px 22px;background:#f8fafc;border:1px solid #cbd5e1;border-left:4px solid #f59e0b;border-radius:10px;display:flex;align-items:center;gap:14px;box-shadow:0 2px 8px rgba(0,0,0,0.04);">
    <span style="font-size:24px;line-height:1;flex-shrink:0;">⚠️</span>
    <div style="font-size:13px;line-height:1.6;color:#334155;">
      <b style="color:#0f172a;font-size:13.5px;">Expert Moderation &amp; Verification Notice:</b><br>
      This paper must still be moderated and verified by an expert. Treat this as informational until verified.
    </div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
<script>
window.addEventListener('DOMContentLoaded', () => {{
  const data = {curve_payload};

  // Bell-curve chart
  const bellCtx = document.getElementById('bellCurveChart');
  if (bellCtx && window.Chart) {{
    const colors = ['#6366f1', '#8b5cf6', '#ec4899', '#10b981', '#f59e0b', '#06b6d4', '#ef4444'];
    const datasets = data.dimensions.map((dim, idx) => ({{
      label: dim,
      data: data.curves[dim] || [],
      borderColor: colors[idx % colors.length],
      borderWidth: 1.5,
      pointRadius: 0,
      tension: 0.3
    }}));
    datasets.push({{
      label: 'Net Envelope (Average)',
      data: data.envelope || [],
      borderColor: '#0f172a',
      borderWidth: 3,
      borderDash: [4, 4],
      pointRadius: 0,
      tension: 0.3
    }});

    new Chart(bellCtx, {{
      type: 'line',
      data: {{ labels: data.labels || [], datasets }},
      options: {{
        responsive: true,
        plugins: {{ legend: {{ position: 'bottom', labels: {{ boxWidth: 10, font: {{ size: 10 }} }} }} }},
        scales: {{
          x: {{ title: {{ display: true, text: 'Operational Level (x)' }} }},
          y: {{ title: {{ display: true, text: 'Capacity / Amplitude G(x)' }}, min: 0, max: 1.05 }}
        }}
      }}
    }});
  }}

  // Operating vs Target profile chart
  const opCtx = document.getElementById('operatingProfileChart');
  if (opCtx && window.Chart) {{
    new Chart(opCtx, {{
      type: 'bar',
      data: {{
        labels: data.dimensions || [],
        datasets: [
          {{
            label: 'Rubric-Assigned Operating Level (x_i)',
            data: data.x_levels || [],
            backgroundColor: '#4f46e5'
          }},
          {{
            label: 'Optimal Center (\\u03bc_i)',
            data: data.mu_levels || [],
            backgroundColor: '#94a3b8'
          }}
        ]
      }},
      options: {{
        responsive: true,
        plugins: {{ legend: {{ position: 'bottom' }} }},
        scales: {{
          y: {{ min: 0, max: 10, title: {{ display: true, text: 'Level (0-10 Scale)' }} }}
        }}
      }}
    }});
  }}

  // Auto-render KaTeX in .katexbox elements
  document.querySelectorAll('.katexbox[data-latex]').forEach((el) => {{
    try {{
      katex.render(el.getAttribute('data-latex'), el, {{ displayMode: true, throwOnError: false }});
    }} catch (_) {{}}
  }});

  if (window.renderMathInElement) {{
    try {{
      renderMathInElement(document.body, {{
        delimiters: [
          {{left: '$$', right: '$$', display: true}},
          {{left: '\\\\(', right: '\\\\)', display: false}},
          {{left: '$', right: '$', display: false}}
        ],
        ignoredClasses: ['bib-item', 'bib-num', 'bib-ref', 'bib-key', 'bib-content', 'rec-item', 'rec-list', 'step-list', 'inline-cite', 'cite-key', 'authorship', 'stat-card'],
        throwOnError: false
      }});
    }} catch (_) {{}}
  }}
}});
</script>

<script>
function openBlenderAnimation() {{
  fetch('/api/patterns/{pid}/cadquery/open-blender', {{ method: 'POST' }})
    .then(r => r.json().then(data => ({{ ok: r.ok, data }})))
    .then(result => {{
      if (!result.ok) throw new Error(result.data.detail || 'Blender could not be opened');
      alert('Blender opened with the generated animation.');
    }})
    .catch(err => alert(String(err)));
}}
function startCadQuery() {{
  const status = document.getElementById('cadQueryStatus');
  const downloads = document.getElementById('cadQueryDownloads');
  if (status) status.textContent = 'Queued…';
  fetch('/api/patterns/{pid}/cadquery/generate', {{ method: 'POST' }})
    .then(r => r.json())
    .then(() => pollCadQuery())
    .catch(err => {{ if (status) status.textContent = 'Unable to start CAD generation: ' + err; }});
}}
function pollCadQuery() {{
  const status = document.getElementById('cadQueryStatus');
  const downloads = document.getElementById('cadQueryDownloads');
  fetch('/api/patterns/{pid}/cadquery/status')
    .then(r => r.json())
    .then(data => {{
      const state = data.job ? data.job.status : (data.ready ? 'completed' : 'not started');
      if (status) status.textContent = state === 'completed' ? 'CAD package ready' : 'CAD generation: ' + state;
      if (downloads && data.ready) downloads.style.display = 'block';
      if (state === 'queued' || state === 'running') window.setTimeout(pollCadQuery, 1200);
    }})
    .catch(() => {{ if (status) status.textContent = 'CAD status unavailable'; }});
}}
</script>

<script>
function runEngineeringTrial() {{
  const spinner = document.getElementById('engTrialSpinner');
  if (spinner) spinner.style.display = 'inline-block';
  fetch('/api/patterns/{pid}/theoretical-engineering/run', {{ method: 'POST' }})
    .then(r => r.json())
    .then(data => {{
      if (spinner) spinner.style.display = 'none';
      if (data.ok) {{
        window.location.reload();
      }} else {{
        alert('Engineering trial error: ' + (data.message || 'unknown error'));
      }}
    }})
    .catch(err => {{
      if (spinner) spinner.style.display = 'none';
      alert('Network error triggering engineering trial: ' + err);
    }});
}}

let currentActiveTab = 'py';
function switchCodeTab(tab) {{
  currentActiveTab = tab;
  const pyBox = document.getElementById('pyCodeContainer');
  const mBox = document.getElementById('mCodeContainer');
  const cadBox = document.getElementById('cadCodeContainer');
  const pyTab = document.getElementById('pyTabBtn');
  const mTab = document.getElementById('mTabBtn');
  const cadTab = document.getElementById('cadTabBtn');
  if (pyBox) pyBox.style.display = tab === 'py' ? 'block' : 'none';
  if (mBox) mBox.style.display = tab === 'm' ? 'block' : 'none';
  if (cadBox) cadBox.style.display = tab === 'cad' ? 'block' : 'none';
  if (pyTab) {{ pyTab.style.background = tab === 'py' ? '#334155' : 'transparent'; pyTab.style.color = tab === 'py' ? '#fff' : '#94a3b8'; }}
  if (mTab) {{ mTab.style.background = tab === 'm' ? '#0284c7' : 'transparent'; mTab.style.color = tab === 'm' ? '#fff' : '#94a3b8'; }}
  if (cadTab) {{ cadTab.style.background = tab === 'cad' ? '#059669' : 'transparent'; cadTab.style.color = tab === 'cad' ? '#fff' : '#94a3b8'; }}
}}

function copyActiveCode() {{
  if (currentActiveTab === 'py') {{
    copyPrototypeCode();
  }} else if (currentActiveTab === 'm') {{
    copyMatlabCode();
  }} else {{
    copyCadCode();
  }}
}}

function copyCadCode() {{
  const el = document.getElementById("cadCodeBlock");
  if (el) {{
    navigator.clipboard.writeText(el.textContent).then(() => {{
      alert("Code copied to clipboard.");
    }});
  }}
}}

function downloadCadFile() {{
  const el = document.getElementById('cadCodeBlock');
  const code = el ? el.textContent : '';
  if (!code) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-cad';
    return;
  }}
  try {{
    const blob = new Blob([code], {{ type: 'application/x-openscad;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pattern_{pid}_cad_model.scad';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    showDownloadToast('pattern_{pid}_cad_model.scad');
  }} catch (err) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-cad';
  }}
}}

function copyPrototypeCode() {{
  const el = document.getElementById("prototypeCodeBlock");
  if (el) {{
    navigator.clipboard.writeText(el.textContent).then(() => {{
      alert("Code copied to clipboard.");
    }});
  }}
}}

function copyMatlabCode() {{
  const el = document.getElementById("matlabCodeBlock");
  if (el) {{
    navigator.clipboard.writeText(el.textContent).then(() => {{
      alert("Code copied to clipboard.");
    }});
  }}
}}

function downloadPrototypeFile() {{
  const el = document.getElementById('prototypeCodeBlock');
  const code = el ? el.textContent : '';
  if (!code) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-prototype';
    return;
  }}
  try {{
    const blob = new Blob([code], {{ type: 'text/x-python;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pattern_{pid}_prototype_sim.py';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    showDownloadToast('pattern_{pid}_prototype_sim.py');
  }} catch (err) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-prototype';
  }}
}}

function downloadMatlabFile() {{
  const el = document.getElementById('matlabCodeBlock');
  const code = el ? el.textContent : '';
  if (!code) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-matlab';
    return;
  }}
  try {{
    const blob = new Blob([code], {{ type: 'text/x-matlab;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pattern_{pid}_sim_model.m';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    showDownloadToast('pattern_{pid}_sim_model.m');
  }} catch (err) {{
    window.location.href = '/api/patterns/{pid}/theoretical-engineering/download-matlab';
  }}
}}

function showDownloadToast(fname) {{
  // Downloads are unrestricted; no DRM overlay is shown.
}}



// Interactive Educational Pop-up Tag Manager
(function() {{
  let tooltip = document.getElementById('engTooltipModal');
  if (!tooltip) {{
    tooltip = document.createElement('div');
    tooltip.id = 'engTooltipModal';
    tooltip.innerHTML = '<div class="tt-header"><span id="ttIcon">💡</span><span id="ttTitle"></span></div><div class="tt-body" id="ttDesc"></div><div class="tt-role" id="ttRole" style="display:none;"></div>';
    document.body.appendChild(tooltip);
  }}

  function showTag(e) {{
    const el = e.currentTarget;
    const title = el.getAttribute('data-term') || el.textContent.trim();
    const desc = el.getAttribute('data-tooltip') || el.getAttribute('title') || '';
    const role = el.getAttribute('data-role') || '';
    if (!desc) return;

    document.getElementById('ttTitle').textContent = title;
    document.getElementById('ttDesc').textContent = desc;
    const roleEl = document.getElementById('ttRole');
    if (role) {{
      roleEl.textContent = 'Role in System: ' + role;
      roleEl.style.display = 'block';
    }} else {{
      roleEl.style.display = 'none';
    }}

    tooltip.style.display = 'block';
    tooltip.style.opacity = '1';

    const rect = el.getBoundingClientRect();
    const ttWidth = 300;
    let left = rect.left + window.scrollX + (rect.width / 2) - (ttWidth / 2);
    let top = rect.top + window.scrollY - tooltip.offsetHeight - 8;

    if (left < 10) left = 10;
    if (left + ttWidth > window.innerWidth - 10) left = window.innerWidth - ttWidth - 10;

    if (rect.top < 140) {{
      top = rect.bottom + window.scrollY + 8;
    }}

    tooltip.style.left = left + 'px';
    tooltip.style.top = top + 'px';
  }}

  function hideTag() {{
    if (tooltip) {{
      tooltip.style.display = 'none';
      tooltip.style.opacity = '0';
    }}
  }}

  document.querySelectorAll('.eng-tag, .eng-badge-tag').forEach(el => {{
    el.addEventListener('mouseenter', showTag);
    el.addEventListener('mouseleave', hideTag);
    el.addEventListener('click', (e) => {{
      showTag(e);
      e.stopPropagation();
    }});
  }});

  document.addEventListener('click', hideTag);
}})();

</script>
{competitiveness_html}
</body></html>"""



def generate_visual_pdf_from_html(report: dict[str, Any]) -> bytes | None:
    """Generate the full visual PDF using local headless Chromium (Edge or Chrome)."""
    import subprocess
    import tempfile
    import os
    import logging
    import time

    pdf_started = time.perf_counter()
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    browser_bin = None
    for p in edge_paths:
        if os.path.exists(p):
            browser_bin = p
            break
    if not browser_bin:
        return None

    try:
        html_started = time.perf_counter()
        html = render_rd_report_html(report, is_admin=True)
        logging.getLogger("sentinari.rd_paper").info(
            "R&D HTML report rendering completed in %.2fs", time.perf_counter() - html_started
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            html_file = os.path.join(tmpdir, "report.html")
            pdf_file = os.path.join(tmpdir, "output.pdf")
            with open(html_file, "w", encoding="utf-8") as f:
                f.write(html)
            file_url = f"file:///{html_file.replace(os.sep, '/')}"
            cmd = [
                browser_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_file}",
                file_url,
            ]
            browser_started = time.perf_counter()
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
            logging.getLogger("sentinari.rd_paper").info(
                "Headless browser PDF printing completed in %.2fs (exit=%s)",
                time.perf_counter() - browser_started, res.returncode,
            )
            if res.returncode == 0 and os.path.exists(pdf_file) and os.path.getsize(pdf_file) > 1000:
                with open(pdf_file, "rb") as pf:
                    result = pf.read()
                logging.getLogger("sentinari.rd_paper").info(
                    "R&D visual PDF pipeline completed in %.2fs", time.perf_counter() - pdf_started
                )
                return result
    except Exception as ex:
        logging.getLogger("sentinari.rd_paper").warning(f"Headless visual PDF generation failed: {ex}")
    logging.getLogger("sentinari.rd_paper").info(
        "R&D visual PDF pipeline fell back after %.2fs", time.perf_counter() - pdf_started
    )
    return None


def rd_report_pdf_bytes(report: dict[str, Any]) -> bytes:
    """Render the unified 10-section R&D research paper to PDF bytes."""
    try:
        from .hypothesis_decision import evaluate_hypothesis_decision
        pdf_dec = evaluate_hypothesis_decision(report)
    except Exception:
        pdf_dec = None
    visual_bytes = generate_visual_pdf_from_html(report)
    if visual_bytes:
        return visual_bytes
    import textwrap

    def _w(text: str, width: int = 92) -> list[str]:
        out: list[str] = []
        for raw in str(text or "").split("\n"):
            out.extend(textwrap.wrap(raw, width=width) or [""])
        return out

    fm = report.get("front_matter") or {}
    intro = report.get("introduction_framework") or {}
    meth = report.get("methodology_design") or {}
    test_ev = report.get("testing_evaluation") or {}
    back = report.get("back_matter") or {}
    source_evals_pdf = _source_evaluations(intro)
    bib = _relevant_bibliography(
        report.get("bibliography") or back.get("references") or [],
        source_evals_pdf,
        str(test_ev.get("discussion") or ""),
    )
    bib_citation_nums_pdf = _bibliography_citation_nums(bib)
    relevant_nums_pdf = _relevant_source_nums(source_evals_pdf) & bib_citation_nums_pdf
    assessed_supporting_nums_pdf = _supporting_source_nums(source_evals_pdf)
    supporting_nums_pdf = assessed_supporting_nums_pdf & bib_citation_nums_pdf
    assessed_constructive_nums_pdf = _constructive_source_nums(source_evals_pdf)
    constructive_nums_pdf = assessed_constructive_nums_pdf & bib_citation_nums_pdf
    abstract_pdf = _evidence_scoped_prose(
        str(report.get("abstract") or fm.get("abstract") or ""),
        relevant_nums_pdf,
        _narrative_gap_fallback("abstract", relevant_nums_pdf),
    )
    hypothesis_pdf = _evidence_scoped_prose(
        str(report.get("hypothesis_formulation") or report.get("pattern_statement") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("thesis", relevant_nums_pdf),
    )
    problem_pdf = _evidence_scoped_prose(
        str(intro.get("problem_statement") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("problem statement", relevant_nums_pdf),
    )
    literature_pdf = _evidence_scoped_prose(
        str(intro.get("literature_review") or ""),
        relevant_nums_pdf,
        _narrative_gap_fallback("literature review", relevant_nums_pdf),
    )
    objectives_pdf = _evidence_scoped_prose(
        "\n\n".join(str(item) for item in (intro.get("objectives") or [])),
        supporting_nums_pdf,
        _narrative_gap_fallback("objectives", relevant_nums_pdf),
    )
    architecture_pdf = _evidence_scoped_prose(
        str(meth.get("system_architecture") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("system architecture", relevant_nums_pdf),
    )
    specifications_pdf = _evidence_scoped_prose(
        str(meth.get("technical_specifications") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("technical specifications", relevant_nums_pdf),
    )
    implementation_pdf = _evidence_scoped_prose(
        str(meth.get("implementation_process") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("implementation", relevant_nums_pdf),
    )
    setup_pdf = _evidence_scoped_prose(
        str(test_ev.get("experimental_setup") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("setup", relevant_nums_pdf),
    )
    results_pdf = _evidence_scoped_prose(
        str(test_ev.get("data_analysis_results") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("results", relevant_nums_pdf),
    )
    future_pdf = _evidence_scoped_prose(
        str(back.get("future_scope") or ""),
        supporting_nums_pdf,
        _narrative_gap_fallback("future scope", relevant_nums_pdf),
    )
    ev = report.get("matrix_evaluation") or {}
    sd = report.get("matrix_scores") or {}
    rec_sol_raw = str(
        report.get("recommended_solutions")
        or back.get("recommended_solutions")
        or ""
    ).strip()
    if (
        not rec_sol_raw
        or "not possible to render any recommendations" in rec_sol_raw.lower()
        or "further analysis and in-depth study" in rec_sol_raw.lower()
    ):
        pdf_fields = (report.get("_meta") or {}).get("fields") or []
        pdf_field_pretty = ", ".join(str(f).replace("-", " ").title() for f in pdf_fields) or "Interdisciplinary"
        rec_sol_raw = _generate_substantive_recommended_solutions(
            report.get("pattern") or {}, pdf_field_pretty, str(intro.get("problem_statement") or ""), str(intro.get("literature_review") or ""), bib, ev
        )
    rec_sol_raw = _evidence_scoped_prose(
        rec_sol_raw,
        relevant_nums_pdf,
        _report_evidence_gap_fallback(
            "recommendation",
            relevant_nums_pdf,
            assessed_supporting_nums_pdf,
        ),
    )
    pestel_pdf = _evidence_scoped_prose(
        str(back.get("pestel_analysis") or report.get("pestel_analysis") or ""),
        relevant_nums_pdf,
        "No relevant cited evidence is available for a defensible global PESTEL assessment.",
    )


    s_scores_dict = ev.get("s_scores") or {}
    bands = {
        d: am._level_band(float(s_scores_dict.get(d, 0.0)) * 100.0)
        for d in DIMENSIONS
    }
    nsis = float(ev.get("nsis") or 0.0)
    overall_band = am._level_band(nsis * 100.0)

    documented_benefits = report.get("documented_benefits") or []
    if not documented_benefits:
        raw_b = str((report.get("pattern") or {}).get("benefits") or "")
        if raw_b:
            documented_benefits = [line.strip().lstrip("-• 0123456789.") for line in re.split(r"\n+|\d+\.\s", raw_b) if len(line.strip()) > 15]
    lines: list[str] = [
        "SENTINEL R&D REPORT (SECTION COMPLETION IS NOT RESEARCH VALIDATION)",
        str(report.get("paper_title") or "Untitled R&D Paper"),
        "=" * 76,
        f"Pattern ID: {report.get('pattern_id')} | Generated: {(report.get('_meta') or {}).get('generated_at', '')}",
        f"Heuristic Assessment Matrix Band: {overall_band} (NSIS = {nsis:.4f}; not an empirical result)",
        "Notice: No statistical test, formal proof review, or independent validation is implied by this report.",
        "=" * 76,
        "",
        "1. FRONT MATTER",
        "-" * 60,
        "1.2 Abstract:",
        *_w(abstract_pdf),
        "",
        "1.3 Keywords: " + ", ".join(str(k) for k in (report.get("keywords") or fm.get("keywords") or [])),
        "",
        "2. RECORDED POTENTIAL BENEFITS (NOT INDEPENDENTLY VERIFIED)",
        "-" * 60,
    ]
    for idx, ben in enumerate(documented_benefits, start=1):
        safe_benefit = _evidence_scoped_prose(
            str(ben),
            supporting_nums_pdf,
            _narrative_gap_fallback("benefits", relevant_nums_pdf),
        )
        lines.extend(_w(f"  {idx}. {safe_benefit}"))
    if not documented_benefits:
        lines.extend(_w(_narrative_gap_fallback("benefits", relevant_nums_pdf)))

    lines.extend([
        "",
        "3. INTRODUCTION & RESEARCH QUESTION",
        "-" * 60,
        "3.1 Recorded Claim (not independently verified):",
        *_w(hypothesis_pdf),
        *_w(problem_pdf),
        "",
        "3.2 Background / Literature Review:",
        *_w(literature_pdf),
        "",
    ])
    lines.extend([
        "3.3 Proposed Measurable Objectives (work plan, not findings):",
        *_w(objectives_pdf),
    ])

    lines.extend([
        "",
        "4. METHODOLOGY & SYSTEM DESIGN",
        "-" * 60,
        "4.1 System Architecture:",
        *_w(architecture_pdf),
        "",
        "4.2 Technical Specifications:",
        *_w(specifications_pdf),
        "",
        "4.3 Proposed Implementation / Validation Methodology:",
        *_w(implementation_pdf),
        "",
        "5. RESEARCH STATUS & HEURISTIC ASSESSMENT MATRIX",
        "-" * 60,
        "5.1 Experiment or Proof-Verification Status:",
        *_w(setup_pdf),
        "",
        f"5.2 Heuristic Matrix Score (NSIS = {nsis:.4f} | Band = {overall_band}; not empirical evidence):",
        *_w(results_pdf),
        "",
        "Dimension Evaluation Rubric (heuristic scoring only):",
    ])
    for d in DIMENSIONS:
        xl = float((ev.get("x_levels") or {}).get(d, 0.0))
        sc = float(s_scores_dict.get(d, 0.0)) * 100.0
        sdp = float(sd.get(d, 0.0))
        bnd = bands.get(d, "Low Impact (Level 1)")
        lines.append(f"  - {d:<14} x_i = {xl:5.2f} | Cap = {sc:5.1f}% | SD_i = {sdp:5.1f}% | {bnd}")

    econ_pdf = report.get("economic_analytics")
    if econ_pdf and econ_pdf.get("metrics"):
        lines.extend([
            "",
            "5.2b Illustrative Rubric-Based Scenarios (not empirical results):",
        ])
        for m in econ_pdf.get("metrics", []):
            lines.append(f"  * {m.get('metric', '')}: Base={m.get('baseline', '')} -> Target={m.get('target', '')} (Delta: {m.get('delta', '')})")

    if pdf_dec:
        lines.extend([
            "",
            "5.2d HYPOTHESIS TEST STATUS:",
            "-" * 60,
            f"  [ {pdf_dec['stamp_title']} ]",
            f"  Status: {pdf_dec['decision_code']} (no test statistic, p-value, effect size, or VC dimension computed)",
            f"  Null Hypothesis (H0): {pdf_dec['h0_raw']}",
            f"  Alternative Hypothesis (H1): {pdf_dec['h1_raw']}",
        ])

    discussion = _evidence_scoped_prose(
        str(test_ev.get("discussion") or ""),
        relevant_nums_pdf,
        _discussion_gap_fallback(relevant_nums_pdf),
    )
    lines.extend([
        "",
        "5.3 Discussion:",
        *_w(discussion),
        *(
            _w(
                "Evidence weighed: {strengthen} source(s) strengthen, {qualify} qualify and {challenge} challenge the thesis "
                "(automated, unverified stances; only cited sources counted).".format(**_pdf_tally)
            )
            if sum((_pdf_tally := _discussion_stance_tally(
                source_evals_pdf, _cited_source_nums(discussion) & bib_citation_nums_pdf
            )).values())
            else []
        ),
        "",
        "",
        f"{REPORT_SECTION_ORDER['pestel']}. GLOBAL PESTEL ANALYSIS",
        "-" * 60,
        *_pestel_pdf_lines(str(back.get("pestel_analysis") or report.get("pestel_analysis") or ""), relevant_nums_pdf),
        "",
        f"{REPORT_SECTION_ORDER['recommendations']}. EVIDENCE-BASED RECOMMENDATIONS",
        "-" * 60,
        *_w(rec_sol_raw),
        "",
        f"{REPORT_SECTION_ORDER['conclusions']}. CONCLUSIONS & NEXT STEPS",
        "-" * 60,
        "8.1 Conclusion & Thesis Evaluation:",
        *_w(_evidence_scoped_prose(
            str(back.get("conclusion") or back.get("deployment_prerequisites") or ""),
            relevant_nums_pdf,
            _report_evidence_gap_fallback(
                "conclusion",
                relevant_nums_pdf,
                assessed_supporting_nums_pdf,
            ),
        )),
        "",
        "8.2 Proposed Future Validation Methodology:",
        *_w(future_pdf),
        "",
        "8.3 Recorded Evidence Appendices:",
        "Recorded evidence excerpts, when available, are included in appendices.zip. No formal proof or independent validation is provided.",
        "",
        "",
        f"{REPORT_SECTION_ORDER['analytics']}. CONSOLIDATED VISUAL ANALYTICS & ASSESSMENT MATRIX GRAPHS",
        "-" * 60,
        "Figure 9.1: Systemic Sustainability Matrix Assessment (Normalized SDi% Share)",
        "Figure 9.2: Coupled Bell-Curve Simulator (Net Envelope vs. Interdependence Rules)",
        "Figure 9.3: Rubric Operating-Level Profile (not measured research data)",
        "Hypothesis-test status: NOT TESTED; no statistical decision or proof is established.",
        "",
    ])

    competitiveness_context = report.get("competitiveness_context")
    if isinstance(competitiveness_context, dict):
        lines.extend([
            "9.4 IMD WORLD COMPETITIVENESS 2026 COUNTRY CONTEXT",
            "-" * 60,
        ])
        if competitiveness_context.get("status") == "matched":
            lines.extend([
                f"Economy: {competitiveness_context.get('country')}",
                f"Overall rank: {competitiveness_context.get('overall_rank')} of 70; score {float(competitiveness_context.get('overall_score') or 0):.2f}/100.",
                "Four factor scores:",
            ])
            lines.extend(
                f"  {item['name']}: rank {item['rank']} of 70; score {float(item['score']):.2f}/100."
                for item in competitiveness_context.get("factors") or []
            )
            lines.append("Twenty sub-factor ranks (rank 1 is strongest):")
            lines.extend(
                f"  {item['name']}: rank {item['rank']} of 70."
                for item in competitiveness_context.get("subfactors") or []
            )
            lines.extend(_w(str(competitiveness_context.get("recommendation_context") or "")))
            lines.append(str(competitiveness_context.get("source_citation") or ""))
            lines.append("These comparative results are descriptive context, not causal evidence.")
        else:
            lines.append(str(competitiveness_context.get("message") or "No unique country context was available."))
        lines.append("")

    lines.extend([
        f"{REPORT_SECTION_ORDER['references']}. REFERENCES",
        f"{len(bib)} cited source(s):",
        "-" * 60,
    ])
    for idx, b in enumerate(bib, start=1):
        citation_num = int(b.get("_citation_num") or idx)
        lines.extend(_w(f"  {citation_num}. {b.get('full_reference', '')}"))
        lines.append("")

    lines.extend([
        "=" * 76,
        "EXPERT MODERATION & VERIFICATION NOTICE:",
        "This paper must still be moderated and verified by an expert. Treat this as informational until verified.",
        "=" * 76,
        "",
    ])

    return build_pdf_bytes("\n".join(lines), title=str(report.get("paper_title") or "R&D Validation Paper")[:110])
