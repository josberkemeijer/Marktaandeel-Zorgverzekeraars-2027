import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ---------------------------------------------------------
# 1. Pagina-configuratie & Titel
# ---------------------------------------------------------
st.set_page_config(
    page_title="Zorgverzekeraars Marktaandeel Model 2027",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Zorgverzekeraars Marktaandeel Model 2027")
st.markdown(
    "Simuleer de verschuiving van marktaandelen in **2027** op basis van de verdeling in 2026, "
    "de nieuwe premiestelling en het keuzegedrag van Nederlandse consumenten."
)

# ---------------------------------------------------------
# 2. Basisdataset (2026 werkelijk & 2027 premies per maand)
# ---------------------------------------------------------
@st.cache_data
def get_base_data() -> pd.DataFrame:
    data = [
        # Concern, Verzekerden 2026, Budget 2026, Hoofd 2026, Budget 2027, Hoofd 2027, Merk/Service score (1-10)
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
    cols = [
        "Concern", "Verzekerden_2026",
        "Budget_2026", "Hoofd_2026",
        "Budget_2027", "Hoofd_2027",
        "Service_Score"
    ]
    df = pd.DataFrame(data, columns=cols)
    df["Marktaandeel_2026"] = df["Verzekerden_2026"] / df["Verzekerden_2026"].sum() * 100
    return df

df_base = get_base_data()

# ---------------------------------------------------------
# 3. Zijbalk: Sliders voor Gedrags- & Marktvariabelen
# ---------------------------------------------------------
st.sidebar.header("🎛️ Simulatie-instellingen")

overstap_pct = st.sidebar.slider(
    "Overstappercentage (% van markt)",
    min_value=3.0, max_value=16.0, value=8.4, step=0.2,
    help="In 2026 stapte 6,4% over; bij grote premieverschillen in 2027 ligt dit rond 8,4%."
)

prijsgevoeligheid = st.sidebar.slider(
    "Prijsgevoeligheid overstappers (β)",
    min_value=0.02, max_value=0.35, value=0.14, step=0.01,
    help="Hoe hoger deze waarde, hoe sterker overstappers puur naar de laagste premie trekken."
)

gewicht_budget = st.sidebar.slider(
    "Focus op budgetpolis vs. hoofdpolis (%)",
    min_value=0, max_value=100, value=45, step=5,
    help="0% = overstappers kijken alleen naar de reguliere hoofdpolis; 100% = alleen naar de budgetpolis."
) / 100.0

schrik_effect = st.sidebar.slider(
    "Schrik-effect premiestijging (extra uitstroom)",
    min_value=0.0, max_value=0.20, value=0.06, step=0.01,
    help="Extra prikkel om te vertrekken wanneer een verzekeraar zijn premie fors verhoogt t.o.v. 2026."
)

gewicht_service = st.sidebar.slider(
    "Belang van merkkracht & service",
    min_value=0.0, max_value=1.5, value=0.55, step=0.05,
    help="Dempt de trek naar goedkope online prijsvechters met beperkte voorwaarden of lagere service."
)

st.sidebar.markdown("---")
st.sidebar.subheader("🏢 Structurele marktmutaties")

fusie_vgz_onvz = st.sidebar.checkbox(
    "ONVZ gaat per 1-1-2027 op in VGZ",
    value=True,
    help="VGZ neemt het risicodragerschap en de portefeuille van ONVZ over."
)

onvz_churn_extra = st.sidebar.slider(
    "Extra uitstroom oud-ONVZ klanten (%)",
    min_value=0.0, max_value=40.0, value=12.0, step=1.0,
    disabled=not fusie_vgz_onvz,
    help="Percentage ONVZ-verzekerden dat door de overgang naar VGZ besluit over te stappen."
)

bevolkingsgroei_pct = st.sidebar.slider(
    "Groei aantal verzekerden in 2027 (%)",
    min_value=-0.5, max_value=2.0, value=0.5, step=0.1
)

# ---------------------------------------------------------
# 4. Optionele aanpassing van 2027-premies door gebruiker
# ---------------------------------------------------------
with st.expander("💶 Pas eventueel de 2027-maandpremies handmatig aan"):
    st.caption("Dubbelklik in de tabel om zelf een 'what-if' premiewijziging door te voeren.")
    edited_df = st.data_editor(
        df_base[["Concern", "Budget_2026", "Hoofd_2026", "Budget_2027", "Hoofd_2027", "Service_Score"]],
        use_container_width=True,
        hide_index=True,
        disabled=["Concern", "Budget_2026", "Hoofd_2026"]
    )

# Combineer basisaantallen met (eventueel aangepaste) premies
df = df_base[["Concern", "Verzekerden_2026", "Marktaandeel_2026"]].merge(edited_df, on="Concern")

# ---------------------------------------------------------
# 5. Econometrisch Keuzemodel (Multinomial Logit)
# ---------------------------------------------------------
def run_simulation(data: pd.DataFrame) -> pd.DataFrame:
    sim = data.copy()

    # Gewogen effectieve maandpremie in 2026 en 2027
    sim["Eff_Premie_2026"] = gewicht_budget * sim["Budget_2026"] + (1 - gewicht_budget) * sim["Hoofd_2026"]
    sim["Eff_Premie_2027"] = gewicht_budget * sim["Budget_2027"] + (1 - gewicht_budget) * sim["Hoofd_2027"]
    sim["Premie_Stijging"] = sim["Eff_Premie_2027"] - sim["Eff_Premie_2026"]

    # Stap 1: Verwerk eventuele samenvoeging ONVZ -> VGZ vóór de overstapronde
    sim["Start_2027"] = sim["Verzekerden_2026"].astype(float)
    extra_onvz_overstappers = 0.0

    if fusie_vgz_onvz:
        onvz_klanten = sim.loc[sim["Concern"] == "ONVZ", "Start_2027"].values[0]
        extra_onvz_overstappers = onvz_klanten * (onvz_churn_extra / 100.0)
        blijvers_onvz = onvz_klanten - extra_onvz_overstappers

        sim.loc[sim["Concern"] == "VGZ", "Start_2027"] += blijvers_onvz
        sim.loc[sim["Concern"] == "ONVZ", "Start_2027"] = 0.0

    # Stap 2: Bepaal wie er uitstapt (gewogen op basis van relatieve premiestijging)
    gem_stijging = np.average(sim["Premie_Stijging"], weights=sim["Verzekerden_2026"])
    relatieve_schok = np.maximum(0, sim["Premie_Stijging"] - gem_stijging)

    # Basis-uitstapkans + extra uitstroom bij bovengemiddelde premiestijging
    individuele_churn = (overstap_pct / 100.0) + (schrik_effect * (relatieve_schok / 10.0))
    individuele_churn = np.clip(individuele_churn, 0.01, 0.45)

    uitstroom = sim["Start_2027"] * individuele_churn
    blijvers = sim["Start_2027"] - uitstroom

    # Totale pool van overstappers + nieuwe aanwas (18-jarigen / immigratie)
    totaal_2026 = sim["Verzekerden_2026"].sum()
    nieuwe_aanwas = totaal_2026 * (bevolkingsgroei_pct / 100.0)
    totale_markt_pool = uitstroom.sum() + extra_onvz_overstappers + nieuwe_aanwas

    # Stap 3: Bereken aantrekkelijkheid (Utility) voor instroom via Multinomial Logit
    # Actieve concerns (ONVZ doet niet meer zelfstandig mee bij fusie)
    actief_mask = sim["Concern"] != "ONVZ" if fusie_vgz_onvz else pd.Series(True, index=sim.index)

    # Nut = -prijsgevoeligheid * premie + gewicht_service * service_score + log(omvang/bekendheid)
    bekendheid = np.log(np.maximum(sim["Verzekerden_2026"], 150_000)) * 0.25
    utility = (
        -prijsgevoeligheid * sim["Eff_Premie_2027"]
        + gewicht_service * sim["Service_Score"]
        + bekendheid
    )

    # Numeriek stabiele softmax voor marktaandeel van de overstappers
    u_actief = utility[actief_mask]
    exp_u = np.exp(u_actief - u_actief.max())
    keuzekans = pd.Series(0.0, index=sim.index)
    keuzekans[actief_mask] = exp_u / exp_u.sum()

    instroom = totale_markt_pool * keuzekans

    # Stap 4: Eindstand 2027
    sim["Verzekerden_2027"] = np.round(blijvers + instroom).astype(int)
    sim["Netto_Mutatie"] = sim["Verzekerden_2027"] - sim["Verzekerden_2026"]
    sim["Marktaandeel_2027"] = sim["Verzekerden_2027"] / sim["Verzekerden_2027"].sum() * 100
    sim["Verschil_Procentpunt"] = sim["Marktaandeel_2027"] - sim["Marktaandeel_2026"]

    return sim.sort_values(by="Verzekerden_2027", ascending=False)

resultaat = run_simulation(df)

# ---------------------------------------------------------
# 6. KPI-kaarten bovenaan
# ---------------------------------------------------------
grootste_winnaar = resultaat.loc[resultaat["Netto_Mutatie"].idxmax()]
grootste_verliezer = resultaat.loc[resultaat["Netto_Mutatie"].idxmin()]
totaal_overstappers = int(resultaat["Verzekerden_2026"].sum() * (overstap_pct / 100))

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric(
    "Totaal verzekerden 2027",
    f"{resultaat['Verzekerden_2027'].sum():,}".replace(",", "."),
    f"+{bevolkingsgroei_pct:.1f}%"
)
kpi2.metric(
    "Geschatte overstappers",
    f"~{totaal_overstappers:,}".replace(",", "."),
    f"{overstap_pct:.1f}% van markt"
)
kpi3.metric(
    f"Grootste groeier: {grootste_winnaar['Concern']}",
    f"{grootste_winnaar['Marktaandeel_2027']:.1f}%",
    f"+{grootste_winnaar['Netto_Mutatie']:,} ({grootste_winnaar['Verschil_Procentpunt']:+.2f}%-pt)".replace(",", ".")
)
kpi4.metric(
    f"Grootste daler: {grootste_verliezer['Concern']}",
    f"{grootste_verliezer['Marktaandeel_2027']:.1f}%",
    f"{grootste_verliezer['Netto_Mutatie']:,} ({grootste_verliezer['Verschil_Procentpunt']:+.2f}%-pt)".replace(",", ".")
)

st.markdown("---")

# ---------------------------------------------------------
# 7. Visualisaties met Plotly
# ---------------------------------------------------------
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📊 Marktaandeel 2026 vs. Prognose 2027 (%)")
    fig_share = go.Figure()
    fig_share.add_trace(go.Bar(
        x=resultaat["Concern"],
        y=resultaat["Marktaandeel_2026"],
        name="2026 (Werkelijk)",
        marker_color="#94a3b8",
