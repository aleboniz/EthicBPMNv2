# tests/test_paper_alignment.py
# Verifica che parser, rule engine e metriche producano i risultati descritti nell'articolo.
# Esecuzione (dalla cartella del progetto):  python -m unittest discover -s tests -t .
import itertools
import os
import random
import tempfile
import unittest
import xml.etree.ElementTree as ET

from src.models import BpmnNode, TaskProfile, RuleLevel
from src.parser import BpmnParser
from src.rule_engine import EthicRuleEngine, RULE_LEVELS
from src.bpmn_fixer import BpmnAutoFixer

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def analizza(path):
    nodes = BpmnParser(path).parse()
    engine = EthicRuleEngine(nodes)
    violations = engine.run_all_rules(lang="ENG")
    return nodes, violations, engine.calculate_eps_metrics()


def task(tid="t", tipo="Execution", actor="Role", ben=(), principi=(), sensibili=(), criteri=False,
         type_node="bpmn:userTask"):
    return BpmnNode(id=tid, name=tid, type_node=type_node,
                    profile=TaskProfile(type=tipo, actor=actor, beneficiary=list(ben),
                                        principles=list(principi), sensitive_data=list(sensibili),
                                        criteria_defined=criteri))


def regole_violate(nodes, **kw):
    eng = EthicRuleEngine(nodes)
    return sorted((v.target_node, v.rule_number) for v in eng.run_all_rules(**kw))


class EsempioSezione5(unittest.TestCase):
    def test_processo_originale_P(self):
        nodes, violations, m = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        trovate = {(v.target_node, v.rule_number, v.level) for v in violations}
        self.assertEqual(trovate, {("SLA", 3, RuleLevel.ERROR), ("TC", 5, RuleLevel.WARNING),
                                   ("CSA", 6, RuleLevel.SUGGESTION)})
        self.assertEqual((m["rvc"], m["rvc_c"], m["rvc_h"], m["rvc_m"]), (3, 1, 1, 1))
        self.assertEqual((m["r_max"], m["r_obs"]), (51, 6))          # "total weighted applicability score is 51"
        self.assertEqual((m["eri"], m["eps"]), (0.12, 0.88))
        self.assertEqual(m["str"], 0.14)                             # 1/7

    def test_attore_e_la_lane(self):
        nodes, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        attori = {n.id: n.profile.actor for n in nodes if n.profile}
        self.assertEqual(set(attori.values()), {"Shift Manager"})

    def test_redesign_P1_e_P2_non_hanno_violazioni(self):
        for nome in ("shift_scheduling_P1.bpmn", "shift_scheduling_P2.bpmn"):
            nodes, violations, m = analizza(os.path.join(DATA, nome))
            self.assertEqual(violations, [], nome)
            self.assertEqual((m["eri"], m["eps"], m["str"]), (0.0, 1.0, 0.14), nome)

    def test_P2_cambia_la_lane_non_le_etichette(self):
        p, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P.bpmn"))
        p2, _, _ = analizza(os.path.join(DATA, "shift_scheduling_P2.bpmn"))
        sla = {n.id: n for n in p}["SLA"]
        sla2 = {n.id: n for n in p2}["SLA"]
        self.assertEqual(sla2.profile.actor, "Restaurant Manager")
        self.assertEqual((sla.profile.type, sla.profile.beneficiary, sla.profile.principles),
                         (sla2.profile.type, sla2.profile.beneficiary, sla2.profile.principles))


class Regole(unittest.TestCase):
    DAE = ["Decision", "Assignment", "Evaluation"]

    def test_livelli_coerenti_con_la_tabella_4(self):
        t = task("x", "Assignment", actor="A", ben=["A"], principi=[], sensibili=["d"], criteri=False)
        eng = EthicRuleEngine([t])
        for v in eng.run_all_rules():
            self.assertEqual(v.level, RULE_LEVELS[v.rule_number])

    def test_R1_privacy_per_ogni_tipo(self):
        for tipo in ("Decision", "Assignment", "Evaluation", "Execution"):
            self.assertIn(("t", 1), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["Equity"])]), tipo)
            self.assertNotIn(("t", 1), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["Privacy"])]), tipo)
        self.assertNotIn(("t", 1), regole_violate([task()]))

    def test_R2_fairness(self):
        for tipo in self.DAE:
            self.assertIn(("t", 2), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["Privacy", "Transparency"])]))
            for f in ("Fairness", "Equality", "Equity"):
                self.assertNotIn(("t", 2), regole_violate([task(tipo=tipo, sensibili=["x"], principi=["Privacy", f])]))
        self.assertNotIn(("t", 2), regole_violate([task(tipo="Execution", sensibili=["x"], principi=["Privacy"])]))

    def test_R3_conflitto_di_interessi_normalizza_i_nomi(self):
        for variante in ("shift manager", "SHIFT_MANAGER", "Shift-Manager"):
            t = task(tipo="Assignment", actor="ShiftManager", ben=[variante], criteri=True)
            self.assertIn(("t", 3), regole_violate([t]), variante)
        self.assertNotIn(("t", 3), regole_violate([task(tipo="Decision", actor=None, ben=["X"], criteri=True)]))
        self.assertNotIn(("t", 3), regole_violate([task(tipo="Execution", actor="A", ben=["A"])]))

    def test_R4_R5_R6(self):
        for tipo in self.DAE:
            self.assertIn(("t", 4), regole_violate([task(tipo=tipo, actor=None, criteri=True)]))
            self.assertIn(("t", 5), regole_violate([task(tipo=tipo, criteri=False)]))
        self.assertNotIn(("t", 4), regole_violate([task(tipo="Execution", actor=None)]))
        for tipo in ("Assignment", "Evaluation"):
            self.assertIn(("t", 6), regole_violate([task(tipo=tipo, ben=[], criteri=True)]))
        for tipo in ("Decision", "Execution"):
            self.assertNotIn(("t", 6), regole_violate([task(tipo=tipo, ben=[])]))

    def test_regole_indipendenti_piu_violazioni_sullo_stesso_task(self):
        t = task(tipo="Assignment", actor="Boss", ben=["Boss"], sensibili=["x"], criteri=False)
        self.assertEqual([r for _, r in regole_violate([t])], [1, 2, 3, 5])

    def test_solo_i_task_atomici_sono_analizzati(self):
        gw = task("g", "Decision", criteri=False, type_node="bpmn:exclusiveGateway")
        ev = task("e", "Decision", criteri=False, type_node="bpmn:startEvent")
        self.assertEqual(regole_violate([gw, ev]), [])

    def test_active_rules_e_nessun_accumulo(self):
        t = task(tipo="Decision", criteri=False)
        eng = EthicRuleEngine([t])
        self.assertEqual(len(eng.run_all_rules()), 1)
        self.assertEqual(len(eng.run_all_rules()), 1)                # rieseguire non duplica le violazioni
        self.assertEqual(eng.run_all_rules(active_rules=[1, 2, 3]), [])
        self.assertEqual(eng.calculate_eps_metrics()["r_max"], 3)    # solo R3 applicabile fra le regole attive


class Indicatori(unittest.TestCase):
    def test_na_quando_nessuna_regola_e_applicabile(self):
        eng = EthicRuleEngine([task("a"), task("b")])
        eng.run_all_rules()
        m = eng.calculate_eps_metrics()
        self.assertIsNone(m["eri"])
        self.assertIsNone(m["eps"])
        self.assertEqual(m["str"], 0.0)

    def test_nessun_task_str_na(self):
        eng = EthicRuleEngine([])
        eng.run_all_rules()
        m = eng.calculate_eps_metrics()
        self.assertEqual((m["eri"], m["eps"], m["str"], m["rvc"]), (None, None, None, 0))

    def test_invarianti_su_task_casuali(self):
        rng = random.Random(2026)
        for _ in range(500):
            nodi = [task(f"t{i}", rng.choice(["Decision", "Assignment", "Evaluation", "Execution"]),
                         actor=rng.choice([None, "A", "B"]),
                         ben=rng.sample(["A", "B", "C"], rng.randint(0, 3)),
                         principi=rng.sample(["Fairness", "Equality", "Equity", "Transparency", "Privacy"], rng.randint(0, 5)),
                         sensibili=rng.sample(["x", "y"], rng.randint(0, 2)),
                         criteri=rng.random() < 0.5) for i in range(rng.randint(0, 12))]
            eng = EthicRuleEngine(nodi)
            eng.run_all_rules()
            m = eng.calculate_eps_metrics()
            self.assertEqual(m["rvc"], m["rvc_c"] + m["rvc_h"] + m["rvc_m"])
            self.assertLessEqual(m["r_obs"], m["r_max"])        # ERI in [0, 1]: non puo' piu' superare 1
            if m["eri"] is None:
                self.assertEqual(m["r_max"], 0)
            else:
                self.assertTrue(0 <= m["eri"] <= 1)
                self.assertAlmostEqual(m["eri"] + m["eps"], 1.0, places=2)


# ---------------------------------------------------------------- Tabella 9
def processo_sintetico(n_tasks, tipi_dae, sens_dae, sens_exec, mutazioni=()):
    """Ricostruisce una riga della Tabella 9: conteggi D/A/E, task con dati sensibili e profilo di violazioni."""
    def conforme(tid, tipo, sensibile):
        return task(tid, tipo, actor="Manager", ben=["Employee"],
                    principi=["Equity"] + (["Privacy"] if sensibile else []),
                    sensibili=["Health"] if sensibile else [], criteri=True)
    dae = [conforme(f"dae{i}", t, i < sens_dae) for i, t in enumerate(tipi_dae)]
    exe = [conforme(f"exe{i}", "Execution", i < sens_exec) for i in range(n_tasks - len(tipi_dae))]
    gruppi = {"dae": dae, "exe": exe}
    for regola, gruppo, i in mutazioni:
        p = gruppi[gruppo][i].profile
        if regola == 1: p.principles = [x for x in p.principles if x != "Privacy"]
        elif regola == 2: p.principles = [x for x in p.principles if x not in ("Fairness", "Equality", "Equity")]
        elif regola == 3: p.beneficiary = p.beneficiary + [p.actor]
        elif regola == 4: p.actor = None
        elif regola == 5: p.criteria_defined = False
        elif regola == 6: p.beneficiary = []
    return dae + exe


D, A, E = "Decision", "Assignment", "Evaluation"
# id: (n_task, tipi D/A/E, sens D/A/E, sens exec, mutazioni, |A(P)|, (C,H,M), RVC, ERI, EPS, STR)
TABELLA_9 = {
    "P01": (17, [D] * 2 + [E] * 5, 7, 0, [(2, "dae", 0), (5, "dae", 1)], 40, (1, 1, 0), 2, 0.05, 0.95, 0.41),
    "P02": (9, [D] + [E] * 3, 4, 2, [(1, "exe", 0), (5, "dae", 0)], 25, (1, 1, 0), 2, 0.08, 0.92, 0.67),
    "P03": (30, [D] * 2 + [E] * 3, 5, 0, [(5, "dae", 0)], 28, (0, 1, 0), 1, 0.03, 0.97, 0.17),
    "P04": (9, [E] * 3, 3, 1, [], 19, (0, 0, 0), 0, 0.00, 1.00, 0.44),
    "P05": (5, [E], 0, 0, [(4, "dae", 0)], 4, (0, 1, 0), 1, 0.25, 0.75, 0.00),
    "P06": (8, [E] * 2, 0, 0, [(5, "dae", 0), (6, "dae", 1)], 8, (0, 1, 1), 2, 0.19, 0.81, 0.00),
    "P07": (8, [E] * 2, 0, 0, [(5, "dae", 0), (5, "dae", 1), (6, "dae", 0), (6, "dae", 1)], 8, (0, 2, 2), 4, 0.38, 0.62, 0.00),
    "P10": (14, [E] * 2, 2, 1, [], 13, (0, 0, 0), 0, 0.00, 1.00, 0.21),
}


class Tabella9(unittest.TestCase):
    def controlla(self, pid, nodi, n_a, chm, rvc, eri, eps, str_):
        eng = EthicRuleEngine(nodi)
        eng.run_all_rules()
        m = eng.calculate_eps_metrics()
        with self.subTest(modello=pid):
            self.assertEqual(m["applicabili"], n_a)
            self.assertEqual((m["rvc_c"], m["rvc_h"], m["rvc_m"]), chm)
            self.assertEqual(m["rvc"], rvc)
            self.assertEqual((m["eri"], m["eps"], m["str"]), (eri, eps, str_))

    def test_righe_riproducibili(self):
        for pid, (n, tipi, sd, se, mut, n_a, chm, rvc, eri, eps, str_) in TABELLA_9.items():
            self.controlla(pid, processo_sintetico(n, tipi, sd, se, mut), n_a, chm, rvc, eri, eps, str_)

    def test_P09(self):
        # 3 task (decisione, assegnazione, esecuzione); solo l'assegnazione tratta dati sensibili; R6 violata
        nodi = processo_sintetico(3, [D, A], 0, 0, [(6, "dae", 1)])
        nodi[1].profile.sensitive_data = ["Health"]
        nodi[1].profile.principles = ["Equity", "Privacy"]
        self.controlla("P09", nodi, 9, (0, 0, 1), 1, 0.05, 0.95, 0.33)

    def test_P08_il_profilo_pubblicato_non_e_realizzabile(self):
        """Tabella 9, P08: 1 assignment + 1 evaluation con C/H/M = 1/1/2 (critica = R3, due medie = R6).
        R3 richiede beneficiari non vuoti, R6 richiede beneficiari vuoti su entrambi i task: impossibile."""
        raggiungibili = set()
        combos = list(itertools.product([None, "A"], [[], ["A"], ["X"], ["A", "X"]], [True, False]))
        for x, y in itertools.product(combos, combos):
            nodi = [task("a", A, actor=x[0], ben=x[1], criteri=x[2]), task("e", E, actor=y[0], ben=y[1], criteri=y[2])]
            eng = EthicRuleEngine(nodi)
            eng.run_all_rules()
            m = eng.calculate_eps_metrics()
            raggiungibili.add((m["rvc_c"], m["rvc_h"], m["rvc_m"]))
        self.assertNotIn((1, 1, 2), raggiungibili)
        # il valore stampato (0.44 = 7/16) e' comunque coerente con la formula
        self.assertEqual(round(7 / 16, 2), 0.44)


class ParserEFixer(unittest.TestCase):
    def test_round_trip_con_il_fixer(self):
        origine = os.path.join(DATA, "shift_scheduling_P.bpmn")
        nodi = BpmnParser(origine).parse()
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "annotato.bpmn")
            BpmnAutoFixer.generate_fixed_bpmn(origine, nodi, out)
            nodi2 = BpmnParser(out).parse()
        def firma(lista):
            return [(n.id, n.profile.type, n.profile.actor, n.profile.beneficiary, n.profile.principles,
                     n.profile.sensitive_data, n.profile.criteria_defined) for n in lista if n.profile]
        self.assertEqual(firma(nodi), firma(nodi2))

    def test_il_fixer_non_modifica_le_etichette(self):
        # niente piu' correzioni automatiche (es. responsabile inventato): le etichette escono come sono entrate
        origine = os.path.join(DATA, "shift_scheduling_P.bpmn")
        nodi = BpmnParser(origine).parse()
        prima = {n.id: n.profile.model_dump() if hasattr(n.profile, "model_dump") else vars(n.profile).copy()
                 for n in nodi if n.profile}
        with tempfile.TemporaryDirectory() as d:
            BpmnAutoFixer.generate_fixed_bpmn(origine, nodi, os.path.join(d, "o.bpmn"))
        dopo = {n.id: n.profile.model_dump() if hasattr(n.profile, "model_dump") else vars(n.profile).copy()
                for n in nodi if n.profile}
        self.assertEqual(prima, dopo)

    def test_annotazioni_malformate_generano_avvisi(self):
        xml = ('<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
               'xmlns:ethic="http://ethicbpmn.org/schema/1.0/ethic"><bpmn:process id="p">'
               '<bpmn:userTask id="a" name="A"><bpmn:extensionElements>'
               '<ethic:taskProfile functionalType="decison" criteriaSpecified="true">'
               '<ethic:ethicalPrinciples><ethic:principle name="Honesty"/><ethic:principle name="privacy"/>'
               '</ethic:ethicalPrinciples></ethic:taskProfile></bpmn:extensionElements></bpmn:userTask>'
               '</bpmn:process></bpmn:definitions>')
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.bpmn")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(xml)
            parser = BpmnParser(path)
            nodi = parser.parse()
        self.assertEqual(len(parser.warnings), 2)
        profilo = nodi[0].profile
        self.assertEqual((profilo.type, profilo.principles, profilo.criteria_defined), ("Execution", ["Privacy"], True))


if __name__ == "__main__":
    unittest.main()
