#!/usr/bin/env python3
"""Template 2: Top-Conference English ML Pipeline (RAG + Multi-Step Reasoning)."""

from __future__ import annotations
import sys
from pathlib import Path

SKILL_SCRIPTS = Path("/Users/swan/.agents/skills/svg-paper-figure/scripts")
sys.path.insert(0, str(SKILL_SCRIPTS))

import svgmath as M  # noqa: E402
from fig_style import ACCENT, BODY, INK, MUTED, PANEL, TINT, Canvas, esc  # noqa: E402

W, H = 1440, 620


def stage_badge(c: Canvas, cx: float, cy: float, n: int) -> None:
    c.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="{ACCENT["challenge"]}" stroke="{INK}" stroke-width="1.3"/>'
    )
    c.text(cx, cy + 4.5, str(n), size=13, weight="bold", anchor="middle", fill="#FFFFFF")


def module_box(c: Canvas, x: float, y: float, w: float, h: float, stage: int, icon: str, title: str, subtitle: str, tone: str) -> None:
    c.rect(x, y, w, h, fill=PANEL[tone], stroke=INK, sw=1.5, rx=10)
    c.rect(x, y, w, 46, fill=TINT[tone], stroke=INK, sw=1.2, rx=10)
    stage_badge(c, x + 22, y + 23, stage)
    c.icon(icon, x + 42, y + 12, 22, ACCENT[tone], 1.7)
    c.text(x + 72, y + 28, title, size=16.5, weight="bold", fill=INK)
    c.text(x + w - 14, y + 28, subtitle, size=12.5, anchor="end", fill=MUTED)


def inner_card(c: Canvas, x: float, y: float, w: float, h: float, title: str, spec: str, lines: list[str], accent: str = "#8A94A6") -> None:
    c.rect(x, y, w, h, fill="#FFFFFF", stroke=accent, sw=1.1, rx=7)
    c.text(x + 12, y + 24, title, size=14.5, weight="bold", fill=INK)
    if spec:
        c.text(x + w - 12, y + 24, spec, size=12, anchor="end", fill=MUTED)
    yy = y + 48
    for line in lines:
        c.text(x + 12, yy, line, size=13, fill=BODY)
        yy += 22


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "public" / "templates"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_svg = out_dir / "tpl2_conference_rag_pipeline.svg"

    c = Canvas(W, H, "Retrieval-Augmented Multi-Step Reasoning Pipeline")
    M.out = c.body

    # Header
    c.text(24, 38, "Retrieval-Augmented Multi-Step Reasoning Pipeline", size=22, weight="bold", fill="#111111")
    c.text(W - 24, 38, "Conference Block Style · 1440 Grid · Vector + STIX Math", size=13, anchor="end", fill=MUTED)

    # 4 columns summing cleanly within 24..1416 (width = 1392)
    # 4 cols * 324 + 3 gaps * 32 = 1296 + 96 = 1392
    y_top, mh = 62, 468
    cw, gap = 324, 32
    xs = [24 + i * (cw + gap) for i in range(4)]

    # Stage 1: Query Decomposition
    module_box(c, xs[0], y_top, cw, mh, 1, "chat", "Query Planner", "Input", "blue")
    inner_card(c, xs[0] + 14, y_top + 64, cw - 28, 108, "Raw User Query", "Prompt", [
        "Complex multi-hop question",
        "Constraint & entity extraction",
        "Task type classification",
    ], ACCENT["blue"])
    inner_card(c, xs[0] + 14, y_top + 190, cw - 28, 120, "Sub-Query Decomposition", "k steps", [
        "Split into atomic sub-goals",
        "Dependency DAG ordering",
        "Dense + lexical query rewrite",
    ], ACCENT["blue"])
    c.rect(xs[0] + 14, y_top + 328, cw - 28, 122, fill="#FFFFFF", stroke=ACCENT["blue"], sw=1.1, rx=7)
    c.text(xs[0] + 26, y_top + 352, "Formulation", size=14, weight="bold", fill=INK)
    M.T_mixed(xs[0] + 26, y_top + 382, [("Decompose: ", False), ("q → {q_{1}, …, q_{m}}", True)], 13.5)
    M.T_mixed(xs[0] + 26, y_top + 412, [("Embed: ", False), ("e_{i} = E_{θ}(q_{i}) ∈ R^{d}", True)], 13.5)

    # Stage 2: Hybrid Retrieval
    module_box(c, xs[1], y_top, cw, mh, 2, "database", "Hybrid Retriever", "Index", "teal")
    inner_card(c, xs[1] + 14, y_top + 64, cw - 28, 108, "Dense Vector Search", "HNSW", [
        "Cosine similarity top-N",
        "Domain-tuned bi-encoder",
        "Sub-20ms ANN lookup",
    ], ACCENT["teal"])
    inner_card(c, xs[1] + 14, y_top + 190, cw - 28, 120, "Sparse Lexical + RRF", "BM25", [
        "Exact symbol & acronym recall",
        "Reciprocal Rank Fusion (RRF)",
        "Cross-encoder top-k reranking",
    ], ACCENT["teal"])
    c.rect(xs[1] + 14, y_top + 328, cw - 28, 122, fill="#FFFFFF", stroke=ACCENT["teal"], sw=1.1, rx=7)
    c.text(xs[1] + 26, y_top + 352, "Scoring Objective", size=14, weight="bold", fill=INK)
    M.T_mixed(xs[1] + 26, y_top + 382, [("RRF: ", False), ("s(d) = Σ (k + r_{j}(d))^{-1}", True)], 13.5)
    M.T_mixed(xs[1] + 26, y_top + 412, [("Context: ", False), ("C_{k} = TopK(s, D)", True)], 13.5)

    # Stage 3: Iterative Reasoner
    module_box(c, xs[2], y_top, cw, mh, 3, "spark", "Iterative Reasoner", "LLM", "amber")
    inner_card(c, xs[2] + 14, y_top + 64, cw - 28, 108, "Evidence Synthesis", "CoT", [
        "Ground intermediate claims",
        "Cross-document reconciliation",
        "Structured scratchpad trace",
    ], ACCENT["amber"])
    inner_card(c, xs[2] + 14, y_top + 190, cw - 28, 120, "Tool & Memory Loop", "T ≤ 4", [
        "Trigger follow-up retrieval",
        "Execute sandbox verifier",
        "Prune low-salience spans",
    ], ACCENT["amber"])
    c.rect(xs[2] + 14, y_top + 328, cw - 28, 122, fill="#FFFFFF", stroke=ACCENT["amber"], sw=1.1, rx=7)
    c.text(xs[2] + 26, y_top + 352, "Generation Policy", size=14, weight="bold", fill=INK)
    M.T_mixed(xs[2] + 26, y_top + 382, [("Step: ", False), ("z_{t} ~ p_{φ}(z | q, C_{k}, z_{<t})", True)], 13.5)
    M.T_mixed(xs[2] + 26, y_top + 412, [("Stop when: ", False), ("conf(z_{t}) ≥ τ", True)], 13.5)

    # Stage 4: Verification & Output
    module_box(c, xs[3], y_top, cw, mh, 4, "shield", "Faithful Verifier", "Output", "green")
    inner_card(c, xs[3] + 14, y_top + 64, cw - 28, 108, "Claim Attribution", "NLI", [
        "Entailment check vs evidence",
        "Inline span-level citations",
        "Hallucination flag & abstain",
    ], ACCENT["green"])
    inner_card(c, xs[3] + 14, y_top + 190, cw - 28, 120, "Calibrated Response", "Final", [
        "Verified answer + proof trail",
        "Confidence score reporting",
        "Audit log export for eval",
    ], ACCENT["green"])
    c.rect(xs[3] + 14, y_top + 328, cw - 28, 122, fill="#FFFFFF", stroke=ACCENT["green"], sw=1.1, rx=7)
    c.text(xs[3] + 26, y_top + 352, "Verification Gate", size=14, weight="bold", fill=INK)
    M.T_mixed(xs[3] + 26, y_top + 382, [("Faithfulness: ", False), ("F(y, C_{k}) ≥ δ", True)], 13.5)
    M.T_mixed(xs[3] + 26, y_top + 412, [("Output: ", False), ("y^{*} = argmax p_{φ}(y)", True)], 13.5)

    # Horizontal arrows between modules
    for i in range(3):
        x1 = xs[i] + cw
        x2 = xs[i + 1] - 2
        c.arrow(x1, y_top + 118, x2, y_top + 118)
        c.arrow(x1, y_top + 250, x2, y_top + 250)

    # Legend bar
    ly = 550
    c.rect(24, ly, W - 48, 46, fill="#F8FAFC", stroke="#CBD5E1", sw=1.0, rx=8)
    stage_badge(c, 48, ly + 23, 1)
    c.text(68, ly + 28, "1–4 = Pipeline stage", size=13.5, fill=BODY)
    c.arrow(240, ly + 23, 286, ly + 23)
    c.text(298, ly + 28, "Forward data flow", size=13.5, fill=BODY)
    c.text(W - 40, ly + 28, "Editable Vector SVG · STIX Math · Print-ready 180 mm double-column PDF", size=13, anchor="end", fill=MUTED)

    c.save(str(out_svg))
    print(f"Wrote {out_svg}")


if __name__ == "__main__":
    main()
