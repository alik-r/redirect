# -*- coding: utf-8 -*-
"""
Sərbəst iş 10. Təsnifat modelləri: kredit riskinin skorinqi
Tələbə: Əlikamran Rzayev, qrup 526 | Müəllim: prof. Əli Vəliyev

Tapşırıq 1: Təhsil və məşğulluq növləri üzrə müraciət sayı və defolt nisbəti (pivot cədvəl).
Tapşırıq 2: IF + AND qaydası: yaş < 25 və gəlir < orta gəlir -> "Yüksək risk", əks halda "Aşağı risk";
            hər risk qrupunda faktiki defoltların sayı (COUNTIFS).

İşə salma:  python si10_kredit_skorinq.py
Nəticə:     cixis/hesabat.html (cədvəllər + qrafiklər) və cixis/*.csv
"""

import base64
import io
import os

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # qrafikləri ekrana yox, fayla çəkirik
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

QOVLUQ = os.path.dirname(os.path.abspath(__file__))
DATA_FAYL = os.path.join(QOVLUQ, "SI10_kredit_muracietleri.csv")
CIXIS = os.path.join(QOVLUQ, "cixis")
YAS_HEDDI = 25

TEHSIL_SIRA = ["Orta", "Orta ixtisas", "Bakalavr", "Magistr və yuxarı", "Cəmi"]
MESGUL_SIRA = ["Dövlət sektoru", "Özəl sektor", "Fərdi sahibkar", "Qeyri-rəsmi məşğul", "Pensiyaçı", "Cəmi"]


def faiz(x):
    return f"{x * 100:.1f}%"


def pivot_cedvel(df, sutun, sira):
    """Pivot Table: sətirlər = kateqoriya; dəyərlər = say, defolt sayı, defolt nisbəti.
    defolt sütunu 0/1 olduğundan onun ortalaması (mean) = defolt nisbəti."""
    pv = pd.pivot_table(df, index=sutun, values="defolt",
                        aggfunc=["count", "sum", "mean"], margins=True, margins_name="Cəmi")
    pv.columns = ["Müraciət sayı", "Defolt sayı", "Defolt nisbəti"]
    return pv.reindex(sira)


def sutun_qrafik(seriya, basliq):
    """Defolt nisbəti üçün sütun qrafiki çəkir və HTML-ə yerləşdirmək üçün base64 PNG qaytarır."""
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(seriya.index, seriya.values, color="#1F4E79")
    for b, v in zip(bars, seriya.values):
        ax.text(b.get_x() + b.get_width() / 2, v, faiz(v), ha="center", va="bottom")
    ax.set_title(basliq)
    ax.set_ylabel("Defolt nisbəti")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_ylim(0, seriya.max() * 1.2)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def html_cedvel(df):
    return df.to_html(formatters={"Defolt nisbəti": faiz}, border=0, classes="cedvel", index_names=False)


# ---------------------------------------------------------------- Verilənlər
df = pd.read_csv(DATA_FAYL, encoding="utf-8-sig")
os.makedirs(CIXIS, exist_ok=True)
print(f"Müraciət sayı: {len(df)}, defolt sayı: {df['defolt'].sum()}, defolt nisbəti: {faiz(df['defolt'].mean())}")

# ---------------------------------------------------------------- Tapşırıq 1
pv_tehsil = pivot_cedvel(df, "təhsil", TEHSIL_SIRA)
pv_mesgul = pivot_cedvel(df, "məşğulluq_növü", MESGUL_SIRA)
print("\nTAPŞIRIQ 1a — Təhsil üzrə\n", pv_tehsil.to_string(formatters={"Defolt nisbəti": faiz}))
print("\nTAPŞIRIQ 1b — Məşğulluq növü üzrə\n", pv_mesgul.to_string(formatters={"Defolt nisbəti": faiz}))
pv_tehsil.to_csv(os.path.join(CIXIS, "tapsiriq1_tehsil.csv"), encoding="utf-8-sig")
pv_mesgul.to_csv(os.path.join(CIXIS, "tapsiriq1_mesgulluq.csv"), encoding="utf-8-sig")

# ---------------------------------------------------------------- Tapşırıq 2
orta_gelir = df["aylıq_gəlir_AZN"].mean()                                   # AVERAGE
sert = (df["yaş"] < YAS_HEDDI) & (df["aylıq_gəlir_AZN"] < orta_gelir)        # AND
df["risk_qrupu"] = np.where(sert, "Yüksək risk", "Aşağı risk")              # IF

risk = pd.DataFrame(index=["Yüksək risk", "Aşağı risk"])
risk["Müraciət sayı"] = [(df["risk_qrupu"] == q).sum() for q in risk.index]
risk["Faktiki defolt (COUNTIFS)"] = [((df["risk_qrupu"] == q) & (df["defolt"] == 1)).sum()  # COUNTIFS
                                     for q in risk.index]
risk["Defolt nisbəti"] = risk["Faktiki defolt (COUNTIFS)"] / risk["Müraciət sayı"]
print(f"\nTAPŞIRIQ 2 — Orta aylıq gəlir: {orta_gelir:.2f} AZN\n", risk.to_string(formatters={"Defolt nisbəti": faiz}))
risk.to_csv(os.path.join(CIXIS, "tapsiriq2_risk_qruplari.csv"), encoding="utf-8-sig")

# ---------------------------------------------------------------- HTML hesabat
q1 = sutun_qrafik(pv_tehsil["Defolt nisbəti"].drop("Cəmi"), "Təhsil üzrə defolt nisbəti")
q2 = sutun_qrafik(pv_mesgul["Defolt nisbəti"].drop("Cəmi"), "Məşğulluq növü üzrə defolt nisbəti")
q3 = sutun_qrafik(risk["Defolt nisbəti"], "Risk qrupları üzrə faktiki defolt nisbəti")

html = f"""<!DOCTYPE html>
<html lang="az"><head><meta charset="utf-8">
<title>Sərbəst iş 10 – Kredit riskinin skorinqi</title>
<style>
 body {{ font-family: Arial, sans-serif; max-width: 900px; margin: 30px auto; padding: 0 15px; color: #222; }}
 h1, h2 {{ color: #1F4E79; }}
 .cedvel {{ border-collapse: collapse; margin: 10px 0 20px; }}
 .cedvel th, .cedvel td {{ border: 1px solid #ccc; padding: 6px 12px; text-align: right; }}
 .cedvel th {{ background: #1F4E79; color: white; }}
 .cedvel tbody th {{ background: #f2f2f2; color: #222; text-align: left; }}
 img {{ max-width: 100%; }}
 code {{ background: #f2f2f2; padding: 2px 5px; }}
</style></head><body>
<h1>Sərbəst iş 10. Kredit riskinin skorinqi</h1>
<p>Tələbə: Əlikamran Rzayev, qrup 526 · Müəllim: prof. Əli Vəliyev</p>
<p>Müraciət sayı: <b>{len(df)}</b> · Defolt sayı: <b>{df['defolt'].sum()}</b> ·
   Ümumi defolt nisbəti: <b>{faiz(df['defolt'].mean())}</b></p>

<h2>Tapşırıq 1. Təhsil və məşğulluq növü üzrə pivot cədvəl</h2>
<h3>Təhsil üzrə</h3>
{html_cedvel(pv_tehsil)}
<img src="data:image/png;base64,{q1}">
<h3>Məşğulluq növü üzrə</h3>
{html_cedvel(pv_mesgul)}
<img src="data:image/png;base64,{q2}">

<h2>Tapşırıq 2. IF + AND risk qaydası və COUNTIFS</h2>
<p>Qayda: <code>yaş &lt; {YAS_HEDDI} VƏ aylıq gəlir &lt; orta gəlir</code> → “Yüksək risk”, əks halda “Aşağı risk”.<br>
   Orta aylıq gəlir (AVERAGE): <b>{orta_gelir:.2f} AZN</b></p>
{html_cedvel(risk)}
<img src="data:image/png;base64,{q3}">
</body></html>"""

with open(os.path.join(CIXIS, "hesabat.html"), "w", encoding="utf-8") as f:
    f.write(html)
print(f"\nHazırdır: {os.path.join(CIXIS, 'hesabat.html')}")
