#!/usr/bin/env python3
"""Template 3: Dual-Branch Cross-Modal Fusion & Alignment Framework (SCI / CVPR / MICCAI)."""

from __future__ import annotations
import sys
from pathlib import Path

SKILL_SCRIPTS = Path("/Users/swan/.agents/skills/svg-paper-figure/scripts")
sys.path.insert(0, str(SKILL_SCRIPTS))

import svgmath as M  # noqa: E402
from fig_style import ACCENT, BODY, INK, MUTED, PANEL, TINT, Canvas  # noqa: E402

W, H = 1440, 620


def stage_badge(c: Canvas, cx: float, cy: float, n: int) -> None:
    c.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="{ACCENT["challenge"]}" stroke="{INK}" stroke-width="1.3"/>'
    )
    c.text(cx, cy + 4.5, str(n), size=13, weight="bold", anchor="middle", fill="#FFFFFF")


def module_box(c: Canvas, x: float, y: float, w: float, h: float, stage: int, icon: str, title: str, spec: str, tone: str) -> None:
    c.rect(x, y, w, h, fill=PANEL[tone], stroke=INK, sw=1.5, rx=10)
    c.rect(x, y, w, 46, fill=TINT[tone], stroke=INK, sw=1.2, rx=10)
    stage_badge(c, x + 22, y + 23, stage)
    c.icon(icon, x + 42, y + 12, 22, ACCENT[tone], 1.7)
    c.text(x + 72, y + 28, title, size=16.5, weight="bold", fill=INK)
    c.text(x + w - 14, y + 28, spec, size=12.5, anchor="end", fill=MUTED)


def card(c: Canvas, x: float, y: float, w: float, h: float, title: str, right: str, lines: list[str], border: str) -> None:
    c.rect(x, y, w, h, fill="#FFFFFF", stroke=border, sw=1.1, rx=7)
    c.text(x + 12, y + 24, title, size=14.5, weight="bold", fill=INK)
    if right:
        c.text(x + w - 12, y + 24, right, size=12, anchor="end", fill=MUTED)
    yy = y + 48
    for line in lines:
        c.text(x + 12, yy, line, size=13, fill=BODY)
        yy += 22


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "public" / "templates"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_svg = out_dir / "tpl3_multimodal_fusion.svg"

    c = Canvas(W, H, "Dual-Branch Cross-Modal Fusion & Alignment Framework")
    M.out = c.body
    c.text(24, 38, "Dual-Branch Cross-Modal Fusion & Alignment Framework", size=22, weight="bold", fill="#111111")
    c.text(W - 24, 38, "SCI / CVPR / MICCAI General Template · Editable Vector SVG", size=13, anchor="end", fill=MUTED)

    # 3 columns: 432 + 448 + 432 + 2*40 = 1392
    y_top, mh = 62, 468
    w1, w2, w3, gap = 432, 448, 432, 40
    x1 = 24
    x2 = x1 + w1 + gap
    x3 = x2 + w2 + gap

    # Stage 1: Dual Encoders
    module_box(c, x1, y_top, w1, mh, 1, "layers", "Dual-Branch Encoders", "Modality A + B", "blue")
    card(c, x1 + 16, y_top + 66, w1 - 32, 168, "Branch A: Spatial / Visual Encoder", "ViT / ResNet", [
        "Patch embedding + positional encoding",
        "Multi-scale hierarchical feature map",
        "Global & regional token pooling",
        "Output tensor: F_v ∈ R^(N × d)",
    ], ACCENT["blue"])
    card(c, x1 + 16, y_top + 256, w1 - 32, 192, "Branch B: Sequence / Semantic Encoder", "Transformer", [
        "Tokenized clinical / tabular / text stream",
        "Bidirectional self-attention layers",
        "Domain prompt prefix conditioning",
        "Output tensor: F_t ∈ R^(M × d)",
    ], ACCENT["teal"])

    # Stage 2: Cross-Modal Fusion
    module_box(c, x2, y_top, w2, mh, 2, "bolt", "Cross-Modal Fusion Core", "Interaction", "amber")
    card(c, x2 + 16, y_top + 66, w2 - 32, 118, "Bidirectional Cross-Attention", "Multi-Head", [
        "Visual queries attend to semantic keys/values",
        "Semantic queries refine salient spatial regions",
    ], ACCENT["amber"])
    card(c, x2 + 16, y_top + 202, w2 - 32, 110, "Gated Residual Bottleneck", "Adaptive", [
        "Dynamic modality gate α ∈ [0, 1]",
        "Suppresses noisy or missing-modality channels",
    ], ACCENT["amber"])
    c.rect(x2 + 16, y_top + 330, w2 - 32, 118, fill="#FFFFFF", stroke=ACCENT["amber"], sw=1.1, rx=7)
    c.text(x2 + 28, y_top + 354, "Fusion Equations", size=14.5, weight="bold", fill=INK)
    M.T_mixed(x2 + 28, y_top + 384, [("Attn: ", False), ("H = Softmax(Q K^{T} / √{d}) V", True)], 13.5)
    M.T_mixed(x2 + 28, y_top + 416, [("Gate: ", False), ("Z = α ⊙ H_{v} + (1 − α) ⊙ H_{t}", True)], 13.5)

    # Stage 3: Dual-Head Supervision
    module_box(c, x3, y_top, w3, mh, 3, "table", "Dual-Head & Joint Loss", "Supervision", "green")
    card(c, x3 + 16, y_top + 66, w3 - 32, 118, "Task Prediction Head", "MLP / Dec", [
        "Classification, regression, or segmentation",
        "Calibrated probability / mask output ŷ",
    ], ACCENT["green"])
    card(c, x3 + 16, y_top + 202, w3 - 32, 110, "Contrastive Alignment Head", "InfoNCE", [
        "Pulls matched (v, t) pairs in latent space",
        "Improves zero-shot & cross-domain transfer",
    ], ACCENT["green"])
    c.rect(x3 + 16, y_top + 330, w3 - 32, 118, fill="#FFFFFF", stroke=ACCENT["green"], sw=1.1, rx=7)
    c.text(x3 + 28, y_top + 354, "Total Training Objective", size=14.5, weight="bold", fill=INK)
    M.T_mixed(x3 + 28, y_top + 384, [("Loss: ", False), ("L_{total} = L_{task} + λ_{1} L_{align} + λ_{2} L_{reg}", True)], 13.5)
    M.T_mixed(x3 + 28, y_top + 416, [("Balance: ", False), ("λ_{1} = 0.2,  λ_{2} = 10^{-4}", True)], 13.5)

    # Arrows
    c.arrow(x1 + w1, y_top + 150, x2 - 2, y_top + 150)
    c.arrow(x1 + w1, y_top + 350, x2 - 2, y_top + 350)
    c.arrow(x2 + w2, y_top + 150, x3 - 2, y_top + 150)
    c.arrow(x2 + w2, y_top + 260, x3 - 2, y_top + 260)

    # Legend
    ly = 550
    c.rect(24, ly, W - 48, 46, fill="#F8FAFC", stroke="#CBD5E1", sw=1.0, rx=8)
    stage_badge(c, 48, ly + 23, 1)
    c.text(68, ly + 28, "1–3 = Architecture stage", size=13.5, fill=BODY)
    c.arrow(260, ly + 23, 306, ly + 23)
    c.text(318, ly + 28, "Feature tensor flow", size=13.5, fill=BODY)
    c.text(W - 40, ly + 28, "100% Vector SVG + STIX Math · Ready for IEEE / Springer / Elsevier / LaTeX", size=13, anchor="end", fill=MUTED)

    c.save(str(out_svg))
    print(f"Wrote {out_svg}")


if __name__ == "__main__":
    main()
