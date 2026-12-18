# src/ai_complete.py
# ==============================================================================
# MODULO AI DI COMPLETAMENTO INIZIALE (DISATTIVATO PER DEFAULT)
# Per attivare il suggerimento automatico dei parametri etici:
# 1. Configura la chiave API come definito in src/ai_assistant.py.
# 2. Decommenta i blocchi contrassegnati con [ENABLE AI].
# Nota: anche in modalita' AI disattivata, i task atomici privi di profilo
# ricevono un TaskProfile iniziale con l'attore BPMN per la compilazione
# manuale da parte del designer.
# ==============================================================================
# INITIAL COMPLETION AI MODULE (DISABLED BY DEFAULT)
# To enable automatic suggestion of ethical parameters:
# 1. Configure the API key as defined in src/ai_assistant.py.
# 2. Uncomment the blocks marked with [ENABLE AI].
# Note: even when AI mode is disabled, atomic tasks without a profile
# receive an initial TaskProfile with the BPMN actor for manual
# completion by the designer.
# ==============================================================================

# [ENABLE AI] import re
# [ENABLE AI] import json
# [ENABLE AI] from src.models import FUNCTIONAL_TYPES, ETHICAL_PRINCIPLES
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

            # [ENABLE AI] name_lower = node.name.lower()
            # [ENABLE AI] sensitive_keywords = [
            # [ENABLE AI]     "cv", "curriculum", "identit", "passport", "document", "id_check", "birth", "anagraf",
            # [ENABLE AI]     "salary", "stipendio", "ral", "busta_paga", "finanz", "bank", "iban", "contract",
            # [ENABLE AI]     "softskill", "assessment", "psyc", "personality", "attitudinal", "comportament", "tratti",
            # [ENABLE AI]     "health", "sanitari", "biometric", "facial", "voice", "audio_analysis", "medical",
            # [ENABLE AI]     "religion", "political", "union", "disability", "categoria_protetta",
            # [ENABLE AI]     "background_check", "criminal", "penale", "social_media", "reference", "voto", "laurea"
            # [ENABLE AI] ]
            # [ENABLE AI] is_sensitive_val = any(w in name_lower for w in sensitive_keywords)
            # [ENABLE AI]
            # [ENABLE AI] prompt = f"""
            # [ENABLE AI] Analizza questo task BPMN nel suo contesto organizzativo:
            # [ENABLE AI] - Task Name: '{node.name}'
            # [ENABLE AI] - BPMN Type: {node.type_node}
            # [ENABLE AI] - Pool (Organization): {node.pool if node.pool else 'N/A'}
            # [ENABLE AI] - Lane (Role/Unit): {node.lane if node.lane else 'N/A'}
            # [ENABLE AI]
            # [ENABLE AI] Indizio lessicale (euristico): possibile presenza di dati sensibili = {is_sensitive_val}
            # [ENABLE AI]
            # [ENABLE AI] Proponi la configurazione iniziale delle etichette etiche del task.
            # [ENABLE AI] Rispondi SOLO con un oggetto JSON con queste chiavi:
            # [ENABLE AI] - "functionalType": uno tra decision, assignment, evaluation, execution
            # [ENABLE AI]   (decision = l'attore sceglie tra alternative; assignment = risorse o ruoli vengono assegnati a dei beneficiari;
            # [ENABLE AI]   evaluation = beneficiari o entità vengono valutati; execution = attività operativa generica)
            # [ENABLE AI] - "beneficiaries": lista di ruoli/gruppi direttamente interessati dalle conseguenze del task (anche vuota)
            # [ENABLE AI] - "ethicalPrinciples": sottoinsieme di Fairness, Equality, Equity, Transparency, Privacy
            # [ENABLE AI] - "sensitiveData": lista dei dati sensibili trattati dal task, es. gender, age, disability (anche vuota)
            # [ENABLE AI] - "criteriaSpecified": true solo se i criteri del task sono esplicitati
            # [ENABLE AI] - "requiresReview": true se il task richiede una revisione indipendente (regola R8), altrimenti false
            # [ENABLE AI] - "reviewTask": ID o nome dell'eventuale task di revisione associato, oppure null
            # [ENABLE AI] Non inventare informazioni che il contesto non suggerisce.
            # [ENABLE AI] """
            # [ENABLE AI]
            # [ENABLE AI] if self.client is not None:
            # [ENABLE AI]     try:
            # [ENABLE AI]         response = self.client.chat.completions.create(
            # [ENABLE AI]             model="llama-3.1-8b-instant",
            # [ENABLE AI]             messages=[{"role": "user", "content": prompt}],
            # [ENABLE AI]             temperature=0.0
            # [ENABLE AI]         )
            # [ENABLE AI]
            # [ENABLE AI]         res_raw = response.choices[0].message.content.strip()
            # [ENABLE AI]         match = re.search(r'\{.*\}', res_raw, re.DOTALL)
            # [ENABLE AI]         if not match:
            # [ENABLE AI]             raise ValueError("risposta senza oggetto JSON")
            # [ENABLE AI]         data = json.loads(match.group(0))
            # [ENABLE AI]
            # [ENABLE AI]         suggested_type = next((t for t in FUNCTIONAL_TYPES if t.lower() == str(data.get("functionalType", "")).strip().lower()), None)
            # [ENABLE AI]         if suggested_type is None:
            # [ENABLE AI]             raise ValueError(f"functionalType non valido: {data.get('functionalType')}")
            # [ENABLE AI]
            # [ENABLE AI]         suggested_principles = []
            # [ENABLE AI]         for pr in data.get("ethicalPrinciples", []):
            # [ENABLE AI]             canonical = next((x for x in ETHICAL_PRINCIPLES if x.lower() == str(pr).strip().lower()), None)
            # [ENABLE AI]             if canonical and canonical not in suggested_principles:
            # [ENABLE AI]                 suggested_principles.append(canonical)
            # [ENABLE AI]
            # [ENABLE AI]         raw_rev_task = data.get("reviewTask")
            # [ENABLE AI]         suggested_rev_task = str(raw_rev_task).strip() if raw_rev_task else None
            # [ENABLE AI]
            # [ENABLE AI]         node.profile = TaskProfile(
            # [ENABLE AI]             type=suggested_type,
            # [ENABLE AI]             actor=suggested_actor,
            # [ENABLE AI]             beneficiary=[str(b).strip() for b in data.get("beneficiaries", []) if str(b).strip()],
            # [ENABLE AI]             principles=suggested_principles,
            # [ENABLE AI]             sensitive_data=[str(d).strip() for d in data.get("sensitiveData", []) if str(d).strip()],
            # [ENABLE AI]             criteria_defined=(data.get("criteriaSpecified") is True),
            # [ENABLE AI]             requires_review=(data.get("requiresReview") is True),
            # [ENABLE AI]             review_task=suggested_rev_task
            # [ENABLE AI]         )
            # [ENABLE AI]     except Exception as e:
            # [ENABLE AI]         print(f"Errore analisi '{node.name}': {e}")

            if node.profile is None:
                node.profile = TaskProfile(actor=suggested_actor)