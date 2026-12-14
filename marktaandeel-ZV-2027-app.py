# =========================================================
# IMPORT-BLOK — moet ALTIJD bovenaan staan
# =========================================================
import io
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Optionele PDF-imports (met fallback)
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Image as RLImage,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False

try:
    import kaleido  # noqa: F401
    KALEIDO_OK = True
except ImportError:
    KALEIDO_OK = False


# =========================================================
# 0. Pagina-configuratie
# =========================================================
st.set_page_config(
    page_title="Zorgverzekeraars Marktaandeel Model 2027",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border: 1px solid #bae6fd;
        border-radius: 12px;
        padding: 14px 18px;
    }
    div[data-testid="stMetricLabel"] p { font-size: 0.85rem; color: #0369a1; }
    div[data-testid="stMetricValue"] { color: #0c4a6e; }
    .uitleg-box {
        background-color: #f8fafc;
        border-left: 4px solid #0ea5e9;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.92rem;
        color: #334155;
        margin-bottom: 12px;
    }
    .fusie-box {
        background-color: #fef3c7;
        border-left: 4px solid #f59e0b;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.92rem;
        color: #78350f;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# Helpers
# =========================================================
def nl_int(x) -> str:
    return f"{int(round(x)):,}".replace(",", ".")


def uitleg(tekst: str) -> None:
    st.markdown(f'<div class="uitleg-box">{tekst}</div>', unsafe_allow_html=True)


def fusie_melding(tekst: str) -> None:
    st.markdown(f'<div class="fusie-box">{tekst}</div>', unsafe_allow_html=True)


def _hex(code: str):
    return colors.HexColor(code)


# =========================================================
# 1. Titel
# =========================================================
st.title("🏥 Zorgverzekeraars Marktaandeel Model 2027")
st.markdown(
    "Simuleer de verschuiving van marktaandelen in **2027** op basis van de verdeling in 2026, "
    "de nieuwe premiestelling en het keuzegedrag van Nederlandse consumenten. "
    "Gebruik de schuifbalken links om scenario's te verkennen."
)


# =========================================================
# 2. Basisdataset (ONVZ apart; hergroepering volgt later)
# =========================================================
@st.cache_data
def get_base_data() -> pd.DataFrame:
    data = [
        ("Achmea",           5_030_588, 149.25, 159.45, 154.75, 164.95, 8.1),
        ("VGZ",              4_202_599, 148.90, 154.25, 165.40, 170.75, 7.8),
        ("CZ",               3_958_032, 142.45, 160.15, 164.45, 177.25, 8.0),
        ("Menzis",           1_900_695, 141.90, 156.50, 148.40, 165.75, 7.4),
        ("DSW",                787_035, 158.50, 158.50, 173.25, 173.25, 8.7),
        ("a.s.r.",             704_823, 149.50, 158.75, 164.50, 172.50, 7.9),
        ("Zorg en Zekerheid",  507_310, 154.95, 160.95, 169.95, 174.50, 8.2),
        ("ONVZ",               394_096, 153.50, 158.95, 167.40, 170.75, 8.4),
        ("Salland",            184_572, 156.90, 156.90, 171.45, 171.45, 8.1),
        ("Eucare",             148_565, 152.90, 166.50, 168.60, 182.90, 7.3),
    ]
    cols = ["Concern", "Verzekerden_2026", "Budget_2026", "Hoofd_2026",
            "Budget_2027", "Hoofd_2027", "Service_Score"]
    return pd.DataFrame(data, columns=cols)


df_ruw = get_base_data()


# =========================================================
# 3. Zijbalk
# =========================================================
st.sidebar.header("🎛️ Simulatie-instellingen")

overstap_pct = st.sidebar.slider(
    "Overstappercentage (% van markt)", 3.0, 16.0, 8.4, 0.2,
    help="In 2026 stapte 6,4% over; bij grote premieverschillen in 2027 ligt dit rond 8,4%.",
)
prijsgevoeligheid = st.sidebar.slider(
    "Prijsgevoeligheid overstappers (β)", 0.02, 0.35, 0.14, 0.01,
    help="Hoger = overstappers trekken sterker naar de laagste premie.",
)
gewicht_budget = st.sidebar.slider(
    "Focus op budgetpolis vs. hoofdpolis (%)", 0, 100, 45, 5,
    help="0% = alleen hoofdpolis; 100% = alleen budgetpolis.",
) / 100.0
schrik_effect = st.sidebar.slider(
    "Schrik-effect premiestijging", 0.0, 0.20, 0.06, 0.01,
    help="Extra uitstroom bij forse premiestijging t.o.v. 2026.",
)
gewicht_service = st.sidebar.slider(
    "Belang van merkkracht & service", 0.0, 1.5, 0.55, 0.05,
    help="Dempt de trek naar goedkope online prijsvechters.",
)

st.sidebar.markdown("---")
st.sidebar.subheader("🏢 Structurele marktmutaties")

fusie_vgz_onvz = st.sidebar.checkbox(
    "ONVZ gaat per 1-1-2027 op in VGZ", value=True,
    help="VGZ neemt portefeuille en risicodragerschap van ONVZ over. "
         "Bij aanzetten worden de 2026-cijfers van ONVZ bij VGZ opgeteld, "
         "zodat de vergelijking zuiver is.",
)
onvz_churn_extra = st.sidebar.slider(
    "Extra uitstroom oud-ONVZ klanten (%)", 0.0, 40.0, 12.0, 1.0,
    disabled=not fusie_vgz_onvz,
    help="Percentage van de ONVZ-deelportefeuille (binnen VGZ) dat door de overgang overstapt.",
)
bevolkingsgroei_pct = st.sidebar.slider(
    "Groei aantal verzekerden 2027 (%)", -0.5, 2.0, 0.5, 0.1,
)


# =========================================================
# 4. Hergroepering ONVZ -> VGZ (indien fusie actief)
# =========================================================
def hergroepeer_onvz(df: pd.DataFrame, fusie: bool):
    """Voeg ONVZ toe aan VGZ en verwijder ONVZ als aparte rij."""
    if not fusie:
        return df.copy(), 0.0

    df = df.copy()
    onvz = df[df["Concern"] == "ONVZ"]
    if onvz.empty:
        return df, 0.0

    onvz_klanten = float(onvz["Verzekerden_2026"].iloc[0])
    vgz_idx = df.index[df["Concern"] == "VGZ"][0]
    onvz_idx = onvz.index[0]
    vgz_klanten = float(df.at[vgz_idx, "Verzekerden_2026"])
    totaal = vgz_klanten + onvz_klanten

    for kolom in ["Budget_2026", "Hoofd_2026", "Budget_2027", "Hoofd_2027", "Service_Score"]:
        df.at[vgz_idx, kolom] = (
            df.at[vgz_idx, kolom] * vgz_klanten + df.at[onvz_idx, kolom] * onvz_klanten
        ) / totaal

    df.at[vgz_idx, "Verzekerden_2026"] = int(totaal)
    df = df.drop(index=onvz_idx).reset_index(drop=True)
    return df, onvz_klanten


df_gehergroepeerd, onvz_deelportefeuille = hergroepeer_onvz(df_ruw, fusie_vgz_onvz)
df_gehergroepeerd["Marktaandeel_2026"] = (
    df_gehergroepeerd["Verzekerden_2026"]
    / df_gehergroepeerd["Verzekerden_2026"].sum() * 100
)

if fusie_vgz_onvz:
    fusie_melding(
        f"🔗 **ONVZ is per 1-1-2027 opgegaan in VGZ.** Voor een zuivere vergelijking zijn de "
        f"2026-cijfers van ONVZ ({nl_int(onvz_deelportefeuille)} verzekerden) bij VGZ opgeteld. "
        f"ONVZ verschijnt daarom niet meer als aparte speler. De slider 'Extra uitstroom "
        f"oud-ONVZ klanten' werkt nog steeds op de ONVZ-deelportefeuille binnen VGZ."
    )


# =========================================================
# 5. Premie-editor
# =========================================================
with st.expander("💶 Pas eventueel de 2027-maandpremies handmatig aan", expanded=False):
    uitleg(
        "Dubbelklik in een cel om een 'what-if' premiewijziging door te voeren. "
        "Bij een actieve fusie zijn de VGZ-premies al gewogen gemiddelden van VGZ en ONVZ."
    )
    edited_df = st.data_editor(
        df_gehergroepeerd[["Concern", "Budget_2026", "Hoofd_2026",
                           "Budget_2027", "Hoofd_2027", "Service_Score"]],
        use_container_width=True,
        hide_index=True,
        disabled=["Concern", "Budget_2026", "Hoofd_2026"],
        key="premie_editor",
        column_config={
            "Budget_2026": st.column_config.NumberColumn("Budget 2026 (€)", format="€ %.2f"),
            "Hoofd_2026": st.column_config.NumberColumn("Hoofd 2026 (€)", format="€ %.2f"),
            "Budget_2027": st.column_config.NumberColumn("Budget 2027 (€)", format="€ %.2f"),
            "Hoofd_2027": st.column_config.NumberColumn("Hoofd 2027 (€)", format="€ %.2f"),
            "Service_Score": st.column_config.NumberColumn("Service (1-10)", format="%.1f"),
        },
    )

df = df_gehergroepeerd[["Concern", "Verzekerden_2026", "Marktaandeel_2026"]].merge(
    edited_df, on="Concern", how="left"
)


# =========================================================
# 6. Simulatie
# =========================================================
@st.cache_data(show_spinner=False)
def run_simulation(
    data_hash: str,
    overstap_pct: float,
    prijsgevoeligheid: float,
    gewicht_budget: float,
    schrik_effect: float,
    gewicht_service: float,
    onvz_churn_extra: float,
    bevolkingsgroei_pct: float,
    onvz_deelportefeuille: float,
    _data: pd.DataFrame,
) -> pd.DataFrame:
    sim = _data.copy()

    sim["Eff_Premie_2026"] = (
        gewicht_budget * sim["Budget_2026"] + (1 - gewicht_budget) * sim["Hoofd_2026"]
    )
    sim["Eff_Premie_2027"] = (
        gewicht_budget * sim["Budget_2027"] + (1 - gewicht_budget) * sim["Hoofd_2027"]
    )
    sim["Premie_Stijging"] = sim["Eff_Premie_2027"] - sim["Eff_Premie_2026"]

    sim["Start_2027"] = sim["Verzekerden_2026"].astype(float)

    extra_onvz_uitstroom = 0.0
    if onvz_deelportefeuille > 0:
        vgz_mask = sim["Concern"] == "VGZ"
        if vgz_mask.any():
            extra_onvz_uitstroom = onvz_deelportefeuille * (onvz_churn_extra / 100.0)
            sim.loc[vgz_mask, "Start_2027"] -= extra_onvz_uitstroom

    gem_stijging = np.average(sim["Premie_Stijging"], weights=sim["Verzekerden_2026"])
    relatieve_schok = np.maximum(0, sim["Premie_Stijging"] - gem_stijging)
    individuele_churn = (overstap_pct / 100.0) + (schrik_effect * (relatieve_schok / 10.0))
    individuele_churn = np.clip(individuele_churn, 0.01, 0.45)

    uitstroom = sim["Start_2027"] * individuele_churn
    blijvers = sim["Start_2027"] - uitstroom

    totaal_2026 = sim["Verzekerden_2026"].sum()
    nieuwe_aanwas = totaal_2026 * (bevolkingsgroei_pct / 100.0)
    totale_markt_pool = uitstroom.sum() + extra_onvz_uitstroom + nieuwe_aanwas

    bekendheid = np.log(np.maximum(sim["Verzekerden_2026"], 150_000)) * 0.25
    utility = (
        -prijsgevoeligheid * sim["Eff_Premie_2027"]
        + gewicht_service * sim["Service_Score"]
        + bekendheid
    )
    exp_u = np.exp(utility - utility.max())
    keuzekans = exp_u / exp_u.sum()
    instroom = totale_markt_pool * keuzekans

    sim["Verzekerden_2027"] = np.round(blijvers + instroom).astype(int)
    sim["Netto_Mutatie"] = sim["Verzekerden_2027"] - sim["Verzekerden_2026"]
    sim["Marktaandeel_2027"] = sim["Verzekerden_2027"] / sim["Verzekerden_2027"].sum() * 100
    sim["Verschil_Procentpunt"] = sim["Marktaandeel_2027"] - sim["Marktaandeel_2026"]

    return sim.sort_values(by="Verzekerden_2027", ascending=False).reset_index(drop=True)


data_hash = pd.util.hash_pandas_object(df, index=True).sum().astype(str)

resultaat = run_simulation(
    data_hash=data_hash,
    overstap_pct=overstap_pct,
    prijsgevoeligheid=prijsgevoeligheid,
    gewicht_budget=gewicht_budget,
    schrik_effect=schrik_effect,
    gewicht_service=gewicht_service,
    onvz_churn_extra=onvz_churn_extra,
    bevolkingsgroei_pct=bevolkingsgroei_pct,
    onvz_deelportefeuille=onvz_deelportefeuille,
    _data=df,
)

if not np.isclose(resultaat["Marktaandeel_2027"].sum(), 100.0, atol=0.05):
    st.warning(f"⚠️ Interne check: som marktaandelen = {resultaat['Marktaandeel_2027'].sum():.2f}%.")


# =========================================================
# 7. KPI-kaarten
# =========================================================
grootste_winnaar = resultaat.loc[resultaat["Netto_Mutatie"].idxmax()]
grootste_verliezer = resultaat.loc[resultaat["Netto_Mutatie"].idxmin()]
totaal_overstappers = int(resultaat["Verzekerden_2026"].sum() * (overstap_pct / 100))

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("👥 Totaal verzekerden 2027", nl_int(resultaat["Verzekerden_2027"].sum()),
            f"{bevolkingsgroei_pct:+.1f}%")
kpi2.metric("🔀 Overstappers (schatting)", f"~{nl_int(totaal_overstappers)}",
            f"{overstap_pct:.1f}% van markt")
kpi3.metric(f"🏆 Grootste groeier: {grootste_winnaar['Concern']}",
            f"{grootste_winnaar['Marktaandeel_2027']:.1f}%",
            f"+{nl_int(grootste_winnaar['Netto_Mutatie'])} "
            f"({grootste_winnaar['Verschil_Procentpunt']:+.2f}%-pt)")
kpi4.metric(f"📉 Grootste daler: {grootste_verliezer['Concern']}",
            f"{grootste_verliezer['Marktaandeel_2027']:.1f}%",
            f"{nl_int(grootste_verliezer['Netto_Mutatie'])} "
            f"({grootste_verliezer['Verschil_Procentpunt']:+.2f}%-pt)")

st.markdown("---")


# =========================================================
# 8. Tabs
# =========================================================
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Marktaandelen", "🔀 Mutaties", "📋 Detailtabel", "📈 Gevoeligheid"]
)

with tab1:
    uitleg(
        "Vergelijk het marktaandeel van 2026 (grijs) met de prognose voor 2027 (blauw). "
        "Een groter verschil betekent een sterke verschuiving door premiestijgingen en keuzegedrag."
        + (" ONVZ is in beide jaren bij VGZ inbegrepen." if fusie_vgz_onvz else "")
    )
    fig_share = go.Figure()
    fig_share.add_trace(go.Bar(
        x=resultaat["Concern"], y=resultaat["Marktaandeel_2026"],
        name="2026 (Werkelijk)", marker_color="#94a3b8",
        hovertemplate="%{x}<br>2026: %{y:.2f}%<extra></extra>",
    ))
    fig_share.add_trace(go.Bar(
        x=resultaat["Concern"], y=resultaat["Marktaandeel_2027"],
        name="2027 (Prognose)", marker_color="#0ea5e9",
        hovertemplate="%{x}<br>2027: %{y:.2f}%<extra></extra>",
    ))
    fig_share.update_layout(
        barmode="group", yaxis_title="Marktaandeel (%)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=10, r=10, t=30, b=10), height=440,
    )
    st.plotly_chart(fig_share, use_container_width=True)

    st.subheader("Verschuiving in procentpunten")
    gesorteerd_pp = resultaat.sort_values("Verschil_Procentpunt")
    kleuren = ["#dc2626" if v < 0 else "#16a34a" for v in gesorteerd_pp["Verschil_Procentpunt"]]
    fig_pp = go.Figure(go.Bar(
        x=gesorteerd_pp["Verschil_Procentpunt"], y=gesorteerd_pp["Concern"],
        orientation="h", marker_color=kleuren,
        text=[f"{v:+.2f}%-pt" for v in gesorteerd_pp["Verschil_Procentpunt"]],
        textposition="outside",
        hovertemplate="%{y}<br>%{x:+.2f} procentpunt<extra></extra>",
    ))
    fig_pp.update_layout(xaxis_title="Verschil marktaandeel (procentpunt)",
                         margin=dict(l=10, r=10, t=20, b=10), height=400)
    st.plotly_chart(fig_pp, use_container_width=True)

with tab2:
    uitleg(
        "Netto-mutatie = verzekerden 2027 minus verzekerden 2026. "
        "Groen = groei, rood = krimp."
    )
    gesorteerd = resultaat.sort_values("Netto_Mutatie")
    kleuren = ["#dc2626" if v < 0 else "#16a34a" for v in gesorteerd["Netto_Mutatie"]]
    fig_mut = go.Figure(go.Bar(
        x=gesorteerd["Netto_Mutatie"], y=gesorteerd["Concern"],
        orientation="h", marker_color=kleuren,
        text=[nl_int(v) for v in gesorteerd["Netto_Mutatie"]],
        textposition="outside",
        hovertemplate="%{y}<br>%{x:+,.0f} verzekerden<extra></extra>",
    ))
    fig_mut.update_layout(xaxis_title="Netto mutatie (aantal verzekerden)",
                          margin=dict(l=10, r=10, t=20, b=10), height=440)
    st.plotly_chart(fig_mut, use_container_width=True)

    st.subheader("Opbouw van de markt: 2026 → 2027")
    fig_wf = go.Figure(go.Waterfall(
        name="Marktomvang", orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Verzekerden 2026", "Basis-uitstroom", "Extra ONVZ-churn",
           "Nieuwe aanwas", "Verzekerden 2027"],
        y=[
            resultaat["Verzekerden_2026"].sum(),
            -int(resultaat["Verzekerden_2026"].sum() * overstap_pct / 100),
            -int(onvz_deelportefeuille * onvz_churn_extra / 100) if fusie_vgz_onvz else 0,
            int(resultaat["Verzekerden_2026"].sum() * bevolkingsgroei_pct / 100),
            resultaat["Verzekerden_2027"].sum(),
        ],
        connector={"line": {"color": "#94a3b8"}},
        decreasing={"marker": {"color": "#dc2626"}},
        increasing={"marker": {"color": "#16a34a"}},
        totals={"marker": {"color": "#0ea5e9"}},
    ))
    fig_wf.update_layout(yaxis_title="Aantal verzekerden",
                         margin=dict(l=10, r=10, t=20, b=10), height=380, showlegend=False)
    st.plotly_chart(fig_wf, use_container_width=True)

with tab3:
    uitleg(
        "Volledig overzicht per zorgverzekeraar. De effectieve premie is het gewogen gemiddelde "
        "van budget- en hoofdpolis op basis van de slider 'Focus op budgetpolis'."
        + (" ONVZ is opgegaan in VGZ; de VGZ-premies zijn gewogen gemiddelden."
           if fusie_vgz_onvz else "")
    )
    tabel = resultaat[[
        "Concern", "Verzekerden_2026", "Verzekerden_2027",
        "Marktaandeel_2026", "Marktaandeel_2027", "Verschil_Procentpunt",
        "Netto_Mutatie", "Eff_Premie_2026", "Eff_Premie_2027", "Premie_Stijging",
    ]].copy()
    st.dataframe(
        tabel.style.format({
            "Verzekerden_2026": "{:,.0f}", "Verzekerden_2027": "{:,.0f}",
            "Marktaandeel_2026": "{:.2f}%", "Marktaandeel_2027": "{:.2f}%",
            "Verschil_Procentpunt": "{:+.2f}%-pt", "Netto_Mutatie": "{:+,.0f}",
            "Eff_Premie_2026": "€ {:.2f}", "Eff_Premie_2027": "€ {:.2f}",
            "Premie_Stijging": "€ {:+.2f}",
        }),
        use_container_width=True, hide_index=True, height=420,
    )
    csv_buffer = io.StringIO()
    tabel.to_csv(csv_buffer, index=False, sep=";", decimal=",")
    st.download_button("⬇️ Download resultaten als CSV",
                       data=csv_buffer.getvalue().encode("utf-8"),
                       file_name="marktaandeel_2027.csv", mime="text/csv")

with tab4:
    uitleg(
        "Deze analyse laat zien hoe het marktaandeel van de grootste speler verandert "
        "wanneer overstappers gevoeliger worden voor prijs (β)."
    )
    betas = np.linspace(0.02, 0.35, 15)
    records = []
    for b in betas:
        r = run_simulation(
            data_hash=data_hash, overstap_pct=overstap_pct, prijsgevoeligheid=float(b),
            gewicht_budget=gewicht_budget, schrik_effect=schrik_effect,
            gewicht_service=gewicht_service, onvz_churn_extra=onvz_churn_extra,
            bevolkingsgroei_pct=bevolkingsgroei_pct,
            onvz_deelportefeuille=onvz_deelportefeuille, _data=df,
        )
        top = r.iloc[0]
        records.append({"Beta": float(b), "Grootste": top["Concern"],
                        "Marktaandeel": top["Marktaandeel_2027"]})
    gevoeligheid_df = pd.DataFrame(records)

    fig_sens = go.Figure()
    kleuren_lijn = ["#0ea5e9", "#16a34a", "#f59e0b", "#dc2626", "#8b5cf6"]
    for i, concern in enumerate(gevoeligheid_df["Grootste"].unique()):
        subset = gevoeligheid_df[gevoeligheid_df["Grootste"] == concern]
        fig_sens.add_trace(go.Scatter(
            x=subset["Beta"], y=subset["Marktaandeel"],
            mode="lines+markers", name=concern,
            line=dict(width=3, color=kleuren_lijn[i % len(kleuren_lijn)]),
            marker=dict(size=8),
            hovertemplate=f"{concern}<br>β=%{{x:.2f}}<br>Marktaandeel: %{{y:.2f}}%<extra></extra>",
        ))
    fig_sens.add_vline(x=prijsgevoeligheid, line_dash="dash", line_color="#64748b",
                       annotation_text=f"Huidige β = {prijsgevoeligheid:.2f}",
                       annotation_position="top")
    fig_sens.update_layout(
        xaxis_title="Prijsgevoeligheid β", yaxis_title="Marktaandeel grootste concern (%)",
        height=420, margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_sens, use_container_width=True)


# =========================================================
# 9. PDF-export
# =========================================================
st.markdown("---")
st.subheader("📄 Exporteer resultaten")

col_pdf, col_info = st.columns([1, 2])


def build_pdf(resultaat, fig_share, fig_mut, params,
              grootste_winnaar, grootste_verliezer, fusie_tekst) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title="Zorgverzekeraars Marktaandeel Model 2027",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Kop", fontSize=20, leading=24,
                              textColor=_hex("#0c4a6e"), spaceAfter=8))
    styles.add(ParagraphStyle(name="Sub", fontSize=12, leading=15,
                              textColor=_hex("#0369a1"), spaceAfter=6))
    styles.add(ParagraphStyle(name="Klein", fontSize=9, leading=12,
                              textColor=_hex("#334155")))
    styles.add(ParagraphStyle(name="Fusie", fontSize=9, leading=12,
                              textColor=_hex("#78350f"),
                              backColor=_hex("#fef3c7"),
                              borderPadding=6, spaceBefore=6, spaceAfter=6))

    story = []
    story.append(Paragraph("Zorgverzekeraars Marktaandeel Model 2027", styles["Kop"]))
    story.append(Paragraph(
        f"Rapport gegenereerd op {datetime.now().strftime('%d-%m-%Y %H:%M')}",
        styles["Klein"]))
    story.append(Spacer(1, 0.4 * cm))

    if fusie_tekst:
        story.append(Paragraph(fusie_tekst, styles["Fusie"]))
        story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Samenvatting", styles["Sub"]))
    kpi_data = [
        ["Totaal verzekerden 2027", nl_int(resultaat["Verzekerden_2027"].sum())],
        ["Overstappercentage", f"{params['overstap_pct']:.1f}%"],
        ["Grootste groeier",
         f"{grootste_winnaar['Concern']} "
         f"(+{nl_int(grootste_winnaar['Netto_Mutatie'])}, "
         f"{grootste_winnaar['Verschil_Procentpunt']:+.2f}%-pt)"],
        ["Grootste daler",
         f"{grootste_verliezer['Concern']} "
         f"({nl_int(grootste_verliezer['Netto_Mutatie'])}, "
         f"{grootste_verliezer['Verschil_Procentpunt']:+.2f}%-pt)"],
        ["Prijsgevoeligheid β", f"{params['prijsgevoeligheid']:.2f}"],
        ["Focus budgetpolis", f"{params['gewicht_budget'] * 100:.0f}%"],
        ["Fusie ONVZ → VGZ", "Ja" if params["fusie_vgz_onvz"] else "Nee"],
        ["Bevolkingsgroei", f"{params['bevolkingsgroei_pct']:+.1f}%"],
    ]
    t = Table(kpi_data, colWidths=[6 * cm, 10 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), _hex("#e0f2fe")),
        ("TEXTCOLOR", (0, 0), (0, -1), _hex("#0c4a6e")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, _hex("#bae6fd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))

    if KALEIDO_OK:
        story.append(Paragraph("Marktaandelen 2026 vs. 2027", styles["Sub"]))
        try:
            img = fig_share.to_image(format="png", width=900, height=500, scale=2)
            story.append(RLImage(io.BytesIO(img), width=17 * cm, height=9.4 * cm))
        except Exception as e:
            story.append(Paragraph(f"(Grafiek niet ingesloten: {e})", styles["Klein"]))
        story.append(Spacer(1, 0.4 * cm))

        story.append(Paragraph("Netto-mutatie verzekerden", styles["Sub"]))
        try:
            img = fig_mut.to_image(format="png", width=900, height=500, scale=2)
            story.append(RLImage(io.BytesIO(img), width=17 * cm, height=9.4 * cm))
        except Exception as e:
            story.append(Paragraph(f"(Grafiek niet ingesloten: {e})", styles["Klein"]))
        story.append(Spacer(1, 0.4 * cm))
    else:
        story.append(Paragraph(
            "Grafieken zijn niet ingesloten (kaleido niet geïnstalleerd).", styles["Klein"]))
        story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Detailoverzicht per concern", styles["Sub"]))
    rows = [["Concern", "Verz. 2026", "Verz. 2027", "Aand. 2026",
             "Aand. 2027", "Δ %-pt", "Netto mut."]]
    for _, r in resultaat.iterrows():
        rows.append([
            str(r["Concern"]), nl_int(r["Verzekerden_2026"]), nl_int(r["Verzekerden_2027"]),
            f"{r['Marktaandeel_2026']:.2f}%", f"{r['Marktaandeel_2027']:.2f}%",
            f"{r['Verschil_Procentpunt']:+.2f}", f"{r['Netto_Mutatie']:+,}",
        ])
    tabel_pdf = Table(
        rows,
        colWidths=[3.6 * cm, 2.2 * cm, 2.2 * cm, 2.0 * cm, 2.0 * cm, 1.6 * cm, 2.4 * cm],
        repeatRows=1,
    )
    tabel_pdf.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), _hex("#0ea5e9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, _hex("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _hex("#f1f5f9")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tabel_pdf)
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph(
        "Model: Multinomial Logit met gewogen effectieve premie, service-score en bekendheid. "
        "Resultaten zijn indicatief en geen beleggings- of verzekeringsadvies.",
        styles["Klein"]))

    doc.build(story)
    return buffer.getvalue()


with col_pdf:
    if not REPORTLAB_OK:
        st.warning("PDF-export niet beschikbaar: installeer `reportlab` "
                   "(`pip install reportlab`) en herstart de app.")
    else:
        fusie_tekst_pdf = ""
        if fusie_vgz_onvz:
            fusie_tekst_pdf = (
                f"ONVZ is per 1-1-2027 opgegaan in VGZ. Voor een zuivere vergelijking zijn de "
                f"2026-cijfers van ONVZ ({nl_int(onvz_deelportefeuille)} verzekerden) bij VGZ "
                f"opgeteld. ONVZ verschijnt daarom niet als aparte speler."
            )
        pdf_bytes = build_pdf(
            resultaat=resultaat, fig_share=fig_share, fig_mut=fig_mut,
            params={
                "overstap_pct": overstap_pct,
                "prijsgevoeligheid": prijsgevoeligheid,
                "gewicht_budget": gewicht_budget,
                "schrik_effect": schrik_effect,
                "gewicht_service": gewicht_service,
                "fusie_vgz_onvz": fusie_vgz_onvz,
                "bevolkingsgroei_pct": bevolkingsgroei_pct,
            },
            grootste_winnaar=grootste_winnaar,
            grootste_verliezer=grootste_verliezer,
            fusie_tekst=fusie_tekst_pdf,
        )
        st.download_button(
            label="⬇️ Download PDF-rapport",
            data=pdf_bytes,
            file_name=f"marktaandeel_2027_{datetime.now():%Y%m%d_%H%M}.pdf",
            mime="application/pdf",
        )

with col_info:
    st.caption("Het PDF-rapport bevat de KPI-samenvatting, de fusie-toelichting, "
               "de grafieken (indien `kaleido` is geïnstalleerd) en de volledige detailtabel.")


# =========================================================
# 10. Klikbare modeltoelichting
# =========================================================
st.markdown("---")

with st.popover("ℹ️ Over het model — klik voor toelichting"):
    st.markdown("""
### Hoe werkt het model?

Het model simuleert de verschuiving van marktaandelen tussen zorgverzekeraars in 2027
met een **Multinomial Logit (MNL)**-keuzemodel.

**Stap 1 — Effectieve premie**
Per verzekeraar wordt een gewogen gemiddelde premie berekend:
`Eff_Premie = gewicht_budget × Budgetpolis + (1 − gewicht_budget) × Hoofdpools`

**Stap 2 — Uitstroom (churn)**
Elke verzekeraar verliest een deel van zijn verzekerden:
- een **basis-uitstapkans** (de slider *Overstappercentage*),
- plus een **schrik-effect** bij een bovengemiddelde premiestijging,
- plus eventueel **extra uitstroom** van oud-ONVZ'ers bij de fusie.

**Stap 3 — Instroom via softmax**
De totale pool van overstappers + nieuwe aanwas wordt verdeeld op basis van
aantrekkelijkheid (utility):
`Utility = −β × Eff_Premie_2027 + γ × Service_Score + δ × log(omvang)`

**Stap 4 — Eindstand 2027**
`Verzekerden_2027 = blijvers + instroom`

### Belangrijke aannames en beperkingen
- **ONVZ is bij een actieve fusie in beide jaren bij VGZ opgeteld** — anders zou de
  vergelijking 2026 vs. 2027 vertekend zijn door de fusie in plaats van door gedrag.
- **MNL veronderstelt IIA** (onafhankelijkheid van irrelevante alternatieven).
- **Bekendheid = log(omvang)** is een proxy; regionale merken kunnen worden onderschat.
- **Eén vaste β voor alle overstappers** — segmentatie (prijsjagers vs. merklojaal) ontbreekt.
- **Geen dynamisch evenwicht**: verzekeraars reageren niet op verlies met nieuwe premies.
- **Churn is deels deterministisch**: lineaire optelling van effecten.

### Conclusie
Het model is **geschikt voor scenarioverkenning en communicatie**, niet voor precieze
voorspellingen. Leef de uitkomsten als **indicatief**.
""")

st.caption(
    "Model: Multinomial Logit met gewogen effectieve premie, service-score en bekendheid. "
    "Resultaten zijn indicatief en geen beleggings- of verzekeringsadvies."
)
