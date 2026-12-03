from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from core.constants import COLOR_GRIS, COLOR_SECCION, COLOR_TEXTO
from core.utils.charts import setup_chart_style

MESES_COMPLETOS = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}


def _set_integer_yticks(ax, valores):
    max_valor = int(max(valores))
    if max_valor <= 10:
        ax.set_yticks(range(0, max_valor + 1))
    else:
        ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))


def grafica_carpetas_por_mes(
    carpetas_por_mes,
    output_path: Path,
):
    setup_chart_style()

    datos = sorted(carpetas_por_mes, key=lambda r: (r["anio"], r["mes"]))
    etiquetas = [f"{MESES_COMPLETOS[r['mes']]}\n{r['anio']}" for r in datos]
    valores = [r["total"] for r in datos]
    media = sum(valores) / len(valores)

    fig, ax = plt.subplots(figsize=(14, 6))

    ax.plot(
        etiquetas,
        valores,
        color=COLOR_SECCION,
        linewidth=3,
        marker="o",
        markersize=9.5,
        markerfacecolor="white",
        markeredgecolor=COLOR_SECCION,
        markeredgewidth=2.5,
        zorder=3,
    )

    for i, (x, val) in enumerate(zip(etiquetas, valores)):
        ax.annotate(
            f"{val:,}".replace(",", " "),
            (x, val),
            textcoords="offset points",
            xytext=(0, 12),
            ha="center",
            fontsize=10.5,
            fontweight="bold",
            color=COLOR_TEXTO,
            bbox=dict(
                boxstyle="round,pad=0.2",
                facecolor="white",
                edgecolor=COLOR_SECCION,
                linewidth=1.2,
            ),
        )

    media_label = f"Media = {media:,.0f}".replace(",", " ")
    ax.axhline(
        y=media,
        color=COLOR_GRIS,
        linestyle="--",
        linewidth=1.5,
        zorder=1,
    )
    ax.text(
        len(etiquetas) - 0.5,
        media,
        f"  {media_label}",
        ha="left",
        va="bottom",
        fontsize=9.5,
        color=COLOR_GRIS,
        style="italic",
    )

    ax.set_ylabel("Carpetas", fontsize=12, color=COLOR_TEXTO, fontweight="bold")
    _set_integer_yticks(ax, valores)
    ax.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", " "))
    )

    y_min = -0.1 if min(valores) == 0 else min(valores) * 0.965
    y_max = max(valores) * 1.06
    ax.set_ylim(y_min, y_max)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(COLOR_TEXTO)
    ax.spines["bottom"].set_color(COLOR_TEXTO)

    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)

    ax.tick_params(colors=COLOR_TEXTO)
    plt.xticks(rotation=0, ha="center")
    for label in (*ax.get_xticklabels(), *ax.get_yticklabels()):
        label.set_fontsize(11.5)
        # label.set_fontweight("bold")

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path
