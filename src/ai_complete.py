# src/ai_complete.py
# ==============================================================================
# MODULO AI DI COMPLETAMENTO INIZIALE (DISATTIVATO PER DEFAULT)
# Per attivare il suggerimento automatico dei parametri etici:
# 1. Configura la chiave API come definito in src/ai_assistant.py.
# 2. Decommenta i blocchi contrassegnati con [ATTIVA AI].
# Nota: anche in modalita' AI disattivata, i task atomici privi di profilo
# ricevono un TaskProfile iniziale con l'attore BPMN per la compilazione
# manuale da parte del designer.
# ==============================================================================

# [ATTIVA AI] import re
# [ATTIVA AI] import json
# [ATTIVA AI] from src.models import FUNCTIONAL_TYPES, ETHICAL_PRINCIPLES
from src.models import TaskProfile, ATOMIC_TASK_TYPES


class AICompleter:
    def __init__(self, ai_assistant):
        self.client = getattr(ai_assistant, "client", None)

    def complete_missing_profiles(self, nodes: list):
        for node in nodes:
            if node.type_node not in ATOMIC_TASK_TYPES:
                continue  # eventi, gateway e sottoprocessi non vengono annotati (Sez. 6.1)

            if node.profile is not None:
                print(f"Skipping '{node.name}': Profilo già presente nell'XML (validazione manuale).")
                continue

            suggested_actor = node.lane if node.lane else node.pool  # l'attore e' la lane del task (Sez. 6)

            # [ATTIVA AI] name_lower = node.name.lower()
            # [ATTIVA AI] sensitive_keywords = [
            # [ATTIVA AI]     "cv", "curriculum", "identit", "passport", "document", "id_check", "birth", "anagraf",
            # [ATTIVA AI]     "salary", "stipendio", "ral", "busta_paga", "finanz", "bank", "iban", "contract",
            # [ATTIVA AI]     "softskill", "assessment", "psyc", "personality", "attitudinal", "comportament", "tratti",
            # [ATTIVA AI]     "health", "sanitari", "biometric", "facial", "voice", "audio_analysis", "medical",
            # [ATTIVA AI]     "religion", "political", "union", "disability", "categoria_protetta",
            # [ATTIVA AI]     "background_check", "criminal", "penale", "social_media", "reference", "voto", "laurea"
            # [ATTIVA AI] ]
            # [ATTIVA AI] is_sensitive_val = any(w in name_lower for w in sensitive_keywords)
            # [ATTIVA AI]
            # [ATTIVA AI] prompt = f"""
            # [ATTIVA AI] Analizza questo task BPMN nel suo contesto organizzativo:
            # [ATTIVA AI] - Task Name: '{node.name}'
            # [ATTIVA AI] - BPMN Type: {node.type_node}
            # [ATTIVA AI] - Pool (Organization): {node.pool if node.pool else 'N/A'}
            # [ATTIVA AI] - Lane (Role/Unit): {node.lane if node.lane else 'N/A'}
            # [ATTIVA AI]
            # [ATTIVA AI] Indizio lessicale (euristico): possibile presenza di dati sensibili = {is_sensitive_val}
            # [ATTIVA AI]
            # [ATTIVA AI] Proponi la configurazione iniziale delle etichette etiche del task.
            # [ATTIVA AI] Rispondi SOLO con un oggetto JSON con queste chiavi:
            # [ATTIVA AI] - "functionalType": uno tra decision, assignment, evaluation, execution
            # [ATTIVA AI]   (decision = l'attore sceglie tra alternative; assignment = risorse o ruoli vengono assegnati a dei beneficiari;
            # [ATTIVA AI]   evaluation = beneficiari o entità vengono valutati; execution = attività operativa generica)
            # [ATTIVA AI] - "beneficiaries": lista di ruoli/gruppi direttamente interessati dalle conseguenze del task (anche vuota)
            # [ATTIVA AI] - "ethicalPrinciples": sottoinsieme di Fairness, Equality, Equity, Transparency, Privacy
            # [ATTIVA AI] - "sensitiveData": lista dei dati sensibili trattati dal task, es. gender, age, disability (anche vuota)
            # [ATTIVA AI] - "criteriaSpecified": true solo se i criteri del task sono esplicitati
            # [ATTIVA AI] - "requiresReview": true se il task richiede una revisione indipendente (regola R8), altrimenti false
            # [ATTIVA AI] - "reviewTask": ID o nome dell'eventuale task di revisione associato, oppure null
            # [ATTIVA AI] Non inventare informazioni che il contesto non suggerisce.
            # [ATTIVA AI] """
            # [ATTIVA AI]
            # [ATTIVA AI] if self.client is not None:
            # [ATTIVA AI]     try:
            # [ATTIVA AI]         response = self.client.chat.completions.create(
            # [ATTIVA AI]             model="llama-3.1-8b-instant",
            # [ATTIVA AI]             messages=[{"role": "user", "content": prompt}],
            # [ATTIVA AI]             temperature=0.0
            # [ATTIVA AI]         )
            # [ATTIVA AI]
            # [ATTIVA AI]         res_raw = response.choices[0].message.content.strip()
            # [ATTIVA AI]         match = re.search(r'\{.*\}', res_raw, re.DOTALL)
            # [ATTIVA AI]         if not match:
            # [ATTIVA AI]             raise ValueError("risposta senza oggetto JSON")
            # [ATTIVA AI]         data = json.loads(match.group(0))
            # [ATTIVA AI]
            # [ATTIVA AI]         suggested_type = next((t for t in FUNCTIONAL_TYPES if t.lower() == str(data.get("functionalType", "")).strip().lower()), None)
            # [ATTIVA AI]         if suggested_type is None:
            # [ATTIVA AI]             raise ValueError(f"functionalType non valido: {data.get('functionalType')}")
            # [ATTIVA AI]
            # [ATTIVA AI]         suggested_principles = []
            # [ATTIVA AI]         for pr in data.get("ethicalPrinciples", []):
            # [ATTIVA AI]             canonical = next((x for x in ETHICAL_PRINCIPLES if x.lower() == str(pr).strip().lower()), None)
            # [ATTIVA AI]             if canonical and canonical not in suggested_principles:
            # [ATTIVA AI]                 suggested_principles.append(canonical)
            # [ATTIVA AI]
            # [ATTIVA AI]         raw_rev_task = data.get("reviewTask")
            # [ATTIVA AI]         suggested_rev_task = str(raw_rev_task).strip() if raw_rev_task else None
            # [ATTIVA AI]
            # [ATTIVA AI]         node.profile = TaskProfile(
            # [ATTIVA AI]             type=suggested_type,
            # [ATTIVA AI]             actor=suggested_actor,
            # [ATTIVA AI]             beneficiary=[str(b).strip() for b in data.get("beneficiaries", []) if str(b).strip()],
            # [ATTIVA AI]             principles=suggested_principles,
            # [ATTIVA AI]             sensitive_data=[str(d).strip() for d in data.get("sensitiveData", []) if str(d).strip()],
            # [ATTIVA AI]             criteria_defined=(data.get("criteriaSpecified") is True),
            # [ATTIVA AI]             requires_review=(data.get("requiresReview") is True),
            # [ATTIVA AI]             review_task=suggested_rev_task
            # [ATTIVA AI]         )
            # [ATTIVA AI]     except Exception as e:
            # [ATTIVA AI]         print(f"Errore analisi '{node.name}': {e}")

            if node.profile is None:
                node.profile = TaskProfile(actor=suggested_actor)