# 🏥 Simulatiemodel Marktaandeel Zorgverzekeraars 2027

Een interactief simulatiemodel dat inzichtelijk maakt hoe marktaandelen van
Nederlandse zorgverzekeraars zich in 2027 zouden kunnen verschuiven op basis
van premiestelling en keuzegedrag van consumenten.

> **Let op:** dit model is *indicatief*. Het toont richtingen, geen exacte
> voorspellingen. Het is bedoeld voor scenarioverkenning en communicatie,
> niet voor beleggings- of verzekeringsadvies.

---

## 📋 Inhoud

- [Korte beschrijving](#korte-beschrijving)
- [Functionaliteit](#functionaliteit)
- [Installatie](#installatie)
- [Gebruik](#gebruik)
- [Wetenschappelijke toelichting](#wetenschappelijke-toelichting)
  - [1. Keuzemodel: Multinomial Logit (MNL)](#1-keuzemodel-multinomial-logit-mnl)
  - [2. Effectieve premie](#2-effectieve-premie)
  - [3. Overstapkans (churn)](#3-overstapkans-churn)
  - [4. Instroom via softmax](#4-instroom-via-softmax)
  - [5. Eindstand 2027](#5-eindstand-2027)
  - [6. Watervalgrafiek](#6-watervalgrafiek)
  - [7. Fusie ONVZ → VGZ](#7-fusie-onvz--vgz)
  - [8. Versimpeld rekenvoorbeeld](#8-versimpeld-rekenvoorbeeld)
- [Beperkingen en aannames](#beperkingen-en-aannames)
- [Technische architectuur](#technische-architectuur)
- [Licentie](#licentie)
- [Disclaimer](#disclaimer)

---

## Korte beschrijving

Het model simuleert de verschuiving van marktaandelen tussen zorgverzekeraars
in 2027 met behulp van een **Multinomial Logit (MNL)**-keuzemodel. Elke
verzekeraar heeft een effectieve maandpremie (gewogen gemiddelde van budget-
en hoofdpolis), een service-score en een bekendheidsterm. Overstappers
verdelen zich over de verzekeraars op basis van deze factoren.

De gebruiker kan met schuifbalken scenario's verkennen:

- **Overstappercentage** — het percentage verzekerden dat in 2027 van
  verzekeraar wisselt.
- **Prijsgevoeligheid (β)** — hoe sterk overstappers reageren op
  prijsverschillen.
- **Focus op budgetpolis vs. hoofdpolis** — het gewicht van beide polissen
  in de effectieve premie.
- **Schrik-effect** — extra overstapkans bij een bovengemiddelde
  premiestijging.
- **Belang van merkkracht & service** — het gewicht van service-score ten
  opzichte van prijs.
- **Fusie ONVZ → VGZ** — of ONVZ per 1-1-2027 opgaat in VGZ.
- **Bevolkingsgroei** — nieuwe aanwas door 18-jarigen en immigratie.

De app toont KPI's, grafieken (marktaandelen, procentpunten, netto-mutatie,
waterval, gevoeligheidsanalyse) en een detailtabel. Resultaten kunnen worden
geëxporteerd naar **PDF** en **Excel** — volledig in de browser, zonder
extra installatie.

---

## Functionaliteit

| Functie | Beschrijving |
|---------|--------------|
| **Scenario-sliders** | Zeven parameters om scenario's te verkennen |
| **KPI-kaarten** | Totaal verzekerden, overstappers, grootste groeier/daler |
| **Grafieken** | Marktaandelen, procentpunten, netto-mutatie, waterval, gevoeligheid |
| **Detailtabel** | Volledig overzicht per concern |
| **PDF-export** | Voorpagina, KPI's, alle grafieken, detailtabel, toelichting |
| **Excel-export** | Samenvatting en detail per concern |
| **Fusie-hergroepering** | ONVZ wordt in beide jaren bij VGZ opgeteld |
| **What-if premies** | Handmatig aanpassen van 2027-premies |

---

## Installatie

### Vereisten

- Python 3.10 of hoger
- De pakketten in `requirements.txt`:

```
streamlit
pandas
numpy
plotly
```

### Lokaal draaien

```bash
git clone https://github.com/<jouw-gebruikersnaam>/marktaandeel-zorgverzekeraars-2027.git
cd marktaandeel-zorgverzekeraars-2027
pip install -r requirements.txt
streamlit run marktaandeel-ZV-2027-app.py
```

### Streamlit Community Cloud

De app draait op [Streamlit Community Cloud](https://streamlit.io/cloud).
Streamlit detecteert automatisch wijzigingen in `requirements.txt` en
herinstalleert de dependencies. Uptime-monitoring gebeurt via
[Checkly](https://www.checklyhq.com/).

---

## Gebruik

1. **Stel links de scenario's in** (overstappercentage, prijsgevoeligheid,
   service-belang, schrik-effect, fusie, bevolkingsgroei).
2. **Bekijk bovenaan de KPI's** en kies een tab voor grafieken, mutaties of
   detail.
3. **Pas eventueel de 2027-premies aan** in de inklapbare tabel.
4. **Download de uitkomsten** als PDF of Excel onderaan de pagina.

---

## Wetenschappelijke toelichting

### 1. Keuzemodel: Multinomial Logit (MNL)

Het model is gebaseerd op het **Multinomial Logit (MNL)**-keuzemodel van
McFadden (1974). Dit model veronderstelt dat een individu kiest voor het
alternatief met de hoogste utility, waarbij de utility een deterministisch
deel en een random deel bevat:

```
U_ij = V_ij + ε_ij
```

waarbij `V_ij` de deterministische utility is van alternatief *j* voor
individu *i*, en `ε_ij` een extreme-waarde-verdeelde foutterm. Onder de
aanname van onafhankelijkheid van irrelevante alternatieven (IIA) volgt de
keuzekans:

```
P_ij = exp(V_ij) / Σ_k exp(V_ik)
```

In dit model is de deterministische utility:

```
V_j = −β · Eff_Premie_2027_j + γ · Service_Score_j + δ · log(Verzekerden_2026_j)
```

waarbij:

- **β** = prijsgevoeligheid (slider)
- **γ** = belang van merkkracht & service (slider, omgerekend: γ = %/100 × 1,5)
- **δ** = vaste waarde 0,25 (bekendheid weegt altijd mee)

### 2. Effectieve premie

De effectieve premie is een gewogen gemiddelde van de budgetpolis en de
hoofdpools:

```
Eff_Premie_j = w · Budgetpolis_j + (1 − w) · Hoofdpools_j
```

waarbij `w` de slider *Focus op budgetpolis vs. hoofdpolis* is (0–100%).

### 3. Overstapkans (churn)

Elke verzekeraar verliest een deel van zijn verzekerden:

```
overstapkans_j = basis_overstapkans + schrik_effect · (relatieve_stijging_j / 10)
```

waarbij:

- **basis_overstapkans** = de slider *Overstappercentage* (bv. 8,4%)
- **relatieve_stijging_j** = hoeveel euro/maand de premiestijging van
  verzekeraar *j* boven het marktgemiddelde ligt (nooit negatief):

```
relatieve_stijging_j = max(0, Premie_Stijging_j − marktgemiddelde_stijging)
```

- **schrik_effect** = de slider *Schrik-effect* (bv. 6%): percentage extra
  overstapkans per €10/maand dat de stijging boven het gemiddelde ligt

De overstapkans wordt begrensd op 1%–45% om extreme uitkomsten te voorkomen:

```
overstapkans_j = clip(overstapkans_j, 0.01, 0.45)
```

De uitstroom per verzekeraar is:

```
uitstroom_j = Start_2027_j × overstapkans_j
blijvers_j  = Start_2027_j − uitstroom_j
```

### 4. Instroom via softmax

De totale pool van overstappers + nieuwe aanwas wordt verdeeld over de
verzekeraars op basis van de softmax van de utility's:

```
pool = Σ_j uitstroom_j + extra_onvz_uitstroom + nieuwe_aanwas
```

waarbij `nieuwe_aanwas = totaal_2026 × (bevolkingsgroei_pct / 100)`.

De kans dat een overstapper voor verzekeraar *j* kiest, is de softmax:

```
P_j = exp(V_j) / Σ_k exp(V_k)
instroom_j = pool × P_j
```

### 5. Eindstand 2027

```
Verzekerden_2027_j  = blijvers_j + instroom_j
Netto_Mutatie_j     = Verzekerden_2027_j − Verzekerden_2026_j
Marktaandeel_2027_j = Verzekerden_2027_j / Σ_k Verzekerden_2027_k × 100
```

### 6. Watervalgrafiek

De watervalgrafiek toont **alleen de marktgroei**:

```
Verzekerden 2026 → + Nieuwe aanwas → Verzekerden 2027
```

Overstappers zijn een **herverdeling** binnen de markt, geen verandering van
de marktomvang. Ze horen daarom niet in de waterval.

### 7. Fusie ONVZ → VGZ

Bij een actieve fusie worden de 2026-cijfers van ONVZ bij VGZ opgeteld
(gewogen gemiddelde van premies en service-score):

```
VGZ_premie_nieuw = (VGZ_premie × VGZ_klanten + ONVZ_premie × ONVZ_klanten)
                   / (VGZ_klanten + ONVZ_klanten)
```

ONVZ verdwijnt als aparte speler. De extra overstapkans van oud-ONVZ'ers
wordt toegepast op de ONVZ-deelportefeuille binnen VGZ:

```
extra_onvz_uitstroom = onvz_deelportefeuille × (onvz_churn_extra / 100)
```

### 8. Versimpeld rekenvoorbeeld

Stel: de markt heeft 100 verzekerden. Verzekeraar A heeft er 30, B heeft er
70. De basis-overstapkans is 8%, het schrik-effect is 6% per €10/maand
boven het marktgemiddelde, en het marktgemiddelde stijgt €10/maand.

#### Stap 1 — Uitstroom per verzekeraar

| Verzekeraar | Verzekerden | Stijging | Boven gem. | Extra schrik | Overstapkans | Uitstroom |
|-------------|-------------|----------|------------|--------------|--------------|-----------|
| A | 30 | €10 | €0 | 0% | 8% | 2,4 |
| B | 70 | €20 | €10 | 6% | 14% | 9,8 |

**Totaal uitstroom = 12,2 verzekerden.**

#### Stap 2 — De pool

```
pool = uitstroom + nieuwe_aanwas
     = 12,2 + (100 × 1%) = 13,2
```

> **Let op**: de pool is een boekhoudkundige constructie. In werkelijkheid
> wisselen mensen van verzekeraar; de pool is het totaal aantal mensen dat
> een nieuwe keuze maakt.

#### Stap 3 — Verdeling van de pool (instroom)

De utility van elke verzekeraar (β = 0,14, γ = 0,55, δ = 0,25):

```
Utility_A = −0,14 × 160 + 0,55 × 8,0 + 0,25 × log(30)  = −17,15
Utility_B = −0,14 × 170 + 0,55 × 7,5 + 0,25 × log(70)  = −18,62
```

De softmax-kansen:

```
P_A = exp(−17,15) / (exp(−17,15) + exp(−18,62)) ≈ 0,81
P_B = exp(−18,62) / (exp(−17,15) + exp(−18,62)) ≈ 0,19
```

De instroom:

```
instroom_A = 13,2 × 0,81 ≈ 10,7
instroom_B = 13,2 × 0,19 ≈ 2,5
```

#### Stap 4 — Eindstand 2027

| | 2026 | Uitstroom | Blijvers | Instroom | 2027 |
|---|---|---|---|---|---|
| A | 30 | 2,4 | 27,6 | 10,7 | **38,3** |
| B | 70 | 9,8 | 60,2 | 2,5 | **62,7** |

**Conclusie**: A wint (aantrekkelijker), B verliest (duurder en minder
service).

#### Waarom dit intuïtief klopt

- **Uitstroom** hangt af van *hoeveel je stijgt t.o.v. de markt* — een dure
  verzekeraar verliest meer.
- **Instroom** hangt af van *hoe aantrekkelijk je bent* — een goede
  prijs/service trekt meer overstappers.
- **De pool** is de som van alle uitgestroomde mensen + nieuwe aanwas.
  Iedereen in de pool kiest opnieuw.
- **Softmax** zorgt dat de verdeling probabilistisch is: niet "de beste
  krijgt alles", maar "de beste krijgt het grootste deel".

---

## Beperkingen en aannames

Het model is **indicatief** en kent de volgende beperkingen:

- **IIA-aanname** — MNL veronderstelt onafhankelijkheid van irrelevante
  alternatieven. In werkelijkheid kunnen VGZ en ONVZ als bijna-identiek
  worden gezien; een nested logit zou realistischer zijn.
- **Bekendheid = log(omvang)** — een proxy. Regionale merken met sterke
  naamsbekendheid (bv. DSW) worden mogelijk onderschat.
- **Eén vaste β voor alle overstappers** — in werkelijkheid bestaan er
  segmenten (prijsjagers vs. merklojaal). Een latent-class model zou dat
  oplossen.
- **Geen dynamisch evenwicht** — verzekeraars reageren niet op
  marktaandeelverlies met nieuwe premie-aanpassingen. Het model is een
  **eenmalige snapshot**.
- **Churn is deels deterministisch** — de extra ONVZ-churn en het
  schrik-effect worden lineair opgeteld. In werkelijkheid is churn
  probabilistisch en pad-afhankelijk.
- **Geen terugkoppeling op winstgevendheid** — het model kijkt alleen naar
  marktaandelen, niet naar winst of solvabiliteit.
- **Geen differentiatie naar polistype** — budgethouders en hoofdpolishouders
  hebben ander gedrag. Nu wordt één gewogen effectieve premie gebruikt.

### Conclusie

Het model is **geschikt voor scenarioverkenning en communicatie**, niet voor
precieze voorspellingen. Lees de uitkomsten als **indicatief**.

---

## Technische architectuur

| Onderdeel | Technologie |
|-----------|-------------|
| **Frontend** | Streamlit |
| **Grafieken** | Plotly |
| **Data** | Pandas, NumPy |
| **PDF-export** | jsPDF + autoTable (browser) |
| **Excel-export** | SheetJS (browser) |
| **Grafiek-export** | Plotly.toImage() in offscreen-container |
| **Hosting** | Streamlit Community Cloud |
| **Uptime** | Checkly |
| **Versiebeheer** | GitHub |

### PDF-export

De PDF-export genereert alle grafieken **op het moment van exporteren**
opnieuw in een tijdelijke, offscreen-container. Dit omzeilt het probleem dat
grafieken in verborgen tabs niet gerenderd worden. De techniek is
gedocumenteerd in de cheat sheet `docs/pdf-export-cheatsheet.md`.

---

## Licentie

Dit project is bedoeld voor educatieve en communicatieve doeleinden.
Gebruik de uitkomsten niet als beleggings- of verzekeringsadvies.

---

## Disclaimer

Dit project is ontwikkeld met behulp van DeepSeek als AI-assistent. De auteur
heeft de actuariële logica niet volledig gevalideerd en de scenario's niet
uitvoerig getest.

**Algemene disclaimer**

Deze applicatie en de daarin getoonde uitkomsten zijn uitsluitend bedoeld
voor educatieve en communicatieve doeleinden. Het model is indicatief en
vormt op geen enkele wijze een voorspelling, advies of aanbeveling — niet
voor beleggingen, niet voor verzekeringen en niet voor enige andere
financiële of juridische beslissing.

De auteur aanvaardt **geen enkele aansprakelijkheid** voor directe of
indirecte schade, verliezen of gevolgen die voortvloeien uit het gebruik
van deze applicatie, de daarin getoonde uitkomsten of de daaraan ontleende
interpretaties. Gebruik van de applicatie is geheel voor eigen risico.

De applicatie is geen officieel product van enige zorgverzekeraar,
toezichthouder of overheidsinstantie. Genoemde merk- en handelsnamen zijn
eigendom van hun respectieve eigenaren en worden uitsluitend gebruikt ter
identificatie.

Aan de juistheid, volledigheid of actualiteit van de gebruikte gegevens en
berekeningen kunnen geen rechten worden ontleend. De auteur behoudt zich het
recht voor de applicatie op elk moment en zonder voorafgaande kennisgeving
te wijzigen, aan te passen of te verwijderen.

---

*Dit project is ontwikkeld met behulp van DeepSeek als AI-assistent. De
auteur heeft de actuariële logica niet volledig gevalideerd en de scenario's
niet uitvoerig getest.*
