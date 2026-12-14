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
    page_title="Simulatiemodel Marktaandeel Zorgverzekeraars 2027",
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
st.title("🏥 Simulatiemodel Marktaandeel Zorgverzekeraars 2027")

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
# 3. Zijbalk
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
         "Zie de groene uitlegbox onder de KPI's.",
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

# =========================================================
# 7b. Live-uitleg schrik-effect — direct onder de KPI's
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
    st.plotly_chart(fig_share, use_container_width=True, key="tab_share")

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
    st.plotly_chart(fig_pp, use_container_width=True, key="tab_pp")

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
    st.plotly_chart(fig_mut, use_container_width=True, key="tab_mut")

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
    st.plotly_chart(fig_wf, use_container_width=True, key="tab_wf")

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
    st.plotly_chart(fig_sens, use_container_width=True, key="tab_sens")


# =========================================================
# 9. EXPORT — grafieken standaard zichtbaar, betrouwbaar in PDF
# =========================================================
st.markdown("---")
st.subheader("📄 Exporteer resultaten")
uitleg(
    "Beide exports worden **in je browser** gegenereerd. Je hoeft niets te installeren. "
    "De PDF bevat een voorpagina, KPI-overzicht, alle grafieken en de detailtabel. "
    "De Excel bevat alle kolommen en de scenario-parameters."
)

# =========================================================
# 9a. Grafieken standaard zichtbaar (voor html2canvas)
# =========================================================
st.markdown("### 📊 Grafieken")

fig_share_export = go.Figure()
fig_share_export.add_trace(go.Bar(
    x=resultaat["Concern"], y=resultaat["Marktaandeel_2026"],
    name="2026 (Werkelijk)", marker_color="#94a3b8",
))
fig_share_export.add_trace(go.Bar(
    x=resultaat["Concern"], y=resultaat["Marktaandeel_2027"],
    name="2027 (Prognose)", marker_color="#0ea5e9",
))
fig_share_export.update_layout(
    barmode="group", yaxis_title="Marktaandeel (%)",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=10, r=10, t=30, b=10), height=440,
)
st.plotly_chart(fig_share_export, use_container_width=True, key="exp_share")

gesorteerd_pp_exp = resultaat.sort_values("Verschil_Procentpunt")
kleuren_pp_exp = ["#dc2626" if v < 0 else "#16a34a" for v in gesorteerd_pp_exp["Verschil_Procentpunt"]]
fig_pp_export = go.Figure(go.Bar(
    x=gesorteerd_pp_exp["Verschil_Procentpunt"], y=gesorteerd_pp_exp["Concern"],
    orientation="h", marker_color=kleuren_pp_exp,
    text=[f"{v:+.2f}%-pt" for v in gesorteerd_pp_exp["Verschil_Procentpunt"]],
    textposition="outside",
))
fig_pp_export.update_layout(xaxis_title="Verschil marktaandeel (procentpunt)",
                            margin=dict(l=10, r=10, t=20, b=10), height=400)
st.plotly_chart(fig_pp_export, use_container_width=True, key="exp_pp")

gesorteerd_exp = resultaat.sort_values("Netto_Mutatie")
kleuren_exp = ["#dc2626" if v < 0 else "#16a34a" for v in gesorteerd_exp["Netto_Mutatie"]]
fig_mut_export = go.Figure(go.Bar(
    x=gesorteerd_exp["Netto_Mutatie"], y=gesorteerd_exp["Concern"],
    orientation="h", marker_color=kleuren_exp,
    text=[nl_int(v) for v in gesorteerd_exp["Netto_Mutatie"]],
    textposition="outside",
))
fig_mut_export.update_layout(xaxis_title="Netto mutatie (aantal verzekerden)",
                             margin=dict(l=10, r=10, t=20, b=10), height=440)
st.plotly_chart(fig_mut_export, use_container_width=True, key="exp_mut")

fig_wf_export = go.Figure(go.Waterfall(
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
fig_wf_export.update_layout(yaxis_title="Aantal verzekerden",
                            margin=dict(l=10, r=10, t=20, b=10), height=380, showlegend=False)
st.plotly_chart(fig_wf_export, use_container_width=True, key="exp_wf")

fig_sens_export = go.Figure()
kleuren_lijn_exp = ["#0ea5e9", "#16a34a", "#f59e0b", "#dc2626", "#8b5cf6"]
for i, concern in enumerate(gevoeligheid_df["Grootste"].unique()):
    subset = gevoeligheid_df[gevoeligheid_df["Grootste"] == concern]
    fig_sens_export.add_trace(go.Scatter(
        x=subset["Beta"], y=subset["Marktaandeel"],
        mode="lines+markers", name=concern,
        line=dict(width=3, color=kleuren_lijn_exp[i % len(kleuren_lijn_exp)]),
        marker=dict(size=8),
    ))
fig_sens_export.add_vline(x=prijsgevoeligheid, line_dash="dash", line_color="#64748b",
                          annotation_text=f"Huidige β = {prijsgevoeligheid:.2f}",
                          annotation_position="top")
fig_sens_export.update_layout(
    xaxis_title="Prijsgevoeligheid β", yaxis_title="Marktaandeel grootste concern (%)",
    height=420, margin=dict(l=10, r=10, t=30, b=10),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig_sens_export, use_container_width=True, key="exp_sens")

# =========================================================
# 9b. Data voor export
# =========================================================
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
        "gewicht_service_pct": gewicht_service_pct,
        "fusie_vgz_onvz": bool(fusie_vgz_onvz),
        "onvz_churn_extra": onvz_churn_extra,
        "bevolkingsgroei_pct": bevolkingsgroei_pct,
        "onvz_deelportefeuille": int(onvz_deelportefeuille),
    },
    "kpi": {
        "totaal_2027": int(resultaat["Verzekerden_2027"].sum()),
        "overstappers": totaal_overstappers,
        "winnaar": {
            "naam": str(grootste_winnaar["Concern"]),
            "aandeel": round(float(grootste_winnaar["Marktaandeel_2027"]), 2),
            "mutatie": int(grootste_winnaar["Netto_Mutatie"]),
            "pp": round(float(grootste_winnaar["Verschil_Procentpunt"]), 2),
        },
        "verliezer": {
            "naam": str(grootste_verliezer["Concern"]),
            "aandeel": round(float(grootste_verliezer["Marktaandeel_2027"]), 2),
            "mutatie": int(grootste_verliezer["Netto_Mutatie"]),
            "pp": round(float(grootste_verliezer["Verschil_Procentpunt"]), 2),
        },
    },
    "rows": tabel_export.to_dict(orient="records"),
    "columns": list(tabel_export.columns),
}

payload_json = json.dumps(export_data, ensure_ascii=False)

# =========================================================
# 9c. Export-HTML
# =========================================================
export_html = f"""
<div style="font-family: Tahoma, sans-serif;">
  <button id="btn-pdf" style="
      background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%);
      color: white; border: none; padding: 12px 22px; border-radius: 8px;
      font-size: 15px; font-weight: 600; cursor: pointer; margin-right: 10px;
      box-shadow: 0 2px 6px rgba(14,165,233,0.3);">
    ⬇️ Download PDF-rapport
  </button>
  <button id="btn-xlsx" style="
      background: linear-gradient(135deg, #16a34a 0%, #15803d 100%);
      color: white; border: none; padding: 12px 22px; border-radius: 8px;
      font-size: 15px; font-weight: 600; cursor: pointer;
      box-shadow: 0 2px 6px rgba(22,163,74,0.3);">
    ⬇️ Download Excel-bestand
  </button>
  <span id="status" style="margin-left: 14px; color: #64748b; font-size: 13px;"></span>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
<script>
const DATA = {payload_json};
const $status = document.getElementById('status');
let FONT_NAME = 'helvetica';

function fmtInt(n) {{
    return new Intl.NumberFormat('nl-NL').format(Math.round(n));
}}
function fmtMoney(n) {{
    return '€ ' + new Intl.NumberFormat('nl-NL', {{minimumFractionDigits:2, maximumFractionDigits:2}}).format(n);
}}

const C = {{
    primary:   [15, 23, 42],
    accent:    [30, 64, 175],
    accentLt:  [219, 234, 254],
    accentXlt: [239, 246, 255],
    muted:     [100, 116, 139],
    mutedLt:   [148, 163, 184],
    text:      [51, 65, 85],
    grid:      [226, 232, 240],
    white:     [255, 255, 255],
    zebra:     [248, 250, 252],
    amberLt:   [254, 243, 199],
    amberDk:   [120, 53, 15],
}};

async function loadTahomaFont(doc) {{
    try {{
        const url = 'https://cdn.jsdelivr.net/gh/googlefonts/opensans@main/fonts/ttf/OpenSans-Regular.ttf';
        const resp = await fetch(url);
        if (!resp.ok) return false;
        const buf = await resp.arrayBuffer();
        const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
        doc.addFileToVFS('tahoma.ttf', b64);
        doc.addFont('tahoma.ttf', 'Tahoma', 'normal');
        FONT_NAME = 'Tahoma';
        return true;
    }} catch (e) {{
        console.warn('Tahoma laden mislukt, fallback naar Helvetica:', e);
        return false;
    }}
}}

function setHeading(doc, size) {{
    doc.setFont(FONT_NAME, 'bold');
    doc.setFontSize(size);
    doc.setTextColor(...C.primary);
}}
function setSubheading(doc, size) {{
    doc.setFont(FONT_NAME, 'bold');
    doc.setFontSize(size);
    doc.setTextColor(...C.accent);
}}
function setBody(doc, size) {{
    doc.setFont(FONT_NAME, 'normal');
    doc.setFontSize(size);
    doc.setTextColor(...C.text);
}}
function setBodyItalic(doc, size) {{
    doc.setFont(FONT_NAME, 'italic');
    doc.setFontSize(size);
    doc.setTextColor(...C.muted);
}}

function drawFooter(doc, pageNum, totalPages) {{
    doc.setDrawColor(...C.grid);
    doc.setLineWidth(0.3);
    doc.line(20, 282, 190, 282);
    doc.setFont(FONT_NAME, 'normal');
    doc.setFontSize(7.5);
    doc.setTextColor(...C.mutedLt);
    doc.text('Simulatiemodel Marktaandeel Zorgverzekeraars 2027', 20, 287);
    doc.text(DATA.generated_at, 105, 287, {{ align: 'center' }});
    doc.text('Pagina ' + pageNum + ' van ' + totalPages, 190, 287, {{ align: 'right' }});
}}

function drawSectionHeader(doc, nummer, titel, y) {{
    setSubheading(doc, 14);
    doc.text(nummer + '.  ' + titel, 20, y);
    doc.setDrawColor(...C.accent);
    doc.setLineWidth(0.6);
    doc.line(20, y + 3, 60, y + 3);
    return y + 12;
}}

function drawSubHeader(doc, titel, y) {{
    setHeading(doc, 10.5);
    doc.text(titel, 20, y);
    return y + 5;
}}

function drawBody(doc, tekst, y, width) {{
    setBody(doc, 10);
    const lines = doc.splitTextToSize(tekst, width || 170);
    doc.text(lines, 20, y);
    return y + lines.length * 4.6 + 3;
}}

function addChart(doc, b64, titel, y) {{
    if (!b64) return y;
    if (y > 210) {{
        doc.addPage();
        y = 25;
    }}
    setHeading(doc, 10);
    doc.text(titel, 20, y);
    y += 4;
    const imgW = 170;
    const imgH = 88;
    doc.addImage('data:image/png;base64,' + b64, 'PNG', 20, y, imgW, imgH);
    return y + imgH + 8;
}}

async function grabChartImages() {{
    await new Promise(r => setTimeout(r, 300));
    const allPlots = document.querySelectorAll('.js-plotly-plot');
    const visiblePlots = Array.from(allPlots).filter(el => {{
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    }});
    const images = [];
    for (let i = 0; i < visiblePlots.length && i < 5; i++) {{
        const el = visiblePlots[i];
        try {{
            if (window.Plotly && el && el.data) {{
                window.Plotly.Plots.resize(el);
            }}
            await new Promise(r => requestAnimationFrame(r));
            const canvas = await html2canvas(el, {{
                backgroundColor: '#ffffff',
                scale: 2,
                logging: false,
                useCORS: true,
                allowTaint: true,
            }});
            images.push(canvas.toDataURL('image/png'));
        }} catch (e) {{
            console.warn('Chart ' + i + ' kon niet worden vastgelegd:', e);
            images.push(null);
        }}
    }}
    return images;
}}

document.getElementById('btn-pdf').addEventListener('click', async () => {{
    try {{
        $status.textContent = 'Tahoma laden...';
        const {{ jsPDF }} = window.jspdf;
        const doc = new jsPDF({{ orientation: 'portrait', unit: 'mm', format: 'a4' }});
        await loadTahomaFont(doc);

        $status.textContent = 'Grafieken worden vastgelegd...';
        const chartImages = await grabChartImages();
        const validCharts = chartImages.filter(x => x !== null);

        $status.textContent = 'PDF wordt gegenereerd...';

        // ============ VOORPAGINA ============
        doc.setFillColor(...C.accent);
        doc.rect(20, 22, 3, 18, 'F');

        setHeading(doc, 22);
        doc.text('Simulatiemodel Marktaandeel', 28, 30);
        doc.text('Zorgverzekeraars 2027', 28, 40);

        setBodyItalic(doc, 11);
        doc.text('Scenario-analyse van verschuivingen in de zorgverzekeringsmarkt', 28, 48);

        let y = 70;
        setHeading(doc, 12);
        doc.text('Rapportgegevens', 20, y);
        y += 6;
        doc.setDrawColor(...C.grid);
        doc.setLineWidth(0.3);
        doc.line(20, y, 190, y);
        y += 6;

        const meta = [
            ['Gegenereerd op', DATA.generated_at],
            ['Overstappercentage', DATA.params.overstap_pct.toFixed(1) + '%'],
            ['Prijsgevoeligheid (β)', DATA.params.prijsgevoeligheid.toFixed(2)],
            ['Focus budgetpolis', DATA.params.gewicht_budget_pct + '%'],
            ['Schrik-effect', DATA.params.schrik_effect_pct + '%'],
            ['Belang service', DATA.params.gewicht_service_pct + '%'],
            ['Fusie ONVZ → VGZ', DATA.params.fusie_vgz_onvz ? 'Ja' : 'Nee'],
            ['Bevolkingsgroei', (DATA.params.bevolkingsgroei_pct > 0 ? '+' : '') + DATA.params.bevolkingsgroei_pct.toFixed(1) + '%'],
        ];
        setBody(doc, 10);
        meta.forEach(([k, v]) => {{
            doc.setTextColor(...C.muted);
            doc.text(k, 20, y);
            doc.setTextColor(...C.text);
            doc.text(String(v), 85, y);
            y += 5.5;
        }});

        y += 8;
        setHeading(doc, 12);
        doc.text('Managementsamenvatting', 20, y);
        y += 6;

        const winnaar = DATA.kpi.winnaar;
        const verliezer = DATA.kpi.verliezer;
        const samenvatting =
            'Dit rapport presenteert de verwachte verschuiving van marktaandelen tussen ' +
            'zorgverzekeraars in 2027. Op basis van de gekozen scenario-parameters verliest ' +
            verliezer.naam + ' naar verwachting ' + fmtInt(Math.abs(verliezer.mutatie)) +
            ' verzekerden (' + verliezer.pp.toFixed(2) + ' procentpunt), terwijl ' +
            winnaar.naam + ' de grootste groeier is met +' + fmtInt(winnaar.mutatie) +
            ' verzekerden (' + (winnaar.pp > 0 ? '+' : '') + winnaar.pp.toFixed(2) +
            ' procentpunt). De totale markt groeit naar ' + fmtInt(DATA.kpi.totaal_2027) +
            ' verzekerden. Naar schatting stappen circa ' + fmtInt(DATA.kpi.overstappers) +
            ' verzekerden over. De uitkomsten zijn indicatief en bedoeld voor scenarioverkenning.';
        y = drawBody(doc, samenvatting, y, 170);

        if (DATA.params.fusie_vgz_onvz) {{
            y += 3;
            doc.setFillColor(...C.amberLt);
            doc.rect(20, y - 3, 170, 13, 'F');
            doc.setFont(FONT_NAME, 'bold');
            doc.setFontSize(8.5);
            doc.setTextColor(...C.amberDk);
            const fusieText = 'ONVZ is per 1-1-2027 opgegaan in VGZ. De 2026-cijfers van ONVZ (' +
                fmtInt(DATA.params.onvz_deelportefeuille) + ' verzekerden) zijn bij VGZ opgeteld.';
            doc.text(doc.splitTextToSize(fusieText, 162), 23, y + 2);
            y += 17;
        }}

        // ============ PAGINA 2: KPI'S + GRAFIEKEN ============
        doc.addPage();
        y = 25;
        y = drawSectionHeader(doc, '1', 'Kerncijfers', y);

        const kpiRows = [
            ['Totaal verzekerden 2027', fmtInt(DATA.kpi.totaal_2027) + ' verzekerden'],
            ['Overstappers (schatting)', '~' + fmtInt(DATA.kpi.overstappers) + ' (' + DATA.params.overstap_pct.toFixed(1) + '% van markt)'],
            ['Grootste groeier', winnaar.naam + '  ·  +' + fmtInt(winnaar.mutatie) + ' (' + (winnaar.pp > 0 ? '+' : '') + winnaar.pp.toFixed(2) + '%-pt)'],
            ['Grootste daler', verliezer.naam + '  ·  ' + fmtInt(verliezer.mutatie) + ' (' + verliezer.pp.toFixed(2) + '%-pt)'],
        ];
        doc.autoTable({{
            startY: y,
            head: [['KPI', 'Waarde']],
            body: kpiRows,
            theme: 'plain',
            headStyles: {{ font: FONT_NAME, fontStyle: 'bold', fontSize: 9, textColor: C.primary, fillColor: C.accentXlt }},
            bodyStyles: {{ font: FONT_NAME, fontSize: 10, textColor: C.text }},
            columnStyles: {{ 0: {{ fontStyle: 'bold', cellWidth: 55 }}, 1: {{ cellWidth: 115 }} }},
            styles: {{ cellPadding: 3, lineColor: C.grid, lineWidth: 0.2 }},
            margin: {{ left: 20, right: 20 }},
        }});
        y = doc.lastAutoTable.finalY + 10;

        y = drawSectionHeader(doc, '2', 'Grafische analyse', y);

        const chartTitles = [
            'Marktaandeel 2026 vs. 2027 (%)',
            'Verschuiving in procentpunten',
            'Netto-mutatie verzekerden 2027',
            'Opbouw van de markt: 2026 → 2027',
            'Gevoeligheidsanalyse prijsgevoeligheid (β)',
        ];
        for (let i = 0; i < validCharts.length; i++) {{
            y = addChart(doc, validCharts[i], chartTitles[i] || ('Grafiek ' + (i + 1)), y);
        }}
        if (validCharts.length === 0) {{
            setBodyItalic(doc, 10);
            doc.text('Grafieken zijn niet ingesloten.', 20, y);
            y += 8;
        }}

        // ============ DETAILTABEL ============
        doc.addPage();
        y = 25;
        y = drawSectionHeader(doc, '3', 'Detailoverzicht per concern', y);

        const body = DATA.rows.map(r => [
            r.Concern,
            fmtInt(r.Verzekerden_2026),
            fmtInt(r.Verzekerden_2027),
            r.Marktaandeel_2026.toFixed(2) + '%',
            r.Marktaandeel_2027.toFixed(2) + '%',
            (r.Verschil_Procentpunt > 0 ? '+' : '') + r.Verschil_Procentpunt.toFixed(2),
            (r.Netto_Mutatie > 0 ? '+' : '') + fmtInt(r.Netto_Mutatie),
            fmtMoney(r.Eff_Premie_2027),
            (r.Premie_Stijging > 0 ? '+' : '') + fmtMoney(r.Premie_Stijging),
        ]);

        doc.autoTable({{
            startY: y,
            head: [['Concern', 'Verz. 2026', 'Verz. 2027', 'Aand. 2026', 'Aand. 2027', 'Δ %-pt', 'Netto mut.', 'Eff. premie', 'Premie stijg.']],
            body: body,
            theme: 'striped',
            headStyles: {{ font: FONT_NAME, fontStyle: 'bold', fontSize: 8, textColor: C.white, fillColor: C.accent }},
            bodyStyles: {{ font: FONT_NAME, fontSize: 8.5, textColor: C.text }},
            alternateRowStyles: {{ fillColor: C.zebra }},
            styles: {{ cellPadding: 2, lineColor: C.grid, lineWidth: 0.15 }},
            columnStyles: {{
                1: {{ halign: 'right' }}, 2: {{ halign: 'right' }},
                3: {{ halign: 'right' }}, 4: {{ halign: 'right' }},
                5: {{ halign: 'right' }}, 6: {{ halign: 'right' }},
                7: {{ halign: 'right' }}, 8: {{ halign: 'right' }},
            }},
            margin: {{ left: 20, right: 20 }},
        }});

        // ============ TOELICHTING ============
        doc.addPage();
        y = 25;
        y = drawSectionHeader(doc, '4', 'Toelichting', y);

        y = drawBody(doc,
            'Dit rapport is gebaseerd op een simulatiemodel dat de verschuiving van ' +
            'marktaandelen tussen zorgverzekeraars in 2027 schat. Het model weegt de ' +
            'effectieve maandpremie (gewogen gemiddelde van budget- en hoofdpolis), ' +
            'de service-score en de naamsbekendheid van elke verzekeraar. ' +
            'Overstappers verdelen zich over de verzekeraars op basis van deze factoren.', y, 170);
        y += 4;

        y = drawBody(doc,
            'De scenario-parameters (overstappercentage, prijsgevoeligheid, schrik-effect, ' +
            'service-belang en bevolkingsgroei) zijn instelbaar via de schuifbalken in de app. ' +
            'De uitkomsten zijn indicatief en bedoeld voor scenarioverkenning en communicatie. ' +
            'Het model houdt geen rekening met dynamische reacties van verzekeraars op ' +
            'marktaandeelverlies of met segmentatie naar klanttype.', y, 170);
        y += 6;

        y = drawSubHeader(doc, 'Belangrijke aannames', y);
        const aannames = [
            'ONVZ is bij een actieve fusie in beide jaren bij VGZ opgeteld, zodat de vergelijking 2026 vs. 2027 zuiver is.',
            'Overstappers reageren op prijs, service en bekendheid; overige factoren blijven buiten beschouwing.',
            'De markt groeit met het ingestelde bevolkingsgroeipercentage; er is geen dynamisch evenwicht.',
            'De uitkomsten zijn indicatief en geen beleggings- of verzekeringsadvies.',
        ];
        setBody(doc, 10);
        aannames.forEach(a => {{
            const lines = doc.splitTextToSize('•  ' + a, 166);
            doc.text(lines, 22, y);
            y += lines.length * 4.6 + 2;
        }});

        const totalPages = doc.internal.getNumberOfPages();
        for (let i = 1; i <= totalPages; i++) {{
            doc.setPage(i);
            drawFooter(doc, i, totalPages);
        }}

        doc.save('simulatiemodel_marktaandeel_2027_' + DATA.generated_at.replace(/[^0-9]/g, '') + '.pdf');
        $status.textContent = '✅ PDF gedownload (' + validCharts.length + ' grafieken).';
    }} catch (err) {{
        $status.textContent = '❌ Fout bij PDF: ' + err.message;
        console.error(err);
    }}
}});

document.getElementById('btn-xlsx').addEventListener('click', () => {{
    try {{
        $status.textContent = 'Excel wordt gegenereerd...';
        const wb = XLSX.utils.book_new();

        const kpiData = [
            ['Parameter', 'Waarde'],
            ['Totaal verzekerden 2027', DATA.kpi.totaal_2027],
            ['Overstappercentage (%)', DATA.params.overstap_pct],
            ['Prijsgevoeligheid β', DATA.params.prijsgevoeligheid],
            ['Focus budgetpolis (%)', DATA.params.gewicht_budget_pct],
            ['Schrik-effect (%)', DATA.params.schrik_effect_pct],
            ['Belang service (%)', DATA.params.gewicht_service_pct],
            ['Fusie ONVZ → VGZ', DATA.params.fusie_vgz_onvz ? 'Ja' : 'Nee'],
            ['Extra ONVZ-overstap (%)', DATA.params.onvz_churn_extra],
            ['Bevolkingsgroei (%)', DATA.params.bevolkingsgroei_pct],
            [''],
            ['Grootste groeier', DATA.kpi.winnaar.naam],
            ['  Marktaandeel 2027 (%)', DATA.kpi.winnaar.aandeel],
            ['  Netto mutatie', DATA.kpi.winnaar.mutatie],
            ['  Verschil (%-pt)', DATA.kpi.winnaar.pp],
            ['Grootste daler', DATA.kpi.verliezer.naam],
            ['  Marktaandeel 2027 (%)', DATA.kpi.verliezer.aandeel],
            ['  Netto mutatie', DATA.kpi.verliezer.mutatie],
            ['  Verschil (%-pt)', DATA.kpi.verliezer.pp],
            [''],
            ['Rapport gegenereerd op', DATA.generated_at],
        ];
        const wsKpi = XLSX.utils.aoa_to_sheet(kpiData);
        wsKpi['!cols'] = [{{ wch: 30 }}, {{ wch: 20 }}];
        XLSX.utils.book_append_sheet(wb, wsKpi, 'Samenvatting');

        const wsDetail = XLSX.utils.json_to_sheet(DATA.rows);
        wsDetail['!cols'] = [
            {{ wch: 20 }}, {{ wch: 14 }}, {{ wch: 14 }}, {{ wch: 12 }},
            {{ wch: 12 }}, {{ wch: 10 }}, {{ wch: 14 }}, {{ wch: 14 }},
            {{ wch: 14 }}, {{ wch: 14 }},
        ];
        XLSX.utils.book_append_sheet(wb, wsDetail, 'Detail per concern');

        const filename = 'simulatiemodel_marktaandeel_2027_' + DATA.generated_at.replace(/[^0-9]/g, '') + '.xlsx';
        XLSX.writeFile(wb, filename);
        $status.textContent = '✅ Excel gedownload.';
    }} catch (err) {{
        $status.textContent = '❌ Fout bij Excel: ' + err.message;
        console.error(err);
    }}
}});
</script>
"""

components.html(export_html, height=80)


# =========================================================
# 10. Klikbare modeltoelichting
# =========================================================
st.markdown("---")

with st.popover("ℹ️ Over het model — klik voor toelichting"):
    if fusie_vgz_onvz:
        st.markdown(
            f"🔗 **ONVZ is per 1-1-2027 opgegaan in VGZ.** Voor een zuivere vergelijking "
            f"zijn de 2026-cijfers van ONVZ ({nl_int(onvz_deelportefeuille)} verzekerden) "
            f"bij VGZ opgeteld. ONVZ verschijnt daarom niet als aparte speler."
        )
        st.markdown("---")
    st.markdown("""
### Hoe werkt het model?

Het model simuleert de verschuiving van marktaandelen tussen zorgverzekeraars in 2027
met een **Multinomial Logit (MNL)**-keuzemodel.

**Stap 1 — Effectieve premie**
`Eff_Premie = gewicht_budget × Budgetpolis + (1 − gewicht_budget) × Hoofdpools`

**Stap 2 — Overstapkans (churn)**
`overstapkans = basis_overstapkans + schrik_effect × (relatieve_stijging / 10)`

- **basis_overstapkans** = de slider *Overstappercentage* (bv. 8,4%)
- **relatieve_stijging** = hoeveel euro/maand de premiestijging van deze verzekeraar
  boven het marktgemiddelde ligt (nooit negatief)
- **schrik_effect** = de slider *Schrik-effect* (bv. 6%): percentage extra overstapkans
  per €10/maand dat de stijging boven het gemiddelde ligt

**Stap 3 — Instroom via softmax**
`Utility = −β × Eff_Premie_2027 + γ × Service_Score + δ × log(omvang)`

- **β** = de slider *Prijsgevoeligheid*
- **γ** = de slider *Belang van merkkracht & service* (omgerekend: γ = %/100 × 1,5)
- **δ** = vaste waarde 0,25 (bekendheid weegt altijd mee)

De kans dat een overstapper voor verzekeraar *i* kiest is de softmax van de utility's.

**Stap 4 — Eindstand 2027**
`Verzekerden_2027 = blijvers + instroom`

### Belangrijke aannames en beperkingen
- **ONVZ is bij een actieve fusie in beide jaren bij VGZ opgeteld** — anders zou de
  vergelijking 2026 vs. 2027 vertekend zijn door de fusie in plaats van door gedrag.
- **MNL veronderstelt IIA** (onafhankelijkheid van irrelevante alternatieven).
- **Bekendheid = log(omvang)** is een proxy; regionale merken kunnen worden onderschat.
- **Eén vaste β voor alle overstappers** — segmentatie ontbreekt.
- **Geen dynamisch evenwicht**: verzekeraars reageren niet op verlies met nieuwe premies.
- **Churn is deels deterministisch**: lineaire optelling van effecten.

### Conclusie
Het model is **geschikt voor scenarioverkenning en communicatie**, niet voor precieze
voorspellingen. Lees de uitkomsten als **indicatief**.
""")

st.caption(
    "Model: Multinomial Logit met gewogen effectieve premie, service-score en bekendheid. "
    "Resultaten zijn indicatief en geen beleggings- of verzekeringsadvies."
)
