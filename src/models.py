# src/models.py
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

# Task functional types and ethical principles
FUNCTIONAL_TYPES = ["decision", "assignment", "evaluation", "execution", "review"]
ETHICAL_PRINCIPLES = ["fairness", "equality", "equity", "transparency", "privacy"]

# Only atomic activities (tasks) are analyzed; events, gateways, and subprocesses are excluded
ATOMIC_TASK_TYPES = [
    'bpmn:task', 'bpmn:serviceTask', 'bpmn:userTask',
    'bpmn:sendTask', 'bpmn:businessRuleTask', 'bpmn:receiveTask'
]

# Priority levels
class RuleLevel(str, Enum):
    ERROR = "CRITICA"
    WARNING = "ALTA"
    SUGGESTION = "MEDIA"

class TaskProfile(BaseModel):
    # Descriptive parameters
    type: str = "execution"                                  # f_tau: decision | assignment | evaluation | execution | review
    actor: Optional[str] = None                              # a: BPMN lane of the task (not saved in the XML extension)
    beneficiary: List[str] = Field(default_factory=list)     # B: beneficiaries / stakeholders affected by the activity
    requires_review: bool = False                            # R8: requires independent review?
    review_task: Optional[str] = None                        # R8: reference to the associated 'review' task
    
    # Ethical parameters
    principles: List[str] = Field(default_factory=list)      # EP: ethical principles to consider (ETHICAL_PRINCIPLES)
    sensitive_data: List[str] = Field(default_factory=list)  # sD: sensitive data processed by the task
    criteria_defined: bool = False                           # c: criteria explicitly defined?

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