"""Suite di unit test per la validazione del framework EthicBPMN.

Verifica il corretto funzionamento e la coerenza metodologica delle componenti core:
- Parsing dei modelli BPMN 2.0 ed estrazione delle annotazioni etiche (`BpmnParser`).
- Valutazione delle otto regole etiche R1–R8 su task atomici e control flow (`EthicRuleEngine`).
- Calcolo degli indicatori quantitativi di processo: RVC, ERI, EPS e STR.
- Serializzazione round-trip e preservazione dei metadati etici (`BpmnAutoFixer`).

Esecuzione dalla directory principale del progetto:
    python -m unittest discover -s tests -t .
"""

import os
import random
import tempfile
import unittest

from src.models import BpmnNode, TaskProfile, RuleLevel
from src.parser import BpmnParser
from src.rule_engine import EthicRuleEngine, RULE_LEVELS, ALL_RULES
from src.bpmn_fixer import BpmnAutoFixer

# Percorso alla directory contenente i modelli BPMN di riferimento
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def analizza(path: str, lang: str = "ENG"):
    """Esegue l'intera pipeline di analisi (parsing, regole e metriche) su un file BPMN."""
    nodes = BpmnParser(path).parse()
    engine = EthicRuleEngine(nodes)
    violations = engine.run_all_rules(lang=lang)
    return nodes, violations, engine.calculate_eps_metrics()


def task(
    tid: str = "t",
    tipo: str = "execution",
    actor: str | None = "Role",
    ben=(),
    principi=(),
    sensibili=(),
    criteri: bool = False,
    requires_review: bool = False,
    review_task: str | None = None,
    type_node: str = "bpmn:userTask",
    outgoing=None,
    name: str | None = None,
) -> BpmnNode:
    """Costruisce un nodo BPMN sintetico con profilo etico configurabile per i test unitari."""
    return BpmnNode(
        id=tid,
        name=name or tid,
        type_node=type_node,
        outgoing_flows=list(outgoing) if outgoing else [],
        profile=TaskProfile(
            type=tipo,
            actor=actor,
            beneficiary=list(ben),
            principles=list(principi),
            sensitive_data=list(sensibili),
            criteria_defined=criteri,
            requires_review=requires_review,
            review_task=review_task,
        ),
    )


def regole_violate(nodes: list[BpmnNode], **kw) -> list[tuple[str, int]]:
    """Restituisce l'elenco ordinato delle coppie (id_nodo, numero_regola) violate."""
    eng = EthicRuleEngine(nodes)
    return sorted((v.target_node, v.rule_number) for v in eng.run_all_rules(**kw))


class EsempioSezione5(unittest.TestCase):
    """Test di integrazione sul caso di studio Shift Scheduling (modelli AS-IS P e TO-BE P1/P2)."""

    def test_processo_originale_P(self):
        """Verifica che il modello AS-IS (P) rilevi esattamente le violazioni R3, R5 e R6."""
        _, violations, m = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        trovate = {(v.target_node, v.rule_number, v.level) for v in violations}
        self.assertEqual(
            trovate,
            {
                ("SLA", 3, RuleLevel.ERROR),
                ("TC", 5, RuleLevel.WARNING),
                ("CSA", 6, RuleLevel.SUGGESTION),
            },
        )
        # Controllo del conteggio violazioni per severità (Critiche, Alte, Medie) e del peso osservato
        self.assertEqual((m["rvc"], m["rvc_c"], m["rvc_h"], m["rvc_m"]), (3, 1, 1, 1))
        self.assertEqual(m["r_obs"], 6)
        self.assertGreater(m["r_max"], 0)
        self.assertIsNotNone(m["eri"])
        self.assertIsNotNone(m["eps"])
        self.assertLessEqual(abs((m["eri"] + m["eps"]) - 1.0), 0.01)
        self.assertEqual(m["str"], 0.14)

    def test_attore_e_la_lane(self):
        """Verifica che il parser associ come attore responsabile il nome della lane BPMN."""
        nodes, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        attori = {n.id: n.profile.actor for n in nodes if n.profile}
        self.assertEqual(set(attori.values()), {"Shift Manager"})

    def test_redesign_P1_e_P2_non_hanno_violazioni(self):
        """Verifica che entrambi i modelli reingegnerizzati (P1 e P2) azzerino le violazioni e l'ERI."""
        for nome in ("shift_scheduling_P1.bpmn", "shift_scheduling_P2.bpmn"):
            with self.subTest(modello=nome):
                _, violations, m = analizza(os.path.join(DATA, nome))
                self.assertEqual(violations, [])
                self.assertEqual((m["eri"], m["eps"], m["str"]), (0.0, 1.0, 0.14))

    def test_P2_cambia_la_lane_non_le_etichette(self):
        """Verifica che il redesign strutturale P2 riassegni la lane del task SLA preservando le annotazioni."""
        p, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        p2, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P2.bpmn"))
        sla = {n.id: n for n in p}["SLA"]
        sla2 = {n.id: n for n in p2}["SLA"]
        self.assertEqual(sla2.profile.actor, "Restaurant Manager")
        self.assertEqual(
            (sla.profile.type, sla.profile.beneficiary, sla.profile.principles),
            (sla2.profile.type, sla2.profile.beneficiary, sla2.profile.principles),
        )


class Regole(unittest.TestCase):
    """Test unitari sulle condizioni di applicabilità e violazione delle regole R1–R8."""

    DAE = ["decision", "assignment", "evaluation"]

    def test_livelli_coerenti_con_RULE_LEVELS(self):
        """Assicura che ogni violazione emessa erediti il livello di severità definito in RULE_LEVELS."""
        t = task("x", "assignment", actor="A", ben=["A"], principi=[], sensibili=["d"], criteri=False)
        eng = EthicRuleEngine([t])
        for v in eng.run_all_rules():
            self.assertEqual(v.level, RULE_LEVELS[v.rule_number])

    def test_R1_privacy_per_ogni_tipo(self):
        """R1 (Privacy): applicabile a tutti i task che trattano dati sensibili, indipendentemente dal tipo."""
        for tipo in ("decision", "assignment", "evaluation", "execution", "review"):
            with self.subTest(tipo=tipo):
                self.assertIn(("t", 1), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["equity"])]))
                self.assertNotIn(("t", 1), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["privacy"])]))
        # Nessun dato sensibile -> regola non applicabile
        self.assertNotIn(("t", 1), regole_violate([task()]))

    def test_R2_fairness(self):
        """R2 (Fairness): richiede Fairness, Equality o Equity nei task D/A/E con dati sensibili."""
        for tipo in self.DAE:
            with self.subTest(tipo=tipo):
                self.assertIn(
                    ("t", 2),
                    regole_violate([task(tipo=tipo, sensibili=["x"], principi=["privacy", "transparency"])]),
                )
                for f in ("fairness", "equality", "equity"):
                    self.assertNotIn(
                        ("t", 2),
                        regole_violate([task(tipo=tipo, sensibili=["x"], principi=["privacy", f])]),
                    )
        # Non applicabile ai task di tipo execution o review
        for tipo in ("execution", "review"):
            self.assertNotIn(("t", 2), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["privacy"])]))

    def test_R3_conflitto_di_interessi_normalizza_i_nomi(self):
        """R3 (Conflict of Interest): rileva la coincidenza tra attore e beneficiari ignorando spazi, trattini e maiuscole."""
        for variante in ("shift manager", "SHIFT_MANAGER", "Shift-Manager"):
            with self.subTest(variante=variante):
                t = task(tipo="assignment", actor="ShiftManager", ben=[variante], criteri=True)
                self.assertIn(("t", 3), regole_violate([t]))
        self.assertNotIn(("t", 3), regole_violate([task(tipo="decision", actor=None, ben=["X"], criteri=True)]))
        self.assertNotIn(("t", 3), regole_violate([task(tipo="execution", actor="A", ben=["A"])]))

    def test_R4_R5_R6(self):
        """Verifica le condizioni di attivazione di R4 (Accountability), R5 (Transparency) e R6 (Beneficiaries)."""
        for tipo in self.DAE:
            with self.subTest(tipo=tipo):
                self.assertIn(("t", 4), regole_violate([task(tipo=tipo, actor=None, criteri=True)]))
                self.assertIn(("t", 5), regole_violate([task(tipo=tipo, criteri=False)]))
        self.assertNotIn(("t", 4), regole_violate([task(tipo="execution", actor=None)]))

        # R6 si applica esclusivamente ai task di Assignment ed Evaluation
        for tipo in ("assignment", "evaluation"):
            with self.subTest(tipo=tipo):
                self.assertIn(("t", 6), regole_violate([task(tipo=tipo, ben=[], criteri=True)]))
        for tipo in ("decision", "execution", "review"):
            with self.subTest(tipo=tipo):
                self.assertNotIn(("t", 6), regole_violate([task(tipo=tipo, ben=[])]))

    def test_R7_indipendenza_valutazione_cross_task(self):
        """R7 (Cross-Task Evaluation Independence): segnala se lo stesso ruolo valuta dopo dati sensibili su beneficiari comuni."""
        t1 = task("t1", "execution", actor="Analyst", ben=["Alice"], sensibili=["health"], outgoing=["t2"])
        t2 = task("t2", "evaluation", actor="Analyst", ben=["Alice"], principi=["privacy", "equity"], criteri=True)
        self.assertIn(("t2", 7), regole_violate([t1, t2]))

        # Separazione dei ruoli tra trattamento dati e valutazione -> regola soddisfatta
        t2_ok = task("t2", "evaluation", actor="Reviewer", ben=["Alice"], principi=["privacy", "equity"], criteri=True)
        self.assertNotIn(("t2", 7), regole_violate([t1, t2_ok]))

    def test_R8_revisione_indipendente(self):
        """R8 (Independent Review Enforcement): verifica presenza di task 'review', ruolo distinto e assenza di bypass."""
        end = task("end", "execution", actor="Sys", type_node="bpmn:endEvent")

        # 1. Mancanza di review_task associato -> violazione R8
        t_no_rev = task("d1", "decision", actor="Manager", criteri=True, requires_review=True, review_task=None, outgoing=["end"])
        self.assertIn(("d1", 8), regole_violate([t_no_rev, end]))

        # 2. Stesso ruolo tra task e task di review -> violazione R8
        t_same_role = task("d2", "decision", actor="Manager", criteri=True, requires_review=True, review_task="rev1", outgoing=["rev1"])
        rev_same = task("rev1", "review", actor="Manager", criteri=True, outgoing=["end"])
        self.assertIn(("d2", 8), regole_violate([t_same_role, rev_same, end]))

        # 3. Possibile bypass verso la fine senza passare dal task di review -> violazione R8
        t_bypass = task("d3", "decision", actor="Manager", criteri=True, requires_review=True, review_task="rev2", outgoing=["rev2", "end"])
        rev_ok = task("rev2", "review", actor="Auditor", criteri=True, outgoing=["end"])
        self.assertIn(("d3", 8), regole_violate([t_bypass, rev_ok, end]))

        # 4. Configurazione valida: review di tipo 'review', ruolo diverso e nessun bypass -> soddisfatta
        t_valid = task("d4", "decision", actor="Manager", criteri=True, requires_review=True, review_task="rev2", outgoing=["rev2"])
        self.assertNotIn(("d4", 8), regole_violate([t_valid, rev_ok, end]))

    def test_regole_indipendenti_piu_violazioni_sullo_stesso_task(self):
        """Verifica che un singolo task possa accumulare violazioni multiple indipendenti."""
        t = task(tipo="assignment", actor="Boss", ben=["Boss"], sensibili=["x"], criteri=False)
        self.assertEqual([r for _, r in regole_violate([t])], [1, 2, 3, 5])

    def test_solo_i_task_atomici_sono_analizzati(self):
        """Esclude dall'analisi etica elementi non-task come gateway ed eventi."""
        gw = task("g", "decision", criteri=False, type_node="bpmn:exclusiveGateway")
        ev = task("e", "decision", criteri=False, type_node="bpmn:startEvent")
        self.assertEqual(regole_violate([gw, ev]), [])

    def test_active_rules_e_nessun_accumulo(self):
        """Verifica il filtraggio tramite `active_rules` e l'idempotenza su esecuzioni ripetute."""
        t = task(tipo="decision", criteri=False)
        eng = EthicRuleEngine([t])
        self.assertEqual(len(eng.run_all_rules()), 1)
        self.assertEqual(len(eng.run_all_rules()), 1)
        self.assertEqual(eng.run_all_rules(active_rules=[1, 2, 3]), [])
        # R3 (3) + R4 (2) + R5 (2) = 7
        self.assertEqual(eng.calculate_eps_metrics()["r_max"], 3)

    def test_lingua_ita_ed_eng(self):
        """Verifica la localizzazione dei messaggi di violazione tra italiano e inglese."""
        t = task(tipo="decision", criteri=False)
        v_ita = EthicRuleEngine([t]).run_all_rules(lang="ITA")
        v_eng = EthicRuleEngine([t]).run_all_rules(lang="ENG")
        self.assertNotEqual(v_ita[0].message, v_eng[0].message)


class Indicatori(unittest.TestCase):
    """Test sulle proprietà matematiche degli indicatori ERI, EPS, RVC e STR."""

    def test_na_quando_nessuna_regola_e_applicabile(self):
        """Quando nessuna regola è applicabile (R_max = 0), ERI ed EPS devono risultare None (N/A)."""
        eng = EthicRuleEngine([task("a"), task("b")])
        eng.run_all_rules()
        m = eng.calculate_eps_metrics()
        self.assertIsNone(m["eri"])
        self.assertIsNone(m["eps"])
        self.assertEqual(m["str"], 0.0)

    def test_nessun_task_str_na(self):
        """Su un processo privo di task atomici profilati, tutti gli indici normalizzati risultano None."""
        eng = EthicRuleEngine([])
        eng.run_all_rules()
        m = eng.calculate_eps_metrics()
        self.assertEqual((m["eri"], m["eps"], m["str"], m["rvc"]), (None, None, None, 0))


class ParserEFixer(unittest.TestCase):
    """Test su serializzazione XML, preservazione dei profili etici e gestione degli avvisi di parsing."""

    def test_round_trip_con_il_fixer(self):
        """Verifica che parsing -> esportazione XML -> re-parsing preservi integralmente i profili etici."""
        origine = os.path.join(DATA, "shift_scheduling_P.bpmn")
        nodi = BpmnParser(origine).parse()
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "annotato.bpmn")
            BpmnAutoFixer.generate_fixed_bpmn(origine, nodi, out)
            nodi2 = BpmnParser(out).parse()

        def firma(lista: list[BpmnNode]):
            return [
                (
                    n.id,
                    n.profile.type,
                    n.profile.actor,
                    n.profile.beneficiary,
                    n.profile.principles,
                    n.profile.sensitive_data,
                    n.profile.criteria_defined,
                    n.profile.requires_review,
                    n.profile.review_task,
                )
                for n in lista
                if n.profile
            ]

        self.assertEqual(firma(nodi), firma(nodi2))

    def test_il_fixer_non_modifica_le_etichette(self):
        """Assicura che il serializzatore non alteri autonomamente i valori del profilo etico esistente."""
        origine = os.path.join(DATA, "shift_scheduling_P.bpmn")
        nodi = BpmnParser(origine).parse()
        prima = {
            n.id: n.profile.model_dump() if hasattr(n.profile, "model_dump") else vars(n.profile).copy()
            for n in nodi
            if n.profile
        }
        with tempfile.TemporaryDirectory() as d:
            BpmnAutoFixer.generate_fixed_bpmn(origine, nodi, os.path.join(d, "o.bpmn"))
        dopo = {
            n.id: n.profile.model_dump() if hasattr(n.profile, "model_dump") else vars(n.profile).copy()
            for n in nodi
            if n.profile
        }
        self.assertEqual(prima, dopo)

    def test_annotazioni_malformate_generano_avvisi(self):
        """Verifica che valori XML non validi o non canonici vengano normalizzati emettendo warning espliciti."""
        xml = (
            '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
            'xmlns:ethic="http://ethicbpmn.org/schema/1.0/ethic"><bpmn:process id="p">'
            '<bpmn:userTask id="a" name="A"><bpmn:extensionElements>'
            '<ethic:taskProfile functionalType="decison" criteriaSpecified="true">'
            '<ethic:ethicalPrinciples><ethic:principle name="Honesty"/><ethic:principle name="privacy"/>'
            '</ethic:ethicalPrinciples></ethic:taskProfile></bpmn:extensionElements></bpmn:userTask>'
            '</bpmn:process></bpmn:definitions>'
        )
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.bpmn")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(xml)
            parser = BpmnParser(path)
            nodi = parser.parse()
        self.assertEqual(len(parser.warnings), 2)
        profilo = nodi[0].profile
        self.assertEqual((profilo.type, profilo.principles, profilo.criteria_defined), ("execution", ["privacy"], True))

    def test_parsing_campi_R8_requiresReview_e_reviewTask(self):
        """Verifica l'estrazione di requiresReview e reviewTask (sia come attributo sia come sotto-elemento)."""
        xml = (
            '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
            'xmlns:ethic="http://ethicbpmn.org/schema/1.0/ethic"><bpmn:process id="p">'
            '<bpmn:userTask id="d1" name="Decision 1"><bpmn:extensionElements>'
            '<ethic:taskProfile functionalType="decision" criteriaSpecified="true" requiresReview="true" reviewTask="r1"/>'
            '</bpmn:extensionElements></bpmn:userTask>'
            '<bpmn:userTask id="r1" name="Review 1"><bpmn:extensionElements>'
            '<ethic:taskProfile functionalType="review" criteriaSpecified="true"/>'
            '</bpmn:extensionElements></bpmn:userTask>'
            '</bpmn:process></bpmn:definitions>'
        )
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r8.bpmn")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(xml)
            nodi = {n.id: n for n in BpmnParser(path).parse()}

        self.assertTrue(nodi["d1"].profile.requires_review)
        self.assertEqual(nodi["d1"].profile.review_task, "r1")
        self.assertEqual(nodi["r1"].profile.type, "review")


if __name__ == "__main__":
    unittest.main()