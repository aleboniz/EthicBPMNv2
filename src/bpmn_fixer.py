# src/bpmn_fixer.py
import xml.etree.ElementTree as ET
from src.models import BpmnNode, ATOMIC_TASK_TYPES


class BpmnAutoFixer:
    @staticmethod
    def generate_fixed_bpmn(original_file_path: str, nodes: list[BpmnNode], output_path: str = "fixed_process.bpmn"):
        # Registrazione namespace originali
        ET.register_namespace('bpmn', 'http://www.omg.org/spec/BPMN/20100524/MODEL')
        ET.register_namespace('bpmndi', 'http://www.omg.org/spec/BPMN/20100524/DI')
        ET.register_namespace('dc', 'http://www.omg.org/spec/DD/20100524/DC')
        ET.register_namespace('di', 'http://www.omg.org/spec/DD/20100524/DI')
        ET.register_namespace('ethic', 'http://ethicbpmn.org/schema/1.0/ethic')

        # Preserva anche gli altri prefissi dichiarati nel file originale
        for _, (prefix, uri) in ET.iterparse(original_file_path, events=('start-ns',)):
            try:
                ET.register_namespace(prefix, uri)
            except ValueError:
                pass

        tree = ET.parse(original_file_path)
        root = tree.getroot()
        namespaces = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL'}
        ethic_ns = '{http://ethicbpmn.org/schema/1.0/ethic}'
        bpmn_ns = '{http://www.omg.org/spec/BPMN/20100524/MODEL}'

        node_dict = {n.id: n for n in nodes}
        atomic_tags = set(ATOMIC_TASK_TYPES)

        # Analisi XML (include eventuali task annidati in sottoprocessi, escludendo i sottoprocessi)
        for process in root.findall('bpmn:process', namespaces):
            for elem in process.iter():
                if elem.tag not in atomic_tags:
                    continue
                node_id = elem.get('id')
                if node_id in node_dict:
                    node = node_dict[node_id]
                    if node.profile:
                        # Nessuna correzione automatica: vengono salvate le annotazioni confermate dal designer.
                        ext_elem = elem.find('bpmn:extensionElements', namespaces)
                        if ext_elem is None:
                            ext_elem = ET.Element(bpmn_ns + 'extensionElements')
                            elem.insert(0, ext_elem)

                        old_profile = ext_elem.find(ethic_ns + 'taskProfile')
                        if old_profile is not None:
                            ext_elem.remove(old_profile)

                        profile_attrs = {
                            'functionalType': str(node.profile.type or "execution").strip().lower(),
                            'criteriaSpecified': str(bool(node.profile.criteria_defined)).lower(),
                            'requiresReview': str(bool(getattr(node.profile, "requires_review", False))).lower(),
                        }
                        review_task = (getattr(node.profile, "review_task", None) or "").strip()
                        if review_task:
                            profile_attrs['reviewTask'] = review_task

                        new_profile = ET.Element(ethic_ns + 'taskProfile', profile_attrs)

                        beneficiaries = node.profile.beneficiary
                        if isinstance(beneficiaries, str):
                            beneficiaries = beneficiaries.split(',')
                        beneficiaries = [str(b).strip() for b in (beneficiaries or []) if str(b).strip()]
                        if beneficiaries:
                            group = ET.SubElement(new_profile, ethic_ns + 'beneficiaries')
                            for b in beneficiaries:
                                ET.SubElement(group, ethic_ns + 'beneficiary', {'role': b})

                        principles = [str(pr).strip() for pr in (node.profile.principles or []) if str(pr).strip()]
                        if principles:
                            group = ET.SubElement(new_profile, ethic_ns + 'ethicalPrinciples')
                            for pr in principles:
                                ET.SubElement(group, ethic_ns + 'principle', {'name': pr})

                        sensitive_data = [str(d).strip() for d in (node.profile.sensitive_data or []) if str(d).strip()]
                        if sensitive_data:
                            group = ET.SubElement(new_profile, ethic_ns + 'sensitiveData')
                            for d in sensitive_data:
                                ET.SubElement(group, ethic_ns + 'data', {'name': d})

                        ext_elem.append(new_profile)

        # Salva nuovo file
        tree.write(output_path, encoding='utf-8', xml_declaration=True)
        return output_path