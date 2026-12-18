# src/ai_assistant.py
# ==============================================================================
# MODULO AI DI SUPPORTO (DISATTIVATO PER DEFAULT)
# Per attivare l'assistente AI con GroqCloud:
# 1. Inserisci la tua API key in OPENAI_API_KEY (nel file .env).
# 2. Decommenta gli import e i blocchi contrassegnati con [ENABLE AI].
# Nota: il modulo AI svolge solo funzione di supporto (analisi qualitativa e
# proposte di reingegnerizzazione) e non altera la verifica deterministica.
# ==============================================================================
# SUPPORT AI MODULE (DISABLED BY DEFAULT)
# To enable the AI assistant with GroqCloud:
# 1. Add your API key to OPENAI_API_KEY (in the .env file).
# 2. Uncomment the imports and blocks marked with [ENABLE AI].
# Note: the AI module serves only a supporting role (qualitative analysis and
# re-engineering proposals) and does not alter deterministic verification.
# ==============================================================================

# [ENABLE AI] import os
# [ENABLE AI] from dotenv import load_dotenv
# [ENABLE AI] from openai import OpenAI
# [ENABLE AI] import streamlit as st
from src.models import BpmnNode


class AIAssistant:
    def __init__(self):
        self.api_key = None
        self.client = None

        # [ENABLE AI] load_dotenv(override=True)
        # [ENABLE AI] try:
        # [ENABLE AI]     self.api_key = st.secrets.get("OPENAI_API_KEY")
        # [ENABLE AI] except Exception:
        # [ENABLE AI]     pass
        # [ENABLE AI] if not self.api_key:
        # [ENABLE AI]     self.api_key = os.getenv("OPENAI_API_KEY")
        # [ENABLE AI] if self.api_key:
        # [ENABLE AI]     self.client = OpenAI(
        # [ENABLE AI]         api_key=self.api_key,
        # [ENABLE AI]         base_url="https://api.groq.com/openai/v1"
        # [ENABLE AI]     )

    def _get_active_rule_names(self, active_rules: list, lang: str = "ITA") -> str:
        """Traduce gli ID delle regole nei concetti etici corrispondenti per il prompt LLM."""
        if lang == "ITA":
            rule_map = {
                1: "Privacy e Dati Sensibili",
                2: "Equità e Antidiscriminazione",
                3: "Prevenzione del Conflitto di Interessi",
                4: "Accountability e Responsabilità",
                5: "Trasparenza e Spiegabilità",
                6: "Identificazione dei Beneficiari",
                7: "Indipendenza Organizzativa nella Valutazione",
                8: "Revisione Indipendente dei Task Critici",
            }
            if not active_rules or len(active_rules) == len(rule_map):
                return "Tutti i principi etici del framework (Privacy, Equità, Conflitto di Interessi, Responsabilità, Trasparenza, Identificazione dei Beneficiari, Indipendenza nella Valutazione, Revisione Indipendente)."
        else:
            rule_map = {
                1: "Privacy and Sensitive Data",
                2: "Fairness and Anti-discrimination",
                3: "Prevention of Conflict of Interest",
                4: "Accountability and Responsibility",
                5: "Transparency and Explainability",
                6: "Beneficiary Identification",
                7: "Organizational Independence in Evaluation",
                8: "Independent Review of Critical Tasks",
            }
            if not active_rules or len(active_rules) == len(rule_map):
                return "All ethical principles of the framework (Privacy, Fairness, Conflict of Interest, Accountability, Transparency, Beneficiary Identification, Evaluation Independence, Independent Review)."
        selections = [rule_map[r] for r in active_rules if r in rule_map]
        return ", ".join(selections)

    def _format_node_summary(self, node: BpmnNode, lang: str = "ITA") -> str:
        node_label = "Nodo" if lang == "ITA" else "Node"
        type_label = "Tipo" if lang == "ITA" else "Type"
        summary_line = f"- {node_label}: {node.name} ({type_label}: {node.type_node})"
        if hasattr(node, 'profile') and node.profile:
            p = node.profile
            req_rev = getattr(p, "requires_review", False)
            rev_task = getattr(p, "review_task", None)
            if lang == "ITA":
                summary_line += (
                    f" -> [Funzione: {p.type}, Attore: {p.actor}, Beneficiari: {p.beneficiary}, "
                    f"Principi: {p.principles}, Sensibili: {p.sensitive_data}, Criteri definiti: {p.criteria_defined}, "
                    f"Richiede revisione: {req_rev}, Task revisione: {rev_task}]"
                )
            else:
                summary_line += (
                    f" -> [Function: {p.type}, Actor: {p.actor}, Beneficiaries: {p.beneficiary}, "
                    f"Principles: {p.principles}, Sensitive: {p.sensitive_data}, Criteria defined: {p.criteria_defined}, "
                    f"Requires review: {req_rev}, Review task: {rev_task}]"
                )
        return summary_line

    def analyze_process_semantics(self, nodes: list[BpmnNode], custom_focus: str = "", active_rules: list = None, lang: str = "ITA") -> str:
        if not self.client:
            return (
                "Modulo AI disattivato o chiave API GroqCloud non configurata. Aggiungi la chiave e decommenta il modulo AI per abilitarlo."
                if lang == "ITA"
                else "AI module disabled or GroqCloud API key not configured. Add the key and uncomment the AI module to enable it."
            )

        process_summary = (
            "Analizza questo processo BPMN per potenziali bias etici:\n"
            if lang == "ITA"
            else "Analyze this BPMN process for potential ethical biases:\n"
        )
        for node in nodes:
            process_summary += self._format_node_summary(node, lang=lang) + "\n"

        scope_text = self._get_active_rule_names(active_rules, lang=lang)

        if lang == "ITA":
            active_rules_summary = "SCOPE DI AUDIT (REGOLE DA CONTROLLARE):\nL'analisi deve limitarsi ESCLUSIVAMENTE a queste tematiche:\n- " + "\n- ".join(scope_text.split(", "))
            focus_instruction = ""
            if custom_focus.strip():
                focus_instruction = f"\nDIRETTIVA DELL'UTENTE: L'utente ha richiesto di concentrare l'analisi specificamente su questo aspetto: '{custom_focus}'. Assicurati di dare massima priorità a questa tematica nella tua risposta.\n"

            prompt = f"""
            Sei un Auditor che analizza i principi etici dei processi aziendali (BPMN).
            Analizza le caratteristiche, i nomi e i tipi dei seguenti task.
            Ricerca potenziali rischi etici valutando: {active_rules_summary}
            {focus_instruction}

            Fornisci un suggerimento breve (max 200 parole).
            {process_summary}
            """
        else:
            active_rules_summary = "AUDIT SCOPE (RULES TO CHECK):\nThe analysis must be LIMITED to these topics:\n- " + "\n- ".join(scope_text.split(", "))
            focus_instruction = ""
            if custom_focus.strip():
                focus_instruction = f"\nUSER DIRECTIVE: The user has requested to focus the analysis specifically on this aspect: '{custom_focus}'. Ensure you give maximum priority to this theme in your response.\n"

            prompt = f"""
            You are an Auditor analyzing the ethical principles of business processes (BPMN).
            Analyze the characteristics, names, and types of the following tasks.
            Search for potential ethical risks by evaluating: {active_rules_summary}
            {focus_instruction}
            Provide a brief suggestion (max 200 words).
            {process_summary}
            """

        # [ENABLE AI] try:
        # [ENABLE AI]     response = self.client.chat.completions.create(
        # [ENABLE AI]         model="llama-3.1-8b-instant",
        # [ENABLE AI]         messages=[{"role": "user", "content": prompt}],
        # [ENABLE AI]         temperature=0.4
        # [ENABLE AI]     )
        # [ENABLE AI]     return response.choices[0].message.content.strip()
        # [ENABLE AI] except Exception as e:
        # [ENABLE AI]     return f"Errore: {str(e)}" if lang == "ITA" else f"Error: {str(e)}"
        return (
            "Modulo AI commentato: decommenta la chiamata API in src/ai_assistant.py per ottenere l'analisi semantica."
            if lang == "ITA"
            else "AI module commented out: uncomment the API call in src/ai_assistant.py to run semantic analysis."
        )

    def generate_reengineering_proposals(self, nodes: list, violations: list, custom_focus: str = "", active_rules: list = None, lang: str = "ITA") -> str:
        """Genera una proposta di reingegnerizzazione (modello TO-BE) basata sulle violazioni."""
        if not self.client:
            return (
                "Modulo AI disattivato o chiave API GroqCloud non configurata. Aggiungi la chiave e decommenta il modulo AI per abilitarlo."
                if lang == "ITA"
                else "AI module disabled or GroqCloud API key not configured. Add the key and uncomment the AI module to enable it."
            )

        if not violations:
            if lang == "ITA":
                return "**Il processo è già ottimizzato!**\nNon sono state rilevate violazioni strutturali o parametriche."
            else:
                return "**The process is already optimized!**\nNo structural or parametric violations were detected."

        process_summary = "STRUTTURA DEL PROCESSO (AS-IS):\n" if lang == "ITA" else "PROCESS STRUCTURE (AS-IS):\n"
        for node in nodes:
            process_summary += self._format_node_summary(node, lang=lang) + "\n"

        violations_summary = "CRITICITÀ RILEVATE DAL RULE ENGINE:\n" if lang == "ITA" else "CRITICALITIES DETECTED BY THE RULE ENGINE:\n"
        for v in violations:
            if lang == "ITA":
                violations_summary += f"- Regola {v.rule_number} ({v.rule_name}) violata sul task '{v.target_node}': {v.message}\n"
            else:
                violations_summary += f"- Rule {v.rule_number} ({v.rule_name}) violated on task '{v.target_node}': {v.message}\n"

        scope_text = self._get_active_rule_names(active_rules, lang=lang)

        if lang == "ITA":
            active_rules_summary = "SCOPE DI AUDIT (REGOLE DA RISOLVERE):\nLe tue proposte devono coprire ESCLUSIVAMENTE queste tematiche:\n- " + "\n- ".join(scope_text.split(", "))
            focus_instruction = f"\nDIRETTIVA DELL'UTENTE: Durante la riprogettazione, tieni in altissima considerazione questo focus: '{custom_focus}'.\n" if custom_focus.strip() else ""

            prompt = f"""
            Sei un Senior Business Process Engineer e un esperto di Etica dell'AI Act.
            Il seguente processo aziendale presenta alcune violazioni etiche.
            {process_summary}
            {violations_summary}
            {focus_instruction}
            Scrivi una "Proposta di Reingegnerizzazione (Modello TO-BE)" rivolta al Process Owner.
            Suggerisci CONCRETAMENTE come ridisegnare il BPMN per risolvere i problemi relativamente a {active_rules_summary}
            (es. "aggiungere un User Task di revisione umana", ecc.).
            Sii schematico, professionale e usa elenchi puntati. Max 250 parole.
            """
        else:
            active_rules_summary = "AUDIT SCOPE (RULES TO RESOLVE):\nYour proposals must EXCLUSIVELY cover these themes:\n- " + "\n- ".join(scope_text.split(", "))
            focus_instruction = f"\nUSER DIRECTIVE: During redesign, give high consideration to this specific focus: '{custom_focus}'.\n" if custom_focus.strip() else ""

            prompt = f"""
            You are a Senior Business Process Engineer and an AI Act Ethics expert.
            The following business process presents some ethical violations.
            {process_summary}
            {violations_summary}
            {focus_instruction}
            Write a "Re-engineering Proposal (TO-BE Model)" addressed to the Process Owner.
            Suggest CONCRETELY how to redesign the BPMN to solve problems related to {active_rules_summary}
            (e.g., "add a human review User Task", etc.).
            Be schematic, professional, business-oriented and use bullet points. Max 250 words.
            """

        # [ENABLE AI] try:
        # [ENABLE AI]     response = self.client.chat.completions.create(
        # [ENABLE AI]         model="llama-3.1-8b-instant",
        # [ENABLE AI]         messages=[{"role": "user", "content": prompt}],
        # [ENABLE AI]         temperature=0.4
        # [ENABLE AI]     )
        # [ENABLE AI]     return response.choices[0].message.content.strip()
        # [ENABLE AI] except Exception as e:
        # [ENABLE AI]     return f"Errore: {str(e)}" if lang == "ITA" else f"Error: {str(e)}"
        return (
            "Modulo AI commentato: decommenta la chiamata API in src/ai_assistant.py per generare proposte di reingegnerizzazione."
            if lang == "ITA"
            else "AI module commented out: uncomment the API call in src/ai_assistant.py to generate re-engineering proposals."
        )