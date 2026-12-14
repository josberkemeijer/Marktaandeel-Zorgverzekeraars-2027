# =========================================================
# IMPORT-BLOK
# =========================================================
import json
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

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
    .voorbeeld-box {
        background-color: #ecfdf5;
        border-left: 4px solid #10b981;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.88rem;
        color: #065f46;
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


def voorbeeld(tekst: str) -> None:
    st.markdown(f'<div class="voorbeeld-box">{tekst}</div>', unsafe_allow_html=True)


# =========================================================
# 1. Titel + korte handleiding
# =========================================================
st.title("🏥 Zorgverzekeraars Marktaandeel Model 2027")

st.markdown("""
<div style="background:#f0f9ff; border:1px solid #bae6fd; border-radius:10px;
            padding:14px 18px; margin-bottom:14px; font-size:0.95rem; color:#0c4a6e;">
<b>Zo gebruik je de app</b><br>
1. Stel links de <b>scenario's</b> in (overstappercentage, prijsgevoeligheid, service-belang).<br>
2. Bekijk bovenaan de <b>KPI's</b> en kies een tab voor grafieken, mutaties of detail.<br>
3. Pas eventueel de <b>2027-premies</b> aan in de inklapbare tabel.<br>
4. Download de uitkomsten als <b>PDF of Excel</b> onderaan de pagina.<br>
<span style="color:#475569;">Het model is indicatief: het toont <i>richtingen</i>, geen exacte voorspellingen.</span>
</div>
""", unsafe_allow_html=True)


# =========================================================
# 2. Basisdataset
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
# 3. Zijbalk — met duidelijke uitleg per slider
# =========================================================
st.sidebar.header("🎛️ Simulatie-instellingen")

overstap_pct = st.sidebar.slider(
    "Overstappercentage (% van markt)",
    min_value=3.0, max_value=16.0, value=8.4, step=0.2,
    format="%.1f%%",
    help="Percentage van ALLE verzekerden in Nederland dat in 2027 van verzekeraar wisselt. "
         "In 2026 was dit 6,4%. Dit is de basis-overstapkans voor iedere verzekeraar.",
)

prijsgevoeligheid = st.sidebar.slider(
    "Prijsgevoeligheid overstappers (β)",
    min_value=0.02, max_value=0.35, value=0.14, step=0.01,
    format="%.2f",
    help="Hoe sterk overstappers reageren op een prijsverschil. "
         "Hoger = overstappers kiezen vaker de goedkoopste. "
         "Bij β=0,14 weegt €1 premieverschil ongeveer als 0,14 utility-punt.",
)

gewicht_budget = st.sidebar.slider(
    "Focus op budgetpolis vs. hoofdpolis (%)",
    min_value=0, max_value=100, value=45, step=5,
    format="%d%%",
    help="0% = overstappers vergelijken alleen de hoofdpolis; "
         "100% = alleen de budgetpolis. De effectieve premie is een gewogen gemiddelde.",
) / 100.0

schrik_effect_pct = st.sidebar.slider(
    "Schrik-effect bij premiestijging (%)",
    min_value=0, max_value=20, value=6, step=1,
    format="%d%%",
    help="Extra overstapkans bovenop de basis, alleen voor verzekeraars die MÉÉR dan "
         "het marktgemiddelde stijgen. De waarde is een percentage van de verzekerden "
         "van die verzekeraar, per €10/maand dat de stijging boven het marktgemiddelde ligt. "
         "Zie het voorbeeld onderaan de pagina.",
)
schrik_effect = schrik_effect_pct / 100.0

gewicht_service_pct = st.sidebar.slider(
    "Belang van merkkracht & service (%)",
    min_value=0, max_value=100, value=37, step=1,
    format="%d%%",
    help="Hoeveel gewicht overstappers geven aan service-score ten opzichte van prijs. "
         "0% = alleen prijs telt. 100% = service weegt even zwaar als een prijsverschil "
         "van ongeveer €7/maand. (Intern: γ = percentage/100 × 1,5.)",
)
gewicht_service = (gewicht_service_pct / 100.0) * 1.5

st.sidebar.markdown("---")
st.sidebar.subheader("🏢 Structurele marktmutaties")

fusie_vgz_onvz = st.sidebar.checkbox(
    "ONVZ gaat per 1-1-2027 op in VGZ", value=True,
    help="VGZ neemt portefeuille en risicodragerschap van ONVZ over. "
         "Bij aanzetten worden de 2026-cijfers van ONVZ bij VGZ opgeteld, "
         "zodat de vergelijking zuiver is.",
)
onvz_churn_extra = st.sidebar.slider(
    "Extra overstapkans oud-ONVZ klanten (%)",
    min_value=0, max_value=40, value=12, step=1,
    format="%d%%",
    disabled=not fusie_vgz_onvz,
    help="Percentage van de ONVZ-deelportefeuille (binnen VGZ) dat door de overgang "
         "naar VGZ besluit over te stappen. Dit is eenmalig, bovenop de normale overstapkans.",
)
bevolkingsgroei_pct = st.sidebar.slider(
    "Groei aantal verzekerden 2027 (%)",
    min_value=-0.5, max_value=2.0, value=0.5, step=0.1,
    format="%.1f%%",
    help="Nieuwe aanwas door 18-jarigen en immigratie, als percentage van de markt 2026.",
)


# =========================================================
# 4. Hergroepering ONVZ -> VGZ
# =========================================================
def hergroepeer_onvz(df: pd.DataFrame, fusie: bool):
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
# 5b. Live-uitleg schrik-effect met het werkelijke marktgemiddelde
# =========================================================
_eff_2026 = gewicht_budget * df["Budget_2026"] + (1 - gewicht_budget) * df["Hoofd_2026"]
_eff_2027 = gewicht_budget * df["Budget_2027"] + (1 - gewicht_budget) * df["Hoofd_2027"]
_stijging = _eff_2027 - _eff_2026
_gem_stijging = float(np.average(_stijging, weights=df["Verzekerden_2026"]))
_max_stijging = float(_stijging.max())
_max_naam = str(df.loc[_stijging.idxmax(), "Concern"])
_extra_boven_gem = max(0.0, _max_stijging - _gem_stijging)
_extra_kans_pct = min(schrik_effect_pct * (_extra_boven_gem / 10.0), 45.0 - overstap_pct)

voorbeeld(
    f"💡 <b>Zo werkt het schrik-effect (nu {schrik_effect_pct}%):</b> "
    f"de markt stijgt gemiddeld <b>€{_gem_stijging:.2f}/maand</b>. "
    f"De sterkste stijger is <b>{_max_naam}</b> met "
    f"<b>€{_max_stijging:.2f}/maand</b> (dus €{_extra_boven_gem:.2f} boven het gemiddelde). "
    f"Elke €10/maand boven het gemiddelde geeft {schrik_effect_pct}% extra overstapkans; "
    f"voor {_max_naam} is dat {schrik_effect_pct}% × ({_extra_boven_gem:.1f}/10) = "
    f"<b>{_extra_kans_pct:.1f}%</b> extra bovenop de basis van {overstap_pct:.1f}%. "
    f"Totaal: <b>{overstap_pct + _extra_kans_pct:.1f}%</b> van de verzekerden van "
    f"{_max_naam} stapt over."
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
        "Vergelijk het marktaandeel van 2026 (grijs) met de prognose voor 2027 (blauw)."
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
    uitleg("Netto-mutatie = verzekerden 2027 minus verzekerden 2026. Groen = groei, rood = krimp.")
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
        x=["Verzekerden 2026", "Basis-overstap", "Extra ONVZ-overstap",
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
# 9. EXPORT — volledig in de browser
# =========================================================
st.markdown("---")
st.subheader("📄 Exporteer resultaten")
uitleg(
    "Beide exports worden **in je browser** gegenereerd. Je hoeft niets te installeren. "
    "De PDF bevat de samenvatting en de detailtabel; de Excel bevat alle kolommen "
    "en de scenario-parameters."
)

tabel_export = resultaat[[
    "Concern", "Verzekerden_2026", "Verzekerden_2027",
    "Marktaandeel_2026", "Marktaandeel_2027", "Verschil_Procentpunt",
    "Netto_Mutatie", "Eff_Premie_2026", "Eff_Premie_2027", "Premie_Stijging",
]].copy()

tabel_export["Marktaandeel_2026"] = tabel_export["Marktaandeel_2026"].round(2)
tabel_export["Marktaandeel_2027"] = tabel_export["Marktaandeel_2027"].round(2)
tabel_export["Verschil_Procentpunt"] = tabel_export["Verschil_Procentpunt"].round(2)
tabel_export["Eff_Premie_2026"] = tabel_export["Eff_Premie_2026"].round(2)
tabel_export["Eff_Premie_2027"] = tabel_export["Eff_Premie_2027"].round(2)
tabel_export["Premie_Stijging"] = tabel_export["Premie_Stijging"].round(2)

export_data = {
    "generated_at": datetime.now().strftime("%d-%m-%Y %H:%M"),
    "params": {
        "overstap_pct": overstap_pct,
        "prijsgevoeligheid": prijsgevoeligheid,
        "gewicht_budget_pct": round(gewicht_budget * 100),
        "schrik_effect_pct": schrik_effect_pct,
        "gewicht_service_pct": gewicht_service_pct
