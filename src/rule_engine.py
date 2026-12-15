# src/rule_engine.py
from src.models import BpmnNode, Violation, RuleLevel, ATOMIC_TASK_TYPES

# Tipi funzionali a cui si applicano le regole (Tabelle 3 e 10 dell'articolo)
DAE = ["decision", "assignment", "evaluation"]
DA = ["decision", "assignment"]
AE = ["assignment", "evaluation"]
PRINCIPI_FAIRNESS = ["fairness", "equality", "equity"]

# Priorita' di ogni regola (Tabelle 4 e 11) e pesi euristici dell'ERI (Sez. 4.3.1): w_C = 3 > w_H = 2 > w_M = 1
RULE_LEVELS = {
    1: RuleLevel.ERROR,
    2: RuleLevel.ERROR,
    3: RuleLevel.ERROR,
    4: RuleLevel.WARNING,
    5: RuleLevel.WARNING,
    6: RuleLevel.SUGGESTION,
    7: RuleLevel.WARNING,
    8: RuleLevel.WARNING,
}
LEVEL_WEIGHTS = {
    RuleLevel.ERROR: 3,
    RuleLevel.WARNING: 2,
    RuleLevel.SUGGESTION: 1,
}

ALL_RULES = list(range(1, 9))


class EthicRuleEngine:
    def __init__(self, nodes: list[BpmnNode]):
        self.nodes = {node.id: node for node in nodes}
        self.violations = []
        self._reach = {}
        self.active_rules = list(ALL_RULES)
        self.lang = "ITA"

    def run_all_rules(self, active_rules=None, lang="ITA") -> list[Violation]:
        """Esegue le regole etiche del framework EthicBPMN (R1-R8) filtrate per scope e lingua."""
        self.active_rules = active_rules if active_rules is not None else list(ALL_RULES)
        self.lang = lang
        self.violations = []

        for _, node in self.nodes.items():
            # Le regole valutano solo i task atomici annotati (eventi, gateway e sottoprocessi sono esclusi)
            if not node.profile or node.type_node not in ATOMIC_TASK_TYPES:
                continue

            # LIVELLO 1: REGOLE CRITICHE (ERROR)
            if 1 in self.active_rules:
                self._check_rule_1_privacy(node)
            if 2 in self.active_rules:
                self._check_rule_2_equita(node)
            if 3 in self.active_rules:
                self._check_rule_3_conflitto_interessi(node)

            # LIVELLO 2: REGOLE ALTE (WARNING)
            if 4 in self.active_rules:
                self._check_rule_4_responsabilita(node)
            if 5 in self.active_rules:
                self._check_rule_5_trasparenza(node)
            if 7 in self.active_rules:
                self._check_rule_7_indipendenza_valutazione(node)
            if 8 in self.active_rules:
                self._check_rule_8_revisione_indipendente(node)

            # LIVELLO 3: REGOLE MEDIE (SUGGESTION)
            if 6 in self.active_rules:
                self._check_rule_6_beneficiari(node)

        return self.violations

    # APPLICABILITA' app(r, t): condizioni dell'antecedente di ogni regola, esclusa quella verificata
    def _is_applicable(self, r_num: int, node: BpmnNode) -> bool:
        p = node.profile
        tipo = str(getattr(p, "type", "")).strip().lower()

        if r_num == 1:
            return bool(getattr(p, "sensitive_data", None))
        if r_num == 2:
            return tipo in DAE and bool(getattr(p, "sensitive_data", None))
        if r_num in (3, 4, 5):
            return tipo in DAE
        if r_num == 6:
            return tipo in AE
        if r_num == 7:
            return tipo == "evaluation" and bool(self._antenati_sensibili(node))
        if r_num == 8:
            return tipo in DA and bool(getattr(p, "requires_review", False))
        return False

    def _lista_beneficiari(self, node: BpmnNode) -> list:
        ben = getattr(node.profile, "beneficiary", None)
        if isinstance(ben, str):
            ben = ben.split(",")
        return [str(b).strip() for b in (ben or []) if str(b).strip()]

    # RAGGIUNGIBILITA' NEL CONTROL FLOW: segue i flussi di sequenza anche attraverso gateway ed eventi
    def _raggiungibili_da(self, start_id: str) -> set:
        if start_id not in self._reach:
            visitati = set()
            da_visitare = list(self.nodes[start_id].outgoing_flows) if start_id in self.nodes else []
            while da_visitare:
                corrente = da_visitare.pop()
                if corrente in visitati:
                    continue
                visitati.add(corrente)
                nodo = self.nodes.get(corrente)
                if nodo:
                    da_visitare.extend(nodo.outgoing_flows)
            self._reach[start_id] = visitati
        return self._reach[start_id]

    def _antenati_sensibili(self, node: BpmnNode) -> list:
        """Task u distinti da node che trattano dati sensibili e da cui node e' raggiungibile."""
        antenati = []
        for u in self.nodes.values():
            if u.id == node.id or not u.profile or u.type_node not in ATOMIC_TASK_TYPES:
                continue
            if getattr(u.profile, "sensitive_data", None) and node.id in self._raggiungibili_da(u.id):
                antenati.append(u)
        return antenati

    def _trova_task_revisione(self, review_ref: str) -> BpmnNode | None:
        """Risolve il task di review tramite ID esatto, nome o ID normalizzato."""
        if not review_ref:
            return None
        if review_ref in self.nodes:
            return self.nodes[review_ref]
        target_norm = self._normalizza(review_ref)
        for n in self.nodes.values():
            if self._normalizza(n.id) == target_norm or self._normalizza(getattr(n.profile, "name", "")) == target_norm:
                return n
        return None

    def _puo_bypassare_revisione(self, start_id: str, review_id: str) -> bool:
        """Verifica se esiste un cammino in avanti da start_id verso un nodo terminale senza attraversare review_id."""
        if review_id not in self._raggiungibili_da(start_id):
            return True

        visitati = set()
        da_visitare = list(self.nodes[start_id].outgoing_flows) if start_id in self.nodes else []
        while da_visitare:
            corrente = da_visitare.pop()
            if corrente == review_id or corrente in visitati:
                continue
            visitati.add(corrente)
            nodo = self.nodes.get(corrente)
            if not nodo:
                continue
            # Se raggiunge un nodo senza archi uscenti (es. end event) senza passare da review_id
            if not nodo.outgoing_flows:
                return True
            da_visitare.extend(nodo.outgoing_flows)
        return False

    @staticmethod
    def _normalizza(testo) -> str:
        return "".join(ch for ch in str(testo).lower() if ch.isalnum())

    # R1 - Privacy Awareness for Sensitive Data (ERROR)
    def _check_rule_1_privacy(self, node: BpmnNode):
        if self._is_applicable(1, node):
            principi = [x.lower() for x in (node.profile.principles or [])]
            if "privacy" not in principi:
                msg = (
                    "Il task tratta dati sensibili ma il principio Privacy non è considerato nelle sue annotazioni etiche."
                    if self.lang == "ITA"
                    else "The task processes sensitive data but Privacy is not among its ethical principles."
                )
                self._add_violation(1, "Privacy Awareness for Sensitive Data", RuleLevel.ERROR, node.id, msg)

    # R2 - Fairness Awareness (ERROR)
    def _check_rule_2_equita(self, node: BpmnNode):
        if self._is_applicable(2, node):
            principi = [x.lower() for x in (node.profile.principles or [])]
            if not any(f in principi for f in PRINCIPI_FAIRNESS):
                msg = (
                    "Un task di decisione/assegnazione/valutazione tratta dati sensibili senza considerare Fairness, Equality o Equity."
                    if self.lang == "ITA"
                    else "A decision/assignment/evaluation task processes sensitive data without considering Fairness, Equality or Equity."
                )
                self._add_violation(2, "Fairness Awareness", RuleLevel.ERROR, node.id, msg)

    # R3 - Conflict of Interest Prevention (ERROR)
    def _check_rule_3_conflitto_interessi(self, node: BpmnNode):
        if self._is_applicable(3, node):
            if not node.profile.actor:
                return
            act = self._normalizza(node.profile.actor)
            lista_ben = [self._normalizza(b) for b in self._lista_beneficiari(node)]
            if act and act in lista_ben:
                msg = (
                    f"L'attore ({node.profile.actor}) è incluso tra i beneficiari. L'imparzialità è compromessa."
                    if self.lang == "ITA"
                    else f"The actor ({node.profile.actor}) is included among the beneficiaries. Impartiality is compromised."
                )
                self._add_violation(3, "Conflict of Interest Prevention", RuleLevel.ERROR, node.id, msg)

    # R4 - Accountability (WARNING)
    def _check_rule_4_responsabilita(self, node: BpmnNode):
        if self._is_applicable(4, node):
            if not (node.profile.actor or "").strip():
                msg = (
                    "Il task non ha un attore responsabile identificato (lane)."
                    if self.lang == "ITA"
                    else "The task has no identified responsible actor (lane)."
                )
                self._add_violation(4, "Accountability", RuleLevel.WARNING, node.id, msg)

    # R5 - Transparency (WARNING)
    def _check_rule_5_trasparenza(self, node: BpmnNode):
        if self._is_applicable(5, node):
            if not node.profile.criteria_defined:
                msg = (
                    "Punto decisionale opaco: i criteri non sono esplicitati."
                    if self.lang == "ITA"
                    else "Opaque decision point: criteria are not explicit."
                )
                self._add_violation(5, "Transparency", RuleLevel.WARNING, node.id, msg)

    # R6 - Beneficiary Identification (SUGGESTION)
    def _check_rule_6_beneficiari(self, node: BpmnNode):
        if self._is_applicable(6, node):
            if not self._lista_beneficiari(node):
                msg = (
                    "I beneficiari del task di assegnazione/valutazione non sono identificati."
                    if self.lang == "ITA"
                    else "The beneficiaries of this assignment/evaluation task are not identified."
                )
                self._add_violation(6, "Beneficiary Identification", RuleLevel.SUGGESTION, node.id, msg)

    # R7 - Cross-Task Evaluation Independence (WARNING)
    def _check_rule_7_indipendenza_valutazione(self, node: BpmnNode):
        if self._is_applicable(7, node):
            if not (node.profile.actor or "").strip():
                return
            attore = self._normalizza(node.profile.actor)
            ben_valutazione = {self._normalizza(b) for b in self._lista_beneficiari(node)}
            coinvolti = []
            for u in self._antenati_sensibili(node):
                if not (u.profile.actor or "").strip() or self._normalizza(u.profile.actor) != attore:
                    continue
                comuni = [b for b in self._lista_beneficiari(u) if self._normalizza(b) in ben_valutazione]
                if comuni:
                    coinvolti.append((u, comuni))
            if coinvolti:
                ita = self.lang == "ITA"
                dettagli = "; ".join(
                    f"'{getattr(u, 'name', u.id)}' ({'beneficiari' if ita else 'beneficiaries'}: {', '.join(c)})"
                    for u, c in coinvolti
                )
                msg = (
                    f"Il ruolo '{node.profile.actor}' svolge una valutazione dopo attività con dati sensibili su beneficiari in comune ({dettagli}). Indipendenza organizzativa a rischio."
                    if ita
                    else f"Role '{node.profile.actor}' performs an evaluation after sensitive-data tasks sharing beneficiaries ({dettagli}). Organizational independence at risk."
                )
                self._add_violation(7, "Cross-Task Evaluation Independence", RuleLevel.WARNING, node.id, msg)

    # R8 - Independent Review Enforcement (WARNING)
    def _check_rule_8_revisione_indipendente(self, node: BpmnNode):
        if self._is_applicable(8, node):
            p = node.profile
            review_ref = getattr(p, "review_task", None)
            review_node = self._trova_task_revisione(review_ref)

            # 1. Task di revisione mancante o non di tipo funzionale 'review'
            if not review_node or not review_node.profile or str(getattr(review_node.profile, "type", "")).strip().lower() != "review":
                msg = (
                    "Il task richiede una revisione indipendente, ma manca un task di revisione ('review') valido associato."
                    if self.lang == "ITA"
                    else "The task requires independent review, but no valid 'review' task is associated."
                )
                self._add_violation(8, "Independent Review Enforcement", RuleLevel.WARNING, node.id, msg)
                return

            # 2. Stesso ruolo organizzativo tra task originale e task di revisione
            actor_task = self._normalizza(getattr(p, "actor", ""))
            actor_rev = self._normalizza(getattr(review_node.profile, "actor", ""))
            if actor_task and actor_rev and actor_task == actor_rev:
                msg = (
                    f"Il task di revisione '{getattr(review_node, 'name', review_node.id)}' è assegnato allo stesso ruolo ('{p.actor}') del task da verificare."
                    if self.lang == "ITA"
                    else f"Review task '{getattr(review_node, 'name', review_node.id)}' is assigned to the same role ('{p.actor}') as the task under review."
                )
                self._add_violation(8, "Independent Review Enforcement", RuleLevel.WARNING, node.id, msg)
                return

            # 3. Possibile bypass del task di revisione prima della finalizzazione
            if self._puo_bypassare_revisione(node.id, review_node.id):
                msg = (
                    f"Il task di revisione '{getattr(review_node, 'name', review_node.id)}' può essere saltato/bypassato lungo il control flow prima della finalizzazione."
                    if self.lang == "ITA"
                    else f"Review task '{getattr(review_node, 'name', review_node.id)}' can be bypassed in the control flow before finalization."
                )
                self._add_violation(8, "Independent Review Enforcement", RuleLevel.WARNING, node.id, msg)

    def _add_violation(self, r_num: int, r_name: str, level: RuleLevel, target_id: str, msg: str):
        self.violations.append(
            Violation(
                rule_number=r_num,
                rule_name=r_name,
                level=level,
                target_node=target_id,
                message=msg,
            )
        )

    def calculate_eps_metrics(self) -> dict:
        r_max = 0
        r_obs = 0
        n_applicabili = 0
        active_rules = getattr(self, "active_rules", list(ALL_RULES))
        tasks = [n for n in self.nodes.values() if n.profile and n.type_node in ATOMIC_TASK_TYPES]

        for node in tasks:
            for r_num in active_rules:
                if self._is_applicable(r_num, node):
                    r_max += LEVEL_WEIGHTS[RULE_LEVELS[r_num]]
                    n_applicabili += 1

        active_violations = [v for v in self.violations if v.rule_number in active_rules]
        for v in active_violations:
            r_obs += LEVEL_WEIGHTS[v.level]

        eri = (r_obs / r_max) if r_max > 0 else None
        eps = (1.0 - eri) if eri is not None else None

        n_sensibili = sum(1 for n in tasks if getattr(n.profile, "sensitive_data", None))
        str_ratio = (n_sensibili / len(tasks)) if tasks else None

        return {
            "r_max": r_max,
            "r_obs": r_obs,
            "applicabili": n_applicabili,
            "eri": round(eri, 2) if eri is not None else None,
            "eps": round(eps, 2) if eps is not None else None,
            "rvc": len(active_violations),
            "rvc_c": sum(1 for v in active_violations if v.level == RuleLevel.ERROR),
            "rvc_h": sum(1 for v in active_violations if v.level == RuleLevel.WARNING),
            "rvc_m": sum(1 for v in active_violations if v.level == RuleLevel.SUGGESTION),
            "str": round(str_ratio, 2) if str_ratio is not None else None,
        }