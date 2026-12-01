# src/models.py
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

# Tipi funzionali del task (f_tau) e principi etici (EP) previsti dall'articolo (Def. 3, Sez. 4.1)
FUNCTIONAL_TYPES = ["decision", "assignment", "evaluation", "execution"]
ETHICAL_PRINCIPLES = ["fairness", "equality", "equity", "transparency", "privacy"]

# Solo le attivita' atomiche (task) vengono analizzate; eventi, gateway e sottoprocessi sono esclusi (Sez. 6.1)
ATOMIC_TASK_TYPES = [
    'bpmn:task', 'bpmn:serviceTask', 'bpmn:userTask',
    'bpmn:sendTask', 'bpmn:businessRuleTask', 'bpmn:receiveTask'
]

class RuleLevel(str, Enum):
    ERROR = "CRITICA"
    WARNING = "ALTA"
    SUGGESTION = "MEDIA"

class TaskProfile(BaseModel):
    # Parametri Descrittivi
    type: str = "execution"                        # f_tau: decision | assignment | evaluation | execution
    actor: Optional[str] = None                    # a: lane BPMN del task (non salvato nell'estensione XML)
    beneficiary: List[str] = Field(default_factory=list)   # B: beneficiari / interessati dall'attivita'
    
    # Parametri Etici
    principles: List[str] = Field(default_factory=list)    # EP: principi etici da considerare (ETHICAL_PRINCIPLES)
    sensitive_data: List[str] = Field(default_factory=list)# sD: dati sensibili trattati dal task
    criteria_defined: bool = False                 # c: criteri esplicitati?

class BpmnNode(BaseModel):
    id: str
    name: str
    type_node: str # es. 'bpmn:serviceTask', 'bpmn:userTask', 'bpmn:exclusiveGateway'
    profile: Optional[TaskProfile] = None
    outgoing_flows: List[str] = Field(default_factory=list)
    pool: Optional[str] = None
    lane: Optional[str] = None

class Violation(BaseModel):
    rule_number: int
    rule_name: str
    level: RuleLevel
    target_node: str
    message: str