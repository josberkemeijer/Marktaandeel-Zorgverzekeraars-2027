# ---------------------------------------------------------
# 9. PDF-export
# ---------------------------------------------------------
st.markdown("---")
st.subheader("📄 Exporteer resultaten")

col_pdf, col_info = st.columns([1, 2])


def _hex(code: str):
    """Veilige hex-kleur voor reportlab."""
    return colors.HexColor(code)


def build_pdf(
    resultaat: pd.DataFrame,
    fig_share: go.Figure,
    fig_mut: go.Figure,
    params: dict,
    grootste_winnaar: pd.Series,
    grootste_verliezer: pd.Series,
    fusie_tekst: str,
) -> bytes:
    """Bouw een PDF-rapport met KPI's, grafieken en detailtabel."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Zorgverzekeraars Marktaandeel Model 2027",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Kop", fontSize=20, leading=24,
        textColor=_hex("#0c4a6e"), spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="Sub", fontSize=12, leading=15,
        textColor=_hex("#0369a1"), spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="Klein", fontSize=9, leading=12,
        textColor=_hex("#334155"),
    ))
    styles.add(ParagraphStyle(
        name="Fusie", fontSize=9, leading=12,
        textColor=_hex("#78350f"),
        backColor=_hex("#fef3c7"),
        borderPadding=6,
        spaceBefore=6,
        spaceAfter=6,
    ))

    story = []

    # --- Titel ---
    story.append(Paragraph("Zorgverzekeraars Marktaandeel Model 2027", styles["Kop"]))
    story.append(Paragraph(
        f"Rapport gegenereerd op {datetime.now().strftime('%d-%m-%Y %H:%M')}",
        styles["Klein"],
    ))
    story.append(Spacer(1, 0.4 * cm))

    # --- Fusie-toelichting ---
    if fusie_tekst:
        story.append(Paragraph(fusie_tekst, styles["Fusie"]))
        story.append(Spacer(1, 0.3 * cm))

    # --- KPI-samenvatting ---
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

    # --- Grafieken (alleen als kaleido beschikbaar is) ---
    if KALEIDO_OK:
        story.append(Paragraph("Marktaandelen 2026 vs. 2027", styles["Sub"]))
        try:
            img_share = fig_share.to_image(format="png", width=900, height=500, scale=2)
            story.append(RLImage(io.BytesIO(img_share), width=17 * cm, height=9.4 * cm))
        except Exception as e:
            story.append(Paragraph(f"(Grafiek kon niet worden ingesloten: {e})", styles["Klein"]))
        story.append(Spacer(1, 0.4 * cm))

        story.append(Paragraph("Netto-mutatie verzekerden", styles["Sub"]))
        try:
            img_mut = fig_mut.to_image(format="png", width=900, height=500, scale=2)
            story.append(RLImage(io.BytesIO(img_mut), width=17 * cm, height=9.4 * cm))
        except Exception as e:
            story.append(Paragraph(f"(Grafiek kon niet worden ingesloten: {e})", styles["Klein"]))
        story.append(Spacer(1, 0.4 * cm))
    else:
        story.append(Paragraph(
            "Grafieken zijn niet ingesloten (kaleido niet geïnstalleerd). "
            "Installeer kaleido voor grafieken in de PDF.",
            styles["Klein"],
        ))
        story.append(Spacer(1, 0.3 * cm))

    # --- Detailtabel ---
    story.append(Paragraph("Detailoverzicht per concern", styles["Sub"]))
    tabel_kolommen = [
        "Concern", "Verz. 2026", "Verz. 2027", "Aandeel 2026",
        "Aandeel 2027", "Δ %-pt", "Netto mutatie",
    ]
    header = tabel_kolommen
    rows = [header]
    for _, r in resultaat.iterrows():
        rows.append([
            str(r["Concern"]),
            nl_int(r["Verzekerden_2026"]),
            nl_int(r["Verzekerden_2027"]),
            f"{r['Marktaandeel_2026']:.2f}%",
            f"{r['Marktaandeel_2027']:.2f}%",
            f"{r['Verschil_Procentpunt']:+.2f}",
            f"{r['Netto_Mutatie']:+,}",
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

    # --- Voettekst ---
    story.append(Paragraph(
        "Model: Multinomial Logit met gewogen effectieve premie, service-score en bekendheid. "
        "Resultaten zijn indicatief en geen beleggings- of verzekeringsadvies.",
        styles["Klein"],
    ))

    doc.build(story)
    return buffer.getvalue()


# PDF-download-knop
with col_pdf:
    if not REPORTLAB_OK:
        st.warning(
            "PDF-export niet beschikbaar: installeer `reportlab` "
            "(`pip install reportlab`) en herstart de app."
        )
    else:
        fusie_tekst_pdf = ""
        if fusie_vgz_onvz:
            fusie_tekst_pdf = (
                f"ONVZ is per 1-1-2027 opgegaan in VGZ. Voor een zuivere vergelijking zijn de "
                f"2026-cijfers van ONVZ ({nl_int(onvz_deelportefeuille)} verzekerden) bij VGZ "
                f"opgeteld. ONVZ verschijnt daarom niet als aparte speler."
            )

        pdf_bytes = build_pdf(
            resultaat=resultaat,
            fig_share=fig_share,
            fig_mut=fig_mut,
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
    st.caption(
        "Het PDF-rapport bevat de KPI-samenvatting, de fusie-toelichting, "
        "de grafieken (indien `kaleido` is geïnstalleerd) en de volledige detailtabel."
    )

# ---------------------------------------------------------
# 10. Voettekst met klikbare modeltoelichting
# ---------------------------------------------------------
st.markdown("---")

with st.popover("ℹ️ Over het model — klik voor toelichting", use_container_width=False):
    st.markdown("""
### Hoe werkt het model?

Het model simuleert de verschuiving van marktaandelen tussen zorgverzekeraars in 2027
met behulp van een **Multinomial Logit (MNL)**-keuzemodel.

**Stap 1 — Effectieve premie**
Per verzekeraar wordt een gewogen gemiddelde premie berekend op basis van de slider
*Focus op budgetpolis vs. hoofdpolis*:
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
De kans dat een overstapper voor verzekeraar *i* kiest is de softmax van de utility's.

**Stap 4 — Eindstand 2027**
`Verzekerden_2027 = blijvers + instroom`

### Belangrijke aannames en beperkingen
- **ONVZ is bij een actieve fusie in beide jaren bij VGZ opgeteld** — anders zou de
  vergelijking 2026 vs. 2027 vertekend zijn door de fusie in plaats van door gedrag.
- **MNL veronderstelt IIA** (onafhankelijkheid van irrelevante alternatieven). In
  werkelijkheid kunnen VGZ en ONVZ als bijna-identiek worden gezien; een nested logit
  zou realistischer zijn.
- **Bekendheid = log(omvang)** is een proxy. Regionale merken met sterke naamsbekendheid
  (bv. DSW) worden mogelijk onderschat.
- **Eén vaste β voor alle overstappers** — in werkelijkheid bestaan er segmenten
  (prijsjagers vs. merklojaal). Een latent-class model zou dat oplossen.
- **Geen dynamisch evenwicht**: verzekeraars reageren niet op marktaandeelverlies met
  nieuwe premie-aanpassingen. Het model is een **eenmalige snapshot**.
- **Churn is deels deterministisch**: de extra ONVZ-churn en het schrik-effect worden
  lineair opgeteld. In werkelijkheid is churn probabilistisch en pad-afhankelijk.

### Conclusie
Het model is **geschikt voor scenarioverkenning en communicatie**, niet voor precieze
voorspellingen. Leef de uitkomsten als **indicatief**.
""")

st.caption(
    "Model: Multinomial Logit met gewogen effectieve premie, service-score en bekendheid. "
    "Resultaten zijn indicatief en geen beleggings- of verzekeringsadvies."
)
