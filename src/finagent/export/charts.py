"""研报图表渲染（matplotlib + Noto CJK，Docker/Windows 均可）。"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

_THEME = {
    "figure.facecolor": "#0B1020",
    "axes.facecolor": "#111827",
    "axes.edgecolor": "#374151",
    "axes.labelcolor": "#E5E7EB",
    "xtick.color": "#9CA3AF",
    "ytick.color": "#9CA3AF",
    "text.color": "#E5E7EB",
}

_CJK_FONT_PATH: str | None = None


def _find_cjk_font() -> str | None:
    global _CJK_FONT_PATH
    if _CJK_FONT_PATH is not None:
        return _CJK_FONT_PATH
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ]
    for fp in candidates:
        if Path(fp).is_file():
            _CJK_FONT_PATH = fp
            return fp
    return None


def _font_props():
    from matplotlib.font_manager import FontProperties

    fp = _find_cjk_font()
    if fp:
        return FontProperties(fname=fp)
    return FontProperties()


def setup_mpl() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    fp = _find_cjk_font()
    if fp:
        font_manager.fontManager.addfont(fp)
        name = font_manager.FontProperties(fname=fp).get_name()
        plt.rcParams["font.family"] = name
        plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
    plt.rcParams.update(_THEME)
    plt.rcParams["axes.unicode_minus"] = False


def _fig_to_png(fig: Any, dpi: int = 200) -> bytes:
    import matplotlib.pyplot as plt

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def chart_financial_bar(indicators: list[dict[str, Any]]) -> bytes | None:
    numeric: list[tuple[str, float, str]] = []
    for it in indicators:
        unit = str(it.get("unit", ""))
        if unit not in ("亿元", "亿", "万元", "GWh"):
            continue
        try:
            numeric.append((str(it.get("name", ""))[:10], float(it.get("value", "")), unit))
        except (TypeError, ValueError):
            continue
    if len(numeric) < 2:
        return None
    numeric.sort(key=lambda x: x[1], reverse=True)
    numeric = numeric[:6]

    import matplotlib.pyplot as plt

    setup_mpl()
    fp = _font_props()
    fig, ax = plt.subplots(figsize=(7.5, 4))
    names = [n for n, _, _ in numeric]
    vals = [v for _, v, _ in numeric]
    colors = ["#3B82F6", "#6366F1", "#8B5CF6", "#2563EB", "#1D4ED8", "#1E40AF"]
    bars = ax.barh(names[::-1], vals[::-1], color=colors[: len(names)][::-1], height=0.6)
    ax.set_title("核心财务指标对比", fontproperties=fp, fontsize=14, fontweight="bold", pad=12)
    ax.grid(axis="x", alpha=0.3)
    for bar, val, (_, _, unit) in zip(bars, vals[::-1], numeric[::-1], strict=True):
        ax.text(
            bar.get_width() + max(vals) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{val:g} {unit}",
            va="center",
            fontsize=9,
            color="#93C5FD",
            fontproperties=fp,
        )
    for lbl in ax.get_yticklabels():
        lbl.set_fontproperties(fp)
    fig.tight_layout()
    return _fig_to_png(fig)


def chart_market_pie(indicators: list[dict[str, Any]]) -> bytes | None:
    pct: list[tuple[str, float]] = []
    for it in indicators:
        if str(it.get("unit", "")) != "%":
            continue
        try:
            v = float(it.get("value", ""))
            if 0 < v <= 100:
                pct.append((str(it.get("name", ""))[:14], v))
        except (TypeError, ValueError):
            continue
    if len(pct) < 2:
        return None

    import matplotlib.pyplot as plt

    setup_mpl()
    fp = _font_props()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    labels = [n for n, _ in pct]
    sizes = [v for _, v in pct]
    colors = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"]
    _, _, autotexts = ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
        colors=colors[: len(pct)],
        startangle=90,
        textprops={"fontproperties": fp, "fontsize": 9},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
    ax.set_title("市占率与百分比指标", fontproperties=fp, fontsize=14, fontweight="bold")
    fig.tight_layout()
    return _fig_to_png(fig)


def chart_confidence(indicators: list[dict[str, Any]]) -> bytes | None:
    if len(indicators) < 3:
        return None

    import matplotlib.pyplot as plt

    setup_mpl()
    fp = _font_props()
    names = [str(it.get("name", ""))[:8] for it in indicators[:8]]
    confs: list[float] = []
    for it in indicators[:8]:
        try:
            confs.append(float(it.get("confidence", 0.9)) * 100)
        except (TypeError, ValueError):
            confs.append(90.0)
    fig, ax = plt.subplots(figsize=(7, 3.5))
    bar_colors = ["#10B981" if c >= 80 else "#F59E0B" if c >= 60 else "#EF4444" for c in confs]
    ax.bar(names, confs, color=bar_colors, width=0.55)
    ax.set_ylim(0, 105)
    ax.set_ylabel("置信度 (%)", fontproperties=fp)
    ax.set_title("指标抽取置信度", fontproperties=fp, fontsize=13, fontweight="bold")
    ax.axhline(80, color="#10B981", linestyle="--", alpha=0.5, linewidth=1)
    for lbl in ax.get_xticklabels():
        lbl.set_fontproperties(fp)
        lbl.set_rotation(25)
        lbl.set_ha("right")
    fig.tight_layout()
    return _fig_to_png(fig)


def build_chart_images(indicators: list[dict[str, Any]]) -> list[dict[str, str]]:
    """返回 [{id, title, png_base64}, ...] 供 API / 前端使用。"""
    import base64

    specs = [
        ("financial", "图 1  核心财务指标", chart_financial_bar),
        ("market", "图 2  市占率结构", chart_market_pie),
        ("confidence", "图 3  数据置信度", chart_confidence),
    ]
    out: list[dict[str, str]] = []
    for cid, title, fn in specs:
        png = fn(indicators)
        if png:
            out.append(
                {
                    "id": cid,
                    "title": title,
                    "png_base64": base64.b64encode(png).decode("ascii"),
                }
            )
    return out
