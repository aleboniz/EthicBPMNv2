# src/parser.py
import xml.etree.ElementTree as ET
from src.models import BpmnNode, TaskProfile, FUNCTIONAL_TYPES, ETHICAL_PRINCIPLES


class BpmnParser:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.namespaces = {
            "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
            "ethic": "http://ethicbpmn.org/schema/1.0/ethic",
        }
        self.warnings = []  # annotazioni etiche malformate trovate durante il parsing

    def parse(self) -> list[BpmnNode]:
        tree = ET.parse(self.file_path)
        root = tree.getroot()
        nodes = []

        org_map = {}

        # 1. Estrazione Pool
        collaboration = root.find("bpmn:collaboration", self.namespaces)
        pool_process_map = {}
        if collaboration is not None:
            for participant in collaboration.findall("bpmn:participant", self.namespaces):
                p_id = participant.get("processRef")
                p_name = participant.get("name")
                if p_id:
                    pool_process_map[p_id] = p_name

        # 2. Estrazione Lane
        for process in root.findall("bpmn:process", self.namespaces):
            proc_id = process.get("id")
            pool_name = pool_process_map.get(proc_id)

            lane_set = process.find("bpmn:laneSet", self.namespaces)
            if lane_set is not None:
                for lane in lane_set.findall("bpmn:lane", self.namespaces):
                    lane_name = lane.get("name")

                    for ref in lane.findall("bpmn:flowNodeRef", self.namespaces):
                        node_ref = ref.text.strip() if ref.text else None
                        if node_ref:
                            org_map[node_ref] = {
                                "pool": pool_name,
                                "lane": lane_name,
                            }

        target_tags = [
            "bpmn:startEvent",
            "bpmn:endEvent",
            "bpmn:task",
            "bpmn:serviceTask",
            "bpmn:userTask",
            "bpmn:sendTask",
            "bpmn:businessRuleTask",
            "bpmn:receiveTask",
            "bpmn:exclusiveGateway",
            "bpmn:parallelGateway",
            "bpmn:inclusiveGateway",
            "bpmn:intermediateCatchEvent",
            "bpmn:intermediateThrowEvent",
            "bpmn:boundaryEvent",
            "bpmn:callActivity",
            "bpmn:subProcess",
            "bpmn:manualTask",
            "bpmn:scriptTask",
            "bpmn:eventBasedGateway",
            "bpmn:complexGateway",
        ]

        for process in root.findall("bpmn:process", self.namespaces):
            flows = {}
            for flow in process.findall("bpmn:sequenceFlow", self.namespaces):
                source = flow.get("sourceRef")
                target = flow.get("targetRef")
                if source:
                    flows.setdefault(source, []).append(target)

            for tag in target_tags:
                for elem in process.findall(tag, self.namespaces):
                    node_id = elem.get("id")
                    node_name = elem.get("name")

                    if not node_name:
                        if tag == "bpmn:startEvent":
                            node_name = "Evento di Inizio"
                        elif tag == "bpmn:endEvent":
                            node_name = "Evento di Fine"
                        elif tag == "bpmn:intermediateCatchEvent":
                            node_name = "Evento di Attesa"
                        elif tag == "bpmn:boundaryEvent":
                            node_name = "Evento di Eccezione"
                        elif "Gateway" in tag:
                            node_name = "Bivio Decisionale"
                        elif tag == "bpmn:intermediateThrowEvent":
                            node_name = "Evento di Invio"
                        else:
                            node_name = node_id

                    profile = self._extract_ethic_profile(elem)
                    org_info = org_map.get(node_id, {})
                    if profile is not None:
                        profile.actor = org_info.get("lane") or org_info.get("pool")

                    nodes.append(
                        BpmnNode(
                            id=node_id,
                            name=node_name,
                            type_node=tag,
                            profile=profile,
                            outgoing_flows=flows.get(node_id, []),
                            pool=org_info.get("pool"),
                            lane=org_info.get("lane"),
                        )
                    )

        return self._sort_nodes_by_flow(nodes)

    def _sort_nodes_by_flow(self, nodes_list: list[BpmnNode]) -> list[BpmnNode]:
        nodes_dict = {node.id: node for node in nodes_list}

        start_nodes = [n for n in nodes_list if n.type_node == "bpmn:startEvent"]

        if not start_nodes:
            return [n for n in nodes_list if n.type_node not in ["bpmn:startEvent", "bpmn:endEvent"]]

        visited = set()
        ordered_nodes = []
        queue = [start.id for start in start_nodes]

        tipi_ignorati = ["bpmn:startEvent", "bpmn:endEvent"]

        while queue:
            current_id = queue.pop(0)

            if current_id in visited:
                continue

            visited.add(current_id)
            current_node = nodes_dict.get(current_id)

            if current_node:
                if current_node.type_node not in tipi_ignorati:
                    ordered_nodes.append(current_node)

                for next_id in current_node.outgoing_flows:
                    if next_id not in visited:
                        queue.append(next_id)

        for node in nodes_list:
            if node.id not in visited and node.type_node not in tipi_ignorati:
                ordered_nodes.append(node)

        return ordered_nodes

    def _extract_ethic_profile(self, elem: ET.Element) -> TaskProfile | None:
        ext_elements = elem.find("bpmn:extensionElements", self.namespaces)
        if ext_elements is None:
            return None
        ethic_tag = ext_elements.find("ethic:taskProfile", self.namespaces)
        if ethic_tag is None:
            return None

        def str_to_bool(val) -> bool:
            return str(val).strip().lower() == "true"

        elem_id = elem.get("id")

        try:
            raw_type = (ethic_tag.get("functionalType") or "execution").strip()
            parsed_type = next((t for t in FUNCTIONAL_TYPES if t.lower() == raw_type.lower()), None)
            if parsed_type is None:
                self.warnings.append(f"{elem_id}: functionalType '{raw_type}' non valido, usato 'execution'.")
                parsed_type = "execution"

            parsed_beneficiaries = []
            for b in ethic_tag.findall("ethic:beneficiaries/ethic:beneficiary", self.namespaces):
                role = (b.get("role") or "").strip()
                if role:
                    parsed_beneficiaries.append(role)

            parsed_sensitive = []
            for d in ethic_tag.findall("ethic:sensitiveData/ethic:data", self.namespaces):
                name = (d.get("name") or "").strip()
                if name:
                    parsed_sensitive.append(name)

            parsed_principles = []
            for p in ethic_tag.findall("ethic:ethicalPrinciples/ethic:principle", self.namespaces):
                raw_name = (p.get("name") or "").strip()
                canonical = next((x for x in ETHICAL_PRINCIPLES if x.lower() == raw_name.lower()), None)
                if canonical is None:
                    self.warnings.append(f"{elem_id}: principio etico '{raw_name}' sconosciuto, ignorato.")
                elif canonical not in parsed_principles:
                    parsed_principles.append(canonical)

            requires_review = str_to_bool(ethic_tag.get("requiresReview"))

            review_task = (ethic_tag.get("reviewTask") or "").strip() or None
            if review_task is None:
                rev_elem = ethic_tag.find("ethic:reviewTask", self.namespaces)
                if rev_elem is not None:
                    review_task = (rev_elem.get("taskRef") or rev_elem.get("id") or rev_elem.text or "").strip() or None

            # L'attore (lane/pool) viene assegnato in parse()
            return TaskProfile(
                type=parsed_type,
                criteria_defined=str_to_bool(ethic_tag.get("criteriaSpecified")),
                beneficiary=parsed_beneficiaries,
                principles=parsed_principles,
                sensitive_data=parsed_sensitive,
                requires_review=requires_review,
                review_task=review_task,
            )
        except Exception as e:
            self.warnings.append(f"{elem_id}: errore nel parsing del profilo etico ({e}).")
            print(f"Errore durante il parsing del profilo etico: {e}")
            return None