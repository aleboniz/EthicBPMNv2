# src/reporterpdf.py
from fpdf import FPDF
from datetime import datetime
from zoneinfo import ZoneInfo


class PDFReportGenerator:
    @staticmethod
    def generate_pdf(violations, ai_feedback, metrics, nodes, reengineering_proposals, output_path="report_audit.pdf", lang="ITA"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        T = {
            'ITA': {
                'title': "EthicBPMN Audit Report",
                'gen_date': "Report generato il:",
                'sec_1': "1. Valutazione Sintetica",
                'kpi_eps': "PUNTEGGIO EPS",
                'kpi_eri': "INDICE ERI",
                'kpi_rvc': "VIOLAZIONI (RVC)",
                'kpi_str': "RAPPORTO STR",
                'kpi_eps_sub': "Sicurezza / Conformita",
                'kpi_eri_sub': "Rischio etico medio",
                'kpi_str_sub': "Task sensibili esposti",
                'kpi_na_sub': "Non applicabile (N/A)",
                'kpi_note': "Nota: EPS = 1 - ERI sui task valutabili; RVC indica il totale violazioni (C/H/M: Critiche / Alte / Medie).",
                'sec_2': "2. Dettaglio Profilazione Task",
                'sec_3': "3. Analisi Violazioni Rilevate",
                'sec_4': "4. Parere dell'Assistente AI",
                'sec_5': "5. Proposte di Reingegnerizzazione (Modello TO-BE)",
                'violations': "VIOLAZIONI",
                'task': "TASK",
                'type': "Tipo Funzionale",
                'actor': "Attore (lane)",
                'ben': "Beneficiari",
                'prin': "Principi Etici",
                'sens': "Dati Sensibili",
                'def': "Criteri Definiti",
                'req_rev': "Revisione (R8)",
                'rev_task': "Task Revisione",
                'no_viol': "Nessuna violazione rilevata.",
                'elem': "Elemento",
                'msg': "Messaggio",
                'yes': "SI",
                'no': "NO"
            },
            'ENG': {
                'title': "EthicBPMN Audit Report",
                'gen_date': "Report generated on:",
                'sec_1': "1. Summary Assessment",
                'kpi_eps': "EPS SCORE",
                'kpi_eri': "ERI INDEX",
                'kpi_rvc': "VIOLATIONS (RVC)",
                'kpi_str': "STR RATIO",
                'kpi_eps_sub': "Safety / Compliance",
                'kpi_eri_sub': "Mean ethical risk",
                'kpi_str_sub': "Exposed sensitive tasks",
                'kpi_na_sub': "Not applicable (N/A)",
                'kpi_note': "Note: EPS = 1 - ERI over applicable tasks; RVC shows total violations (C/H/M: Critical / High / Medium).",
                'sec_2': "2. Task Profiling Detail",
                'sec_3': "3. Detected Violations Analysis",
                'sec_4': "4. AI Assistant Opinion",
                'sec_5': "5. Re-engineering Proposals (TO-BE Model)",
                'violations': "VIOLATIONS",
                'task': "TASK",
                'type': "Functional Type",
                'actor': "Actor (lane)",
                'ben': "Beneficiaries",
                'prin': "Ethical Principles",
                'sens': "Sensitive Data",
                'def': "Defined Criteria",
                'req_rev': "Review (R8)",
                'rev_task': "Review Task",
                'no_viol': "No violations detected.",
                'elem': "Element",
                'msg': "Message",
                'yes': "YES",
                'no': "NO"
            }
        }[lang]

        PRIMARY_BLUE = (20, 40, 80)
        LIGHT_BLUE = (235, 240, 245)
        TEXT_DARK = (33, 37, 41)
        BG_LIGHT = (248, 249, 250)

        def fmt_metric(value):
            if value is None:
                return "N/A"
            if isinstance(value, float):
                return f"{value:.2f}"
            return str(value)

        replacements = {
            "\u2019": "'",
            "\u2018": "'",
            "\u201c": '"',
            "\u201d": '"',
            "\u2013": "-",
            "\u2014": "-",
            "\u2192": "->",
            "\u2026": "...",
        }

        def clean(text):
            if text is None:
                return "N/A"
            s = str(text).replace("**", "").replace("###", "").replace("#", "").replace("+ ", "- ")
            for src_ch, dst_ch in replacements.items():
                s = s.replace(src_ch, dst_ch)
            return s.encode('latin-1', 'replace').decode('latin-1')

        # Intestazione principale
        pdf.set_fill_color(*PRIMARY_BLUE)
        pdf.rect(0, 0, 210, 40, 'F')
        pdf.set_font("Arial", "B", 22)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 20, clean(T['title']), ln=True, align='C')
        pdf.set_font("Arial", "", 10)

        tz_italy = ZoneInfo("Europe/Rome")
        date_str = datetime.now(tz_italy).strftime('%d/%m/%Y %H:%M:%S')
        pdf.cell(0, 5, clean(f"{T['gen_date']} {date_str}"), ln=True, align='C')
        pdf.ln(20)

        # Sezione 1: Valutazione Sintetica (4 Card KPI)
        pdf.set_text_color(*TEXT_DARK)
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, clean(T['sec_1']), ln=True)
        pdf.ln(2)

        margin_x = 10
        total_w = 190
        gap = 3.5
        card_w = (total_w - gap * 3) / 4
        card_h = 34
        y_top = pdf.get_y()

        num_violations = len(violations) if violations else 0
        rvc_c = metrics.get('rvc_c', 0)
        rvc_h = metrics.get('rvc_h', 0)
        rvc_m = metrics.get('rvc_m', 0)

        eps_val = metrics.get('eps')
        eri_val = metrics.get('eri')
        str_val = metrics.get('str')

        cards = [
            {
                "label": T['kpi_eps'],
                "value": fmt_metric(eps_val),
                "sub": T['kpi_na_sub'] if eps_val is None else T['kpi_eps_sub'],
                "accent": (25, 135, 84) if (isinstance(eps_val, (int, float)) and eps_val >= 0.8) else ((20, 40, 80) if eps_val is not None else (130, 135, 140)),
            },
            {
                "label": T['kpi_eri'],
                "value": fmt_metric(eri_val),
                "sub": T['kpi_na_sub'] if eri_val is None else T['kpi_eri_sub'],
                "accent": (220, 53, 69) if (isinstance(eri_val, (int, float)) and eri_val >= 0.5) else ((218, 165, 32) if (isinstance(eri_val, (int, float)) and eri_val > 0) else ((25, 135, 84) if eri_val == 0 else (130, 135, 140))),
            },
            {
                "label": T['kpi_rvc'],
                "value": str(num_violations),
                "sub": f"C/H/M: {rvc_c}/{rvc_h}/{rvc_m}",
                "accent": (220, 53, 69) if num_violations > 0 else (25, 135, 84),
            },
            {
                "label": T['kpi_str'],
                "value": fmt_metric(str_val),
                "sub": T['kpi_na_sub'] if str_val is None else T['kpi_str_sub'],
                "accent": (218, 165, 32) if (isinstance(str_val, (int, float)) and str_val > 0) else ((20, 40, 80) if str_val is not None else (130, 135, 140)),
            },
        ]

        for idx, card in enumerate(cards):
            x = margin_x + idx * (card_w + gap)
            r, g, b = card["accent"]

            pdf.set_fill_color(*BG_LIGHT)
            pdf.set_draw_color(210, 215, 222)
            pdf.rect(x, y_top, card_w, card_h, 'FD')

            pdf.set_fill_color(r, g, b)
            pdf.rect(x, y_top, card_w, 3, 'F')

            pdf.set_xy(x, y_top + 5)
            pdf.set_font("Arial", "B", 7.5)
            pdf.set_text_color(90, 98, 106)
            pdf.cell(card_w, 4, clean(card["label"]), align='C')

            pdf.set_xy(x, y_top + 11)
            pdf.set_font("Arial", "B", 15)
            pdf.set_text_color(r, g, b)
            pdf.cell(card_w, 9, clean(card["value"]), align='C')

            pdf.set_xy(x + 1, y_top + 22)
            pdf.set_font("Arial", "I", 7.5)
            pdf.set_text_color(100, 105, 112)
            pdf.cell(card_w - 2, 5, clean(card["sub"]), align='C')

        pdf.set_y(y_top + card_h + 3)
        pdf.set_x(margin_x)
        pdf.set_font("Arial", "I", 8)
        pdf.set_text_color(100, 105, 112)
        pdf.multi_cell(total_w, 4, clean(T['kpi_note']))
        pdf.ln(5)

        # Sezione 2: Dettaglio Profilazione Task
        pdf.set_text_color(*TEXT_DARK)
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, clean(T['sec_2']), ln=True)

        for node in nodes:
            p = node.profile
            if p:
                if pdf.get_y() > 250:
                    pdf.add_page()

                pdf.set_fill_color(*LIGHT_BLUE)
                pdf.set_font("Arial", "B", 10)
                pdf.set_text_color(*PRIMARY_BLUE)
                pdf.cell(0, 8, clean(f"  {T['task']}: {node.name or node.id}"), ln=True, fill=True)

                pdf.set_text_color(*TEXT_DARK)
                pdf.set_font("Arial", "", 9)
                pdf.ln(2)

                col_w = 90
                type_label = str(p.type).capitalize() if p.type else "N/A"
                principles_label = ", ".join([str(x).capitalize() for x in (p.principles or [])]) or "N/A"
                ben_label = ", ".join(p.beneficiary) or "N/A"
                sens_label = ", ".join(p.sensitive_data) or "N/A"
                req_rev_label = T['yes'] if getattr(p, "requires_review", False) else T['no']
                rev_task_label = getattr(p, "review_task", None) or "N/A"

                pdf.set_x(15)
                pdf.cell(col_w, 5, clean(f"- {T['type']}: {type_label}"))
                pdf.cell(col_w, 5, clean(f"- {T['actor']}: {p.actor or 'N/A'}"), ln=True)

                pdf.set_x(15)
                pdf.cell(col_w, 5, clean(f"- {T['ben']}: {ben_label}"))
                pdf.cell(col_w, 5, clean(f"- {T['def']}: {T['yes'] if p.criteria_defined else T['no']}"), ln=True)

                pdf.set_x(15)
                pdf.cell(col_w, 5, clean(f"- {T['prin']}: {principles_label}"))
                pdf.cell(col_w, 5, clean(f"- {T['sens']}: {sens_label}"), ln=True)

                pdf.set_x(15)
                pdf.cell(col_w, 5, clean(f"- {T['req_rev']}: {req_rev_label}"))
                pdf.cell(col_w, 5, clean(f"- {T['rev_task']}: {rev_task_label}"), ln=True)

                pdf.ln(2)
                pdf.set_draw_color(200, 200, 200)
                pdf.line(10, pdf.get_y(), 200, pdf.get_y())
                pdf.ln(2)

        # Sezione 3: Analisi Violazioni Rilevate
        pdf.ln(5)
        pdf.set_font("Arial", "B", 14)
        pdf.set_text_color(*TEXT_DARK)
        pdf.cell(0, 10, clean(T['sec_3']), ln=True)

        if not violations:
            pdf.set_font("Arial", "I", 11)
            pdf.cell(0, 10, clean(T['no_viol']), ln=True)
        else:
            for v in violations:
                nome_leggibile = v.target_node
                if nodes:
                    for nodo in nodes:
                        if nodo.id == v.target_node:
                            if nodo.name and nodo.name.strip():
                                nome_leggibile = nodo.name
                            break

                lvl = v.level.name.upper() if hasattr(v.level, 'name') else str(v.level).upper()
                if "ERROR" in lvl:
                    pdf.set_text_color(220, 53, 41)
                elif "WARNING" in lvl:
                    pdf.set_text_color(255, 69, 0)
                elif "SUGGESTION" in lvl:
                    pdf.set_text_color(218, 165, 32)
                else:
                    pdf.set_text_color(0, 0, 0)

                pdf.set_font("Arial", "B", 10)
                pdf.cell(0, 7, clean(f" {lvl}: {v.rule_name}"), ln=True)
                pdf.set_font("Arial", "", 9)
                pdf.set_text_color(50, 50, 50)

                testo_dettaglio = f" {T['elem']}: {nome_leggibile}\n {T['msg']}: {v.message}"
                pdf.multi_cell(0, 5, clean(testo_dettaglio), border="L")
                pdf.ln(3)

        # Sezione 4: Parere dell'Assistente AI
        pdf.ln(5)
        pdf.set_fill_color(240, 240, 240)
        pdf.set_font("Arial", "B", 14)
        pdf.set_text_color(*TEXT_DARK)
        pdf.cell(0, 10, clean(T['sec_4']), ln=True, fill=True)
        pdf.set_font("Arial", "", 10)
        pdf.multi_cell(0, 6, clean(ai_feedback))

        # Sezione 5: Proposte di Reingegnerizzazione
        pdf.ln(8)
        pdf.set_fill_color(230, 245, 230)
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, clean(T['sec_5']), ln=True, fill=True)
        pdf.set_font("Arial", "", 10)
        pdf.ln(2)
        pdf.multi_cell(0, 6, clean(reengineering_proposals))

        pdf.output(output_path)