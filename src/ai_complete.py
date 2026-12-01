# src/ai_complete.py
import re
import json
from src.models import TaskProfile, ATOMIC_TASK_TYPES, FUNCTIONAL_TYPES, ETHICAL_PRINCIPLES

class AICompleter:
    def __init__(self, ai_assistant):
        self.client = ai_assistant.client

    def complete_missing_profiles(self, nodes: list):
        for node in nodes:
            if node.type_node not in ATOMIC_TASK_TYPES:
                continue # eventi, gateway e sottoprocessi non vengono annotati (Sez. 6.1)

            if node.profile is not None:
                print(f"Skipping '{node.name}': Profilo già presente nell'XML (validazione manuale).")
                continue

            name_lower = node.name.lower()

            suggested_actor = node.lane if node.lane else node.pool # l'attore e' la lane del task (Sez. 6)
        
            sensitive_keywords = [
                "cv", "curriculum", "identit", "passport", "document", "id_check", "birth", "anagraf",
                "salary", "stipendio", "ral", "busta_paga", "finanz", "bank", "iban", "contract",
                "softskill", "assessment", "psyc", "personality", "attitudinal", "comportament", "tratti",
                "health", "sanitari", "biometric", "facial", "voice", "audio_analysis", "medical", 
                "religion", "political", "union", "disability", "categoria_protetta",
                "background_check", "criminal", "penale", "social_media", "reference", "voto", "laurea"
            ]
            is_sensitive_val = any(w in name_lower for w in sensitive_keywords)

            prompt = f"""
            Analizza questo task BPMN nel suo contesto organizzativo:
            - Task Name: '{node.name}'
            - BPMN Type: {node.type_node}
            - Pool (Organization): {node.pool if node.pool else 'N/A'}
            - Lane (Role/Unit): {node.lane if node.lane else 'N/A'}

            Indizio lessicale (euristico): possibile presenza di dati sensibili = {is_sensitive_val}

            Proponi la configurazione iniziale delle etichette etiche del task.
            Rispondi SOLO con un oggetto JSON con queste chiavi:
            - "functionalType": uno tra decision, assignment, evaluation, execution
              (decision = l'attore sceglie tra alternative; assignment = risorse o ruoli vengono assegnati a dei beneficiari;
              evaluation = beneficiari o entità vengono valutati; execution = attività operativa generica)
            - "beneficiaries": lista di ruoli/gruppi direttamente interessati dalle conseguenze del task (anche vuota)
            - "ethicalPrinciples": sottoinsieme di Fairness, Equality, Equity, Transparency, Privacy
            - "sensitiveData": lista dei dati sensibili trattati dal task, es. gender, age, disability (anche vuota)
            - "criteriaSpecified": true solo se i criteri del task sono esplicitati
            Non inventare informazioni che il contesto non suggerisce.
            """

            try:
                response = self.client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.0
                )
                
                res_raw = response.choices[0].message.content.strip()
                match = re.search(r'\{.*\}', res_raw, re.DOTALL)
                if not match:
                    raise ValueError("risposta senza oggetto JSON")
                data = json.loads(match.group(0))

                suggested_type = next((t for t in FUNCTIONAL_TYPES if t.lower() == str(data.get("functionalType", "")).strip().lower()), None)
                if suggested_type is None:
                    raise ValueError(f"functionalType non valido: {data.get('functionalType')}")

                suggested_principles = []
                for pr in data.get("ethicalPrinciples", []):
                    canonical = next((x for x in ETHICAL_PRINCIPLES if x.lower() == str(pr).strip().lower()), None)
                    if canonical and canonical not in suggested_principles:
                        suggested_principles.append(canonical)

                node.profile = TaskProfile(
                    type=suggested_type,
                    actor=suggested_actor,
                    beneficiary=[str(b).strip() for b in data.get("beneficiaries", []) if str(b).strip()],
                    principles=suggested_principles,
                    sensitive_data=[str(d).strip() for d in data.get("sensitiveData", []) if str(d).strip()],
                    criteria_defined=(data.get("criteriaSpecified") is True)
                )
                
            except Exception as e:
                print(f"Errore analisi '{node.name}': {e}")

            # Se l'AI non e' disponibile o la risposta non e' valida il task entra comunque nell'analisi
            # come task di esecuzione senza etichette: il designer lo rivede nella fase di validazione.
            if node.profile is None:
                node.profile = TaskProfile(actor=suggested_actor)
