# EthicBPMNv2

Version 2.0 of the EthicBPMN prototype, aligned with the framework and formalization presented in the paper "Ethics-by-Design in Process Modeling for Fair and Responsible Decision-Making" (B. Oliboni, E. Quintarelli, 2026), and building on the work carried out in the Master's thesis by A. Bonizzato and C. Messali.

The software can be tested directly online via the Streamlit web application at [https://ethicbpmnv2.streamlit.app/](https://ethicbpmnv2.streamlit.app/).

---

## Project Description

**EthicBPMN** is a Python-based prototype for modeling, verifying, and performing ethical analysis of **BPMN** business processes  (`.bpmn` / XML).

The software extracts the nodes of the diagram, focusing on atomic activities and deriving the responsible actor from the BPMN lane. It then associates each task with a tuple of ethical annotations, $\langle \text{functional type}, \text{beneficiaries}, \text{ethical principles}, \text{sensitive data}, \text{criteria} \rangle$, which is reviewed and manually confirmed by the designer in a human-in-the-loop process. Finally, it performs a deterministic verification based on a catalog of **8 formal rules (R1–R8)**:

* **R1 — Privacy** (*ERROR* / Critical): verifies that the processing of sensitive data is associated with the Privacy principle.
* **R2 — Fairness** (*ERROR* / Critical): verifies that decision-making, allocation, or evaluation activities involving sensitive data consider at least one fairness-related principle (*Fairness*, *Equality*, *Equity*).
* **R3 — Conflict of Interest** (*ERROR* / Critical): verifies that the responsible actor is not included among the beneficiaries of the task.
* **R4 — Accountability** (*WARNING* / High): verifies that an identified responsible actor is associated with the task.
* **R5 — Transparency** (*WARNING* / High): verifies that the criteria underlying the task are explicitly specified.
* **R6 — Beneficiary Identification** (*SUGGESTION* / Medium): verifies that the beneficiaries of allocation or evaluation tasks are explicitly identified.
* **R7 — Cross-Task Evaluation Independence** (*WARNING* / High): verifies that an evaluation task is not performed by the same organizational role that, earlier in the control flow, processed sensitive data concerning the same beneficiaries.
* **R8 — Independent Review Enforcement** (*WARNING* / High): verifies that tasks requiring review are associated with a review task performed by a distinct role and that no bypass paths exist leading directly to the end of the process.

The rules are evaluated independently and deterministically on an abstract representation of each task. At the end of the analysis, the dashboard displays:

* process metrics: **EPS** (*Ethical-rule Process Score* $= 1 - \text{ERI}$), **ERI** (*Ethical Risk Index* with weight `3` for *ERROR*, `2` for *WARNING* and `1` for *SUGGESTION*), **RVC** (*Rule Violation Count*, total and distinct for each rule priority) and **STR** (*Sensitive Task Ratio*). When no rules are applicable to the process, `ERI` and `EPS` are set to `N/A`;
* the interactive visualization of the BPMN process, highlighting the identified critical issues;
* the export of the **PDF Audit Report** and the **annotated file `.bpmn`** with the labels saved into `<bpmn:extensionElements>` (`<ethic:taskProfile>`), without duplicating the actor already specified by the BPMN *lane*.

> **Methodological note:** the software does not automatically apply corrections to the process, nor does it certify substantive ethical compliance; the rules verify the consistency and completeness of the annotations to support the designer in the analysis and possible reengineering (*TO-BE*) of the process.

---

## Optional AI Support Module (Commented Out by Default)

Within the framework architecture, a language model (e.g., `llama-3.1-8b-instant` on [GroqCloud](https://console.groq.com/)) may be used exclusively as *human-in-the-loop* support for tasks such as initial label suggestions, contextual explanations, and reengineering proposals, without ever determining the outcome of the deterministic verification.

To ensure that the prototype can be run immediately without requiring API keys or external configuration, the AI module (`src/ai_assistant.py` and `src/ai_complete.py`) is **implemented but commented out by default** and does not include any API keys. To re-enable it:

1. Set the GroqCloud API key in the environment variable / `.env` or in `st.secrets`.
2. Uncomment the blocks marked with `[ATTIVA AI]` in `src/ai_assistant.py` and `src/ai_complete.py`.

---

## Installation and setup guide

**Python 3.10+** is required. From the project directory:

### 1. Create the virtual environment

```bash
python -m venv venv
```

### 2. Activate the virtual environment

* **Windows:**
  ```powershell
  .\venv\Scripts\activate
  ```
* **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### 3. Install the dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the web application (Streamlit)

```bash
streamlit run app.py
```

---

## Software Architecture

The prototype follows a modular pipeline architecture: the BPMN model is read, transformed into typed data structures, verified by a deterministic rule engine, visualized or exported, and optionally complemented by LLM-based support functions.

### Processing Flow

1. **Parsing and modelling (`src/parser.py` $\rightarrow$ `src/models.py`):** `BpmnParser` reads the `.bpmn` (XML) file, extracts the process nodes, maps the *lanes* to roles/actors, reads the `<ethic:taskProfile>` annotations (recording any *warnings* for non-canonical values), and instantiates the data models (`BpmnNode`, `TaskProfile`, violations, and severity levels) defined in `src/models.py`.
2. **Deterministic Verification and Metrics (`src/rule_engine.py`):** `EthicRuleEngine` evaluates rules **R1–R8** on the atomic tasks and the process *control flow*, producing the detected violations and computing the quantitative indicators (`RVC`, `ERI`, `EPS`, `STR`).
3. **Optional AI Support (`src/ai_assistant.py`, `src/ai_complete.py`):** when enabled, they provide suggestions for ethical annotations, explanations of identified issues, and ideas for process *redesign*, without altering the deterministic rule engine.
4. **Visualization, Correction, Export, and Reporting (`interface/bpmn_visualizer.py`, `src/bpmn_fixer.py`, `src/reporterpdf.py`):**
   * `interface/bpmn_visualizer.py` generates a visual representation of the process, highlighting nodes with identified critical issues.
   * `BpmnAutoFixer` (`src/bpmn_fixer.py`) serializes the updated model into a new `.bpmn` file, preserving the ethical annotations in `<bpmn:extensionElements>`.
   * `src/reporterpdf.py` generates the audit PDF report, including a summary of the metrics and detected violations.
5. **User Interface (`app.py`):** orchestrates the entire workflow within the Streamlit web application, managing file upload, *human-in-the-loop* review of ethical profiles, execution of the analysis, visualization of the results, and download of the `.bpmn` and PDF files.

---

## Annotation XML Template (`<ethic:taskProfile>`)

The confirmed annotations are stored in `<bpmn:extensionElements>` according to the schema shown in Listing 1 of the paper:

```xml
<bpmn:userTask id="CMA" name="Crew Members Assignment">
  <bpmn:extensionElements>
    <ethic:taskProfile functionalType="assignment" criteriaSpecified="true">
      <ethic:beneficiaries>
        <ethic:beneficiary role="Employee"/>
      </ethic:beneficiaries>
      <ethic:ethicalPrinciples>
        <ethic:principle name="Equity"/>
        <ethic:principle name="Privacy"/>
      </ethic:ethicalPrinciples>
      <ethic:sensitiveData>
        <ethic:data name="Availability"/>
        <ethic:data name="Disability"/>
      </ethic:sensitiveData>
    </ethic:taskProfile>
  </bpmn:extensionElements>
</bpmn:userTask>
```

---

## Validation and Testing

The folder tests/ (and in particular the file tests/test.py) contains a suite of unit tests based on unittest, designed to verify the technical correctness and methodological consistency of the prototype.   

The implemented tests verify that BpmnParser, EthicRuleEngine, and the computation of the metrics (ERI, EPS, RVC, STR) remain consistent as the code or example models evolve. They also verify the rules and edge cases by testing the applicability and violation conditions of rules R1–R8, checking the alignment of the prototype with the framework presented in the paper, particularly with respect to the "Shift scheduling" case study (Section 5), models P, P1, and P2.

Finally, they verify the XML round trip and parsing warnings: they check that exporting to .bpmn format preserves the ethical annotations and that non-canonical or malformed values in the XML generate explicit warnings without preventing the parsing process.  

### How to run the tests

With the virtual environment activated, from the project’s root directory run:
```bash
python -m unittest discover -s tests -t .
```
