import streamlit as st
from src.parser import BpmnParser
from src.ai_complete import AICompleter
from src.rule_engine import EthicRuleEngine
from src.ai_assistant import AIAssistant
from src.reporterpdf import PDFReportGenerator
from interface.bpmn_visualizer import visualizza_bpmn_interattivo
from src.bpmn_fixer import BpmnAutoFixer
from src.models import FUNCTIONAL_TYPES, ETHICAL_PRINCIPLES, ATOMIC_TASK_TYPES
import os
import uuid


def is_ai_enabled() -> bool:
    try:
        assistant = AIAssistant()
        return assistant.client is not None
    except Exception:
        return False


st.set_page_config(page_title="EthicBPMN Auditor", layout="wide")

if 'lang' not in st.session_state:
    st.session_state.lang = 'ITA'
if 'stage' not in st.session_state:
    st.session_state.stage = 'upload'
if 'nodes' not in st.session_state:
    st.session_state.nodes = None
if 'analysis_data' not in st.session_state:
    st.session_state.analysis_data = None
if 'bpmn_xml_raw' not in st.session_state:
    st.session_state.bpmn_xml_raw = None
if 'sid' not in st.session_state:
    st.session_state.sid = uuid.uuid4().hex[:8]
if 'ai_missing' not in st.session_state:
    st.session_state.ai_missing = False
if 'parse_warnings' not in st.session_state:
    st.session_state.parse_warnings = []

TMP_BPMN = f"temp_process_{st.session_state.sid}.bpmn"
TMP_PDF = f"report_audit_{st.session_state.sid}.pdf"
TMP_OUT = f"Annotated_process_{st.session_state.sid}.bpmn"

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
ESEMPI_ARTICOLO = {
    "P": ("shift_scheduling_P.bpmn", "RVC = 3 (C/H/M = 1/1/1) · ERI ≈ 0.12 · EPS ≈ 0.88 · STR = 1/7"),
    "P1": ("shift_scheduling_P1.bpmn", "RVC = 0 · ERI = 0.00 · EPS = 1.00 · STR = 1/7"),
    "P2": ("shift_scheduling_P2.bpmn", "RVC = 0 · ERI = 0.00 · EPS = 1.00 · STR = 1/7"),
}


def _cleanup_session_files():
    for path in (TMP_BPMN, TMP_PDF, TMP_OUT):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


translations = {
    'ITA': {
        'lang_btn': "🇬🇧 ENG",
        'title': "EthicBPMNv2: Audit Etico",
        'subtitle': "Analisi della conformità ai principi etici per processi BPMN.",
        'sidebar_header': "Configurazione",
        'upload_label': "Carica file .bpmn",
        'example_label': "Oppure prova con un esempio",
        'example_none': "— nessuno —",
        'examples': {"P": "Processo originale", "P1": "Redesign: etichette", "P2": "Redesign: attore"},
        'focus_label': "Focus Analisi (Opzionale)",
        'focus_ph': "Es: Concentrati sul rischio di discriminazione di genere...",
        'focus_help': "Scrivi qui se vuoi che l'IA presti attenzione a un aspetto specifico.",
        'btn_start': "Avvia Analisi",
        'btn_new': "Nuova Analisi",
        'sub_rev': "Revisione Profili Etici",
        'audit_sel': "Selezione Regole di Audit",
        'audit_cap': "Seleziona quali regole includere nell'analisi. Di default sono tutte attive.",
        'element': "Elemento",
        'node_sens': "Dati Sensibili (separati da virgola)",
        'node_def': "Criteri Definiti",
        'node_type': "Tipo Funzionale",
        'node_act': "Attore (lane BPMN)",
        'node_ben': "Beneficiari / Interessati (separati da virgola)",
        'node_prin': "Principi Etici",
        'node_req_rev': "Richiede Revisione Indipendente (R8)",
        'node_rev_task': "Task di Revisione Associato (ID o Nome)",
        'btn_audit': "Conferma Parametri e Genera Audit",
        'success': "Analisi Completata!",
        'viol_detail': "Dettaglio RVC",
        'viol_detail2': "Dettaglio Violazioni delle Regole",
        'no_viol': "Nessuna violazione rilevata. Il processo rispetta i criteri definiti.",
        'viol_help': "Rule Violation Count: conteggio delle violazioni.",
        'ai_header': "Analisi dell'Assistente AI",
        'reeng_header': "Proposte di Reingegnerizzazione (Modello TO-BE)",
        'export_header': "Esporta Dati",
        'btn_pdf': "Scarica Report PDF",
        'btn_bpmn': "Scarica BPMN Annotato",
        'verify_header': "Verifica Parametri Inseriti",
        'eps_label': "Punteggio EPS",
        'eri_label': "Indice ERI",
        'str_label': "Rapporto STR",
        'eps_help': "Ethical-rule Process Score = 1 - ERI. Il valore massimo è 1.00.",
        'eri_help': "Ethical Risk Index: violazioni pesate per priorità rispetto alle regole applicabili.",
        'str_help': "Sensitive Task Ratio: proporzione di task che trattano dati sensibili.",
        'na_note': "Nessuna regola è applicabile a questo processo: ERI ed EPS non sono applicabili (non significa assenza di problemi etici).",
        'ai_missing': "Assistente AI non disponibile: i task sono stati caricati senza suggerimenti. Compila le etichette etiche a mano prima di confermare.",
        'rule_prefix': "Regola",
        'rules': {
            1: "R1: Privacy",
            2: "R2: Equità",
            3: "R3: Conflitto",
            4: "R4: Responsabilità",
            5: "R5: Trasparenza",
            6: "R6: Beneficiari",
            7: "R7: Indipendenza Valutazione",
            8: "R8: Revisione Indipendente",
        }
    },
    'ENG': {
        'lang_btn': "🇮🇹 ITA",
        'title': "EthicBPMNv2: Ethical Audit",
        'subtitle': "Compliance analysis with ethical principles for BPMN processes.",
        'sidebar_header': "Configuration",
        'upload_label': "Upload .bpmn file",
        'example_label': "Or try an example",
        'example_none': "— none —",
        'examples': {"P": "Original process", "P1": "Redesign: labels", "P2": "Redesign: actor"},
        'focus_label': "Analysis Focus (Optional)",
        'focus_ph': "E.g.: Focus on gender discrimination risk...",
        'focus_help': "Write here if you want the AI to pay attention to a specific aspect.",
        'btn_start': "Start Analysis",
        'btn_new': "New Analysis",
        'sub_rev': "Ethical Profiles Review",
        'audit_sel': "Audit Rules Selection",
        'audit_cap': "Select which rules to include. Default: all active.",
        'element': "Element",
        'node_sens': "Sensitive Data (comma separated)",
        'node_def': "Defined Criteria",
        'node_type': "Functional Type",
        'node_act': "Actor (BPMN lane)",
        'node_ben': "Beneficiaries / Stakeholders (comma separated)",
        'node_prin': "Ethical Principles",
        'node_req_rev': "Requires Independent Review (R8)",
        'node_rev_task': "Associated Review Task (ID or Name)",
        'btn_audit': "Confirm Parameters and Generate Audit",
        'success': "Analysis Completed!",
        'viol_detail': "RVC Detail",
        'viol_detail2': "Rule Violations Detail",
        'no_viol': "No violations detected. The process complies with the criteria.",
        'viol_help': "Rule Violation Count: number of detected violations, visible in the panels below.",
        'ai_header': "AI Assistant Analysis",
        'reeng_header': "Re-engineering Proposals (TO-BE Model)",
        'export_header': "Export Data",
        'btn_pdf': "Download PDF Report",
        'btn_bpmn': "Download Annotated BPMN",
        'verify_header': "Verify Inserted Parameters",
        'eps_label': "EPS Score",
        'eri_label': "ERI Index",
        'str_label': "Ratio STR",
        'eps_help': "Ethical Process Score = 1 - ERI. 1.00 is maximum.",
        'eri_help': "Ethical Risk Index: priority-weighted violations over the applicable checks.",
        'str_help': "Sensitive Task Ratio: proportion of tasks that process sensitive data. It describes exposure.",
        'na_note': "No rule is applicable to this process: ERI and EPS are not applicable (this does not mean the process has no ethical issues).",
        'ai_missing': "AI assistant not available: tasks were loaded without suggestions. Fill in the ethical labels manually before confirming.",
        'rule_prefix': "Rule",
        'rules': {
            1: "R1: Privacy",
            2: "R2: Fairness",
            3: "R3: Conflict",
            4: "R4: Accountability",
            5: "R5: Transparency",
            6: "R6: Beneficiaries",
            7: "R7: Evaluation Independence",
            8: "R8: Independent Review",
        }
    }
}

T = translations[st.session_state.lang]

st.markdown("""
    <style>
        .violation-error { background-color: rgba(255, 75, 75, 0.15); border-left: 5px solid #FF4B4B; padding: 10px; border-radius: 4px; margin-bottom: 10px; }
        .violation-warning { background-color: rgba(255, 140, 0, 0.15); border-left: 5px solid #FF8C00; padding: 10px; border-radius: 4px; margin-bottom: 10px; }
        .violation-suggestion { background-color: rgba(255, 255, 0, 0.15); border-left: 5px solid #FFFF00; padding: 10px; border-radius: 4px; margin-bottom: 10px; }
    </style>
""", unsafe_allow_html=True)

with st.sidebar:
    is_lang_disabled = st.session_state.stage != 'upload'
    if st.button(T['lang_btn'], disabled=is_lang_disabled):
        st.session_state.lang = 'ENG' if st.session_state.lang == 'ITA' else 'ITA'
        st.rerun()

st.title(T['title'])
st.markdown(T['subtitle'])

with st.sidebar:
    st.header(T['sidebar_header'])
    uploaded_file = st.file_uploader(T['upload_label'], type="bpmn")

    example_key = st.selectbox(
        T['example_label'], ["", "P", "P1", "P2"],
        format_func=lambda k: T['example_none'] if k == "" else T['examples'][k],
        disabled=(st.session_state.stage != 'upload')
    )

    ai_enabled = is_ai_enabled()

    custom_focus = st.text_area(
        label=T['focus_label'],
        placeholder=T['focus_ph'],
        help=T['focus_help'],
        disabled=not ai_enabled,
    )
    if not ai_enabled:
        custom_focus = ""

    is_btn_disabled = (st.session_state.stage != 'upload') or (uploaded_file is None and not example_key)
    process_button = st.button(T['btn_start'], use_container_width=True, disabled=is_btn_disabled)

    if st.session_state.stage != 'upload':
        if st.button(T['btn_new'], use_container_width=True):
            _cleanup_session_files()
            st.session_state.clear()
            st.rerun()

if st.session_state.stage == 'upload' and process_button:
    if uploaded_file is not None or example_key:
        if uploaded_file is not None:
            raw_content = uploaded_file.read()
            st.session_state.example_key = None
        else:
            with open(os.path.join(DATA_DIR, ESEMPI_ARTICOLO[example_key][0]), "rb") as f:
                raw_content = f.read()
            st.session_state.example_key = example_key

    st.session_state.bpmn_xml_raw = raw_content.decode("utf-8", errors="replace")
    with open(TMP_BPMN, "wb") as f:
        f.write(raw_content)

    parser = BpmnParser(TMP_BPMN)
    nodes = parser.parse()
    ai_assistant = AIAssistant()
    completer = AICompleter(ai_assistant)
    da_annotare = any(n.profile is None and n.type_node in ATOMIC_TASK_TYPES for n in nodes)
    completer.complete_missing_profiles(nodes)

    st.session_state.parse_warnings = parser.warnings
    st.session_state.ai_missing = da_annotare and ai_assistant.client is None
    st.session_state.nodes = nodes
    st.session_state.stage = 'validation'
    st.rerun()

elif st.session_state.stage == 'validation':
    st.subheader(T['sub_rev'])
    if st.session_state.ai_missing:
        st.warning(T['ai_missing'])
    for w in st.session_state.parse_warnings:
        st.warning(w)

    default_type = FUNCTIONAL_TYPES[-1] if FUNCTIONAL_TYPES else "execution"

    with st.form(key="validation_form"):
        st.markdown(f"### {T['audit_sel']}")
        st.caption(T['audit_cap'])

        active_rules = []
        r_cols = st.columns(4)
        for i, (r_id, r_name) in enumerate(T['rules'].items()):
            if r_cols[i % 4].checkbox(r_name, value=True, key=f"chk_rule_{r_id}"):
                active_rules.append(r_id)

        for node in st.session_state.nodes:
            if hasattr(node, 'profile') and node.profile and node.type_node in ATOMIC_TASK_TYPES:
                st.markdown(f"### {T['element']}: `{node.name or node.id}`")
                st.caption(f"BPMN Type: {node.type_node}")

                b1, b2 = st.columns(2)
                normalized_type = str(node.profile.type or "").strip().lower()
                current_type = normalized_type if normalized_type in FUNCTIONAL_TYPES else default_type
                node.profile.type = b1.selectbox(
                    T['node_type'],
                    FUNCTIONAL_TYPES,
                    index=FUNCTIONAL_TYPES.index(current_type),
                    format_func=str.capitalize,
                    key=f"t_{node.id}"
                )
                node.profile.criteria_defined = b2.checkbox(
                    T['node_def'],
                    value=node.profile.criteria_defined,
                    key=f"cd_{node.id}"
                )

                d1, d2 = st.columns(2)
                current_principles = [str(x).strip().lower() for x in (node.profile.principles or [])]
                node.profile.principles = d1.multiselect(
                    T['node_prin'],
                    ETHICAL_PRINCIPLES,
                    default=[x for x in current_principles if x in ETHICAL_PRINCIPLES],
                    format_func=str.capitalize,
                    key=f"pr_{node.id}"
                )
                sens_text = d2.text_input(
                    T['node_sens'],
                    value=", ".join(node.profile.sensitive_data),
                    key=f"sd_{node.id}"
                )
                node.profile.sensitive_data = [x.strip() for x in sens_text.split(",") if x.strip()]

                i1, i2 = st.columns(2)
                i1.text_input(
                    T['node_act'],
                    value=node.profile.actor or "",
                    disabled=True,
                    key=f"act_{node.id}"
                )
                ben_text = i2.text_input(
                    T['node_ben'],
                    value=", ".join(node.profile.beneficiary),
                    key=f"ben_{node.id}"
                )
                node.profile.beneficiary = [x.strip() for x in ben_text.split(",") if x.strip()]

                rev1, rev2 = st.columns(2)
                node.profile.requires_review = rev1.checkbox(
                    T['node_req_rev'],
                    value=bool(getattr(node.profile, "requires_review", False)),
                    key=f"rr_{node.id}"
                )
                rev_task_val = rev2.text_input(
                    T['node_rev_task'],
                    value=getattr(node.profile, "review_task", None) or "",
                    key=f"rt_{node.id}"
                )
                node.profile.review_task = rev_task_val.strip() or None

                st.markdown("---")

        submitted = st.form_submit_button(T['btn_audit'], use_container_width=True)

    if submitted:
        engine = EthicRuleEngine(st.session_state.nodes)
        ai_assistant = AIAssistant()
        violations = engine.run_all_rules(
            active_rules=active_rules,
            lang=st.session_state.lang
        )

        active_focus = custom_focus if ai_assistant.client is not None else ""

        reengineering = ai_assistant.generate_reengineering_proposals(
            st.session_state.nodes,
            violations,
            custom_focus=active_focus,
            active_rules=active_rules,
            lang=st.session_state.lang
        )

        st.session_state.analysis_data = {
            'nodes': st.session_state.nodes,
            'violations': violations,
            'metrics': engine.calculate_eps_metrics(),
            'ai_feedback': ai_assistant.analyze_process_semantics(
                st.session_state.nodes,
                custom_focus=active_focus,
                active_rules=active_rules,
                lang=st.session_state.lang
            ),
            'reengineering': reengineering
        }
        st.session_state.stage = 'dashboard'
        st.rerun()

elif st.session_state.stage == 'dashboard' and st.session_state.analysis_data:

    js_scroll = """
    <script>
        setTimeout(function() {
            var mainContainer = window.parent.document.querySelector('[data-testid="stMain"]');
            if (mainContainer) {
                mainContainer.scrollTo({top: 0, behavior: 'smooth'});
            } else {
                window.parent.scrollTo({top: 0, behavior: 'smooth'});
            }
        }, 100);
    </script>
    """
    st.components.v1.html(js_scroll, height=0)

    data = st.session_state.analysis_data
    if st.session_state.bpmn_xml_raw:
        with open(TMP_BPMN, "w", encoding="utf-8") as f:
            f.write(st.session_state.bpmn_xml_raw)

    st.success(T['success'])
    col1, col2, col3, col4 = st.columns(4)
    m = data['metrics']
    col1.metric(T['eps_label'], "N/A" if m['eps'] is None else f"{m['eps']:.2f}", help=T['eps_help'])
    col2.metric(T['eri_label'], "N/A" if m['eri'] is None else f"{m['eri']:.2f}", help=T['eri_help'])
    col3.metric(T['viol_detail'], len(data['violations']), help=T['viol_help'])
    col4.metric(T['str_label'], "N/A" if m['str'] is None else f"{m['str']:.2f}", help=T['str_help'])
    if m['eri'] is None:
        st.warning(T['na_note'])

    st.divider()
    visualizza_bpmn_interattivo(st.session_state.bpmn_xml_raw, data['violations'])

    st.divider()
    st.subheader(T['viol_detail2'])

    v_map = {}
    for v in data['violations']:
        v_map.setdefault(v.target_node, []).append(v)

    if not v_map:
        st.success(T['no_viol'])
    else:
        for t_id, v_list in v_map.items():
            node = next((n for n in data['nodes'] if n.id == t_id), None)
            t_name = node.name if node and node.name else t_id
            st.markdown(f"#### {T['element']}: {t_name}")
            for v in v_list:
                lvl = v.level.name.upper()
                style_class = "violation-error" if lvl == "ERROR" else "violation-warning" if lvl == "WARNING" else "violation-suggestion"

                r_name_translated = T['rules'].get(v.rule_number, v.rule_name)
                display_name = r_name_translated.split(": ")[-1] if ": " in r_name_translated else r_name_translated

                st.markdown(f"""
                    <div class="{style_class}">
                        <b>{T['rule_prefix']} {v.rule_number}: {display_name}</b><br>
                        <small>{v.message}</small>
                    </div>
                """, unsafe_allow_html=True)

    st.divider()
    cl, cr = st.columns([3, 1])
    with cl:
        st.subheader(T['ai_header'])
        st.info(data['ai_feedback'])
        st.subheader(T['reeng_header'])
        st.success(data.get('reengineering', "N/A"))

    with cr:
        st.subheader(T['export_header'])
        reeng_text = data.get('reengineering', "N/A")
        PDFReportGenerator.generate_pdf(data['violations'], data['ai_feedback'], data['metrics'], data['nodes'], reeng_text, TMP_PDF, lang=st.session_state.lang)
        pdf_filename = ("Ethical_Audit_Report_EthicBPMN.pdf"
            if st.session_state.lang == "ENG"
            else "Analisi_Etica_EthicBPMN.pdf"
        )
        with open(TMP_PDF, "rb") as f:
            st.download_button(T['btn_pdf'], f, pdf_filename, use_container_width=True)
            
        BpmnAutoFixer.generate_fixed_bpmn(TMP_BPMN, data['nodes'], TMP_OUT)
        with open(TMP_OUT, "rb") as f:
            st.download_button(T['btn_bpmn'], f, "Annotated_process.bpmn", use_container_width=True)

    st.divider()
    with st.expander(T['verify_header'], expanded=False):
        for node in data['nodes']:
            if node.profile:
                st.markdown(f"#### {T['element']}: `{node.name or node.id}`")
                v1, v2, v3 = st.columns(3)
                type_disp = str(node.profile.type).capitalize() if node.profile.type else "N/A"
                prin_disp = ", ".join([str(x).capitalize() for x in (node.profile.principles or [])]) or "N/A"
                rev_disp = f"{'Yes' if getattr(node.profile, 'requires_review', False) else 'No'} ({getattr(node.profile, 'review_task', None) or 'N/A'})"
                v1.write(f"**{T['node_act']}:** {node.profile.actor or 'N/A'} | **{T['node_ben']}:** {', '.join(node.profile.beneficiary) or 'N/A'}")
                v2.write(f"**{T['node_type']}:** {type_disp} | **{T['node_prin']}:** {prin_disp}")
                v3.write(f"**{T['node_req_rev']}:** {rev_disp}")