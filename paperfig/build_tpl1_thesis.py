#!/usr/bin/env python3
"""Template 1: Chinese Thesis 14.5cm Layered Architecture (宋体 + Times New Roman)."""

from __future__ import annotations
import sys
from pathlib import Path

SKILL_SCRIPTS = Path("/Users/swan/.agents/skills/svg-paper-figure/scripts")
sys.path.insert(0, str(SKILL_SCRIPTS))

from serif_style import SERIF, SerifCanvas, sw  # noqa: E402
from fig_style import ACCENT, BODY, INK, MUTED, PANEL, TINT, esc  # noqa: E402

W, H = 1240, 816
LEFT, RIGHT = 40, 1200
MAIN_R = 880
BRANCH_L, BRANCH_R = 900, 1200


def T(c, x, y, s, size=16, weight="normal", fill=BODY, anchor="start", max_w=None):
    if max_w is not None:
        assert sw(s, size, weight == "bold") <= max_w, (
            f"{s!r} overflows {max_w}: {sw(s, size, weight == 'bold'):.1f}"
        )
    c.text(x, y, s, size=size, weight=weight, fill=fill, anchor=anchor)


def badge(c, cx, cy, n, r=14):
    c.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ACCENT["challenge"]}" '
        f'stroke="{INK}" stroke-width="1.3"/>'
    )
    T(c, cx, cy + 5.2, str(n), size=15, weight="bold", anchor="middle", fill="#FFFFFF")


def vtext(c, cx, cy, s, size, weight="normal", fill=BODY):
    c.body.append(
        f'<text x="{cx}" y="{cy}" font-family="{SERIF}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="middle" fill="{fill}" '
        f'transform="rotate(-90 {cx} {cy})" xml:space="preserve">{esc(s)}</text>'
    )


def panel(c, x, y, w, h, no, icon, name, role, tone, name_size=22):
    c.rect(x, y, w, h, fill=PANEL[tone], stroke=INK, sw=1.4, rx=9)
    c.rect(x, y, 6, h, fill=ACCENT[tone], stroke=ACCENT[tone], sw=0, rx=3)
    badge(c, x + 26, y + 30, no)
    c.icon(icon, x + 14, y + 54, 26, ACCENT[tone], 1.7)
    assert sw(name, name_size, True) <= h - 24, f"vertical name {name!r} too long"
    assert sw(role, 12.5) <= h - 24, f"vertical role {role!r} too long"
    vtext(c, x + 62, y + h / 2, name, name_size, "bold", INK)
    vtext(c, x + 86, y + h / 2, role, 12.5, "normal", MUTED)


def comp(c, x, y, w, h, icon, title, lines, tone="gray", title_size=17, line_size=15):
    c.rect(x, y, w, h, fill="#FFFFFF", stroke="#8A94A6", sw=1.0, rx=7)
    c.icon(icon, x + 10, y + 8, 16, ACCENT[tone], 1.5)
    T(c, x + 32, y + 29, title, size=title_size, weight="bold", fill=INK, max_w=w - 42)
    yy = y + 53
    for line in lines:
        T(c, x + 12, yy, line, size=line_size, fill=MUTED, max_w=w - 24)
        yy += 26


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "public" / "templates"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_svg = out_dir / "tpl1_thesis_rag_arch.svg"

    c = SerifCanvas(W, H, "多智能体检索增强系统总体架构")
    T(c, 40, 44, "多智能体检索增强（RAG）系统总体分层架构图", size=23, weight="bold", fill="#111111")
    T(c, RIGHT, 44, "①–④ = 请求穿层流向 · 虚线框 = 外部模型与知识旁路", size=13, anchor="end", fill=MUTED)

    # Top actor bar
    c.rect(LEFT, 66, RIGHT - LEFT, 68, fill=TINT["blue"], stroke=INK, sw=1.4, rx=8)
    c.icon("user", 58, 84, 24, ACCENT["blue"], 1.8)
    T(c, 92, 106, "科研人员 / 业务终端用户", size=18, weight="bold", fill=INK)
    T(c, 340, 106, "Web / API 多端接入 · 统一身份认证与会话上下文保持", size=14.5, fill=MUTED)

    # Layer 1: Interaction
    y1 = 156
    panel(c, LEFT, y1, RIGHT - LEFT, 124, 1, "browser", "交互层", "Web UI", "blue", 21)
    cw = (1046 - 36) / 4
    for i, (icon, title, lines) in enumerate([
        ("chat", "多轮对话台", ["流式 SSE 渲染", "引用溯源高亮"]),
        ("doc", "文档工作区", ["PDF/Markdown 解析", "切片预览与标注"]),
        ("gear", "策略配置", ["Top-k / 温度调控", "知识库范围切换"]),
        ("shield", "安全鉴权", ["RBAC 角色控制", "Token 配额校验"]),
    ]):
        comp(c, 140 + i * (cw + 12), y1 + 16, cw, 92, icon, title, lines, "blue")

    # Layer 2: Orchestration
    y2 = 300
    panel(c, LEFT, y2, RIGHT - LEFT, 124, 2, "route", "编排层", "Agent", "teal", 21)
    for i, (icon, title, lines) in enumerate([
        ("gear", "意图路由", ["查询改写与拆解", "多任务并发分发"]),
        ("layers", "混合检索", ["BM25 + 稠密向量", "RRF 倒排融合"]),
        ("check", "重排校验", ["Cross-Encoder 精排", "幻觉一致性检测"]),
        ("clock", "状态记忆", ["短期工作记忆", "长时摘要压缩"]),
    ]):
        comp(c, 140 + i * (cw + 12), y2 + 16, cw, 92, icon, title, lines, "teal")

    # Layer 3: Core Services (Main left)
    y3 = 444
    panel(c, LEFT, y3, MAIN_R - LEFT, 124, 3, "server", "服务层", "MicroSvc", "green", 20)
    cws = (726 - 24) / 3
    for i, (icon, title, lines) in enumerate([
        ("doc", "文档索引服务", ["版面识别与语义分块", "增量向量化入库"]),
        ("bolt", "工具调用引擎", ["沙箱函数执行", "超时熔断与重试"]),
        ("table", "评测审计服务", ["召回率 / 延迟监控", "全链路 Trace 日志"]),
    ]):
        comp(c, 140 + i * (cws + 12), y3 + 16, cws, 92, icon, title, lines, "green", 16.5, 14.5)

    # Layer 4: Data & Storage (Main left)
    y4 = 588
    panel(c, LEFT, y4, MAIN_R - LEFT, 124, 4, "database", "数据层", "Storage", "gray", 20)
    for i, (icon, title, lines) in enumerate([
        ("database", "向量数据库", ["HNSW 近似检索", "元数据过滤索引"]),
        ("cache", "关系与缓存", ["PostgreSQL 业务库", "Redis 会话热缓存"]),
        ("toolbox", "对象存储", ["原始文献与快照", "版本化归档管理"]),
    ]):
        comp(c, 140 + i * (cws + 12), y4 + 16, cws, 92, icon, title, lines, "gray", 16.5, 14.5)

    # Side Branch: External LLM & Model Gateway
    c.rect(BRANCH_L, y3, BRANCH_R - BRANCH_L, y4 + 124 - y3, fill=TINT["amber"], stroke=ACCENT["amber"], sw=1.5, rx=9, dash="6,4")
    T(c, BRANCH_L + 16, y3 + 28, "外部模型推理网关", size=17, weight="bold", fill=INK)
    T(c, BRANCH_L + 16, y3 + 48, "LLM / Embedding API", size=12.5, fill=MUTED)
    comp(c, BRANCH_L + 14, y3 + 64, BRANCH_R - BRANCH_L - 28, 90, "spark", "大语言模型池", ["推理生成与函数调用", "多供应商容灾路由"], "amber", 16, 14)
    comp(c, BRANCH_L + 14, y3 + 168, BRANCH_R - BRANCH_L - 28, 90, "layers", "嵌入与重排模型", ["高维语义向量编码", "低延迟批量推理"], "amber", 16, 14)

    # Vertical flow arrows
    for ax in (320, 620):
        c.arrow(ax, 134, ax, y1 - 2)
        c.arrow(ax, y1 + 124, ax, y2 - 2)
        c.arrow(ax, y2 + 124, ax, y3 - 2)
        c.arrow(ax, y3 + 124, ax, y4 - 2)

    # Side branch arrows
    c.arrow(MAIN_R, y3 + 62, BRANCH_L - 2, y3 + 62, color=ACCENT["amber"], dash="5,3")
    c.arrow(BRANCH_L, y4 + 62, MAIN_R + 2, y4 + 62, color=ACCENT["amber"], dash="5,3")

    # Bottom caption strip
    c.rect(LEFT, 734, RIGHT - LEFT, 56, fill="#F8FAFC", stroke="#CBD5E1", sw=1.0, rx=7)
    T(c, LEFT + 18, 767, "排版规格：14.5 cm 中文硕博论文标准幅宽 · 宋体 + Times New Roman · 全矢量可编辑（支持 Visio / AI / LaTeX / Word 无损导入）", size=14, fill=BODY)

    c.save(str(out_svg))
    print(f"Wrote {out_svg}")


if __name__ == "__main__":
    main()
