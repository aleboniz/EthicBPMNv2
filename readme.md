# EthicBPMNv2

Version 2.0 of the EthicBPMN prototype, based on the framework and formalization presented in the paper "Ethics-by-Design in Process Modeling for Fair and Responsible Decision-Making" (B. Oliboni, E. Quintarelli, 2026), and building on the work carried out in the Master's thesis by A. Bonizzato and C. Messali.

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
* **R7 — Cross-Task Evaluation Independence** (*WARNING* / High): verifies that an evaluation task is not performed by the same organizational role that previously, along the control flow, processed sensitive data concerning the same beneficiaries.
* **R8 — Independent Review Enforcement** (*WARNING* / High): verifies that tasks requiring review are associated with a review task performed by a distinct role and that no bypass paths exist leading directly to the end of the process.

The rules are evaluated independently and deterministically on an abstract representation of each task. At the end of the analysis, the dashboard displays:

* process metrics: **EPS** (*Ethical-rule Process Score* $= 1 - \text{ERI}$), **ERI** (*Ethical Risk Index* with weight `3` for *ERROR*, `2` for *WARNING* and `1` for *SUGGESTION*), **RVC** (*Rule Violation Count*, total and distinct for each rule priority) and **STR** (*Sensitive Task Ratio*). When no rules are applicable to the process, `ERI` and `EPS` are set to `N/A`;
* the interactive visualization of the BPMN process, highlighting the identified critical issues;
* the export of the audit **PDF Report** and the annotated file **`.bpmn` annotato** with the labels saved into `<bpmn:extensionElements>` (`<ethic:taskProfile>`), without duplicating the actor already specified by the BPMN *lane*.

> **Methodological note:** the software does not automatically apply corrections to the process, nor does it certify substantive ethical compliance; the rules verify the consistency and completeness of the annotations to support the designer in the analysis and possible reengineering (*TO-BE*) of the process.

---

## AI Support Module (Commented Out by Default)

Nell'architettura del framework, un modello linguistico (es. `llama-3.1-8b-instant` su [GroqCloud](https://console.groq.com/)) può essere impiegato esclusivamente come supporto *human-in-the-loop* (suggerimento iniziale delle etichette, spiegazioni contestuali e proposte di reingegnerizzazione), senza mai determinare l'esito della verifica deterministica.

Per garantire l'eseguibilità immediata del prototipo senza richiedere chiavi API o configurazioni esterne, il modulo AI (`src/ai_assistant.py` e `src/ai_complete.py`) è **implementato ma commentato di default** e privo di chiavi API. Per riattivarlo:

1. Inserisci la chiave API di GroqCloud nella variabile d'ambiente / `.env` o in `st.secrets`.
2. Decommenta i blocchi contrassegnati con `[ATTIVA AI]` in `src/ai_assistant.py` e `src/ai_complete.py`.

---

## Installation and setup guide

**Python 3.10+** is required. From the project directory:

### 1. Build the virtual environment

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

### 4. Run the mobile application (Streamlit)

```bash
streamlit run app.py
```

---

## Architettura del Software

Il prototipo segue un'architettura modulare a pipeline: il modello BPMN viene letto e trasformato in strutture dati tipizzate, verificato tramite motore di regole deterministiche, visualizzato o esportato e, opzionalmente, affiancato da funzioni di supporto basate su LLM.

### Flusso di elaborazione

1. **Parsing e modellazione (`src/parser.py` $\rightarrow$ `src/models.py`):** `BpmnParser` legge il file `.bpmn` (XML), estrae i nodi del processo, associa le *lane* come ruoli/attori, legge le annotazioni `<ethic:taskProfile>` (registrando eventuali *warning* su valori non canonici) e istanzia i modelli dati (`BpmnNode`, `TaskProfile`, violazioni e livelli di severità) definiti in `src/models.py`.
2. **Verifica deterministica e metriche (`src/rule_engine.py`):** `EthicRuleEngine` valuta le regole **R1–R8** sui task atomici e sul *control flow* del processo, producendo le violazioni rilevate e calcolando gli indicatori quantitativi (`RVC`, `ERI`, `EPS`, `STR`).
3. **Supporto AI opzionale (`src/ai_assistant.py`, `src/ai_complete.py`):** quando attivati, forniscono suggerimenti sulle annotazioni etiche, spiegazioni delle criticità e spunti per il *redesign* senza alterare il motore deterministico.
4. **Visualizzazione, correzione/esportazione e reporting (`src/bpmn_visualizer.py`, `src/bpmn_fixer.py`, `src/reporterpdf.py`):**
   * `src/bpmn_visualizer.py` genera la rappresentazione visuale del processo evidenziando i nodi con criticità.
   * `BpmnAutoFixer` (`src/bpmn_fixer.py`) serializza il modello aggiornato in un nuovo file `.bpmn` preservando le annotazioni etiche in `<bpmn:extensionElements>`.
   * `src/reporterpdf.py` compone il report PDF di audit con sintesi delle metriche e delle violazioni.
5. **Interfaccia utente (`app.py`):** orchestra l'intero flusso nell'applicazione web Streamlit, gestendo caricamento del file, revisione *human-in-the-loop* dei profili etici, esecuzione dell'analisi, visualizzazione dei risultati e download di `.bpmn` e PDF.

---

## Formato XML delle Annotazioni (`<ethic:taskProfile>`)

Le annotazioni confermate vengono salvate in `<bpmn:extensionElements>` secondo lo schema del Listing 1 dell'articolo:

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

## Test e Validazione

La cartella tests/ (in particolare tests/test.py) contiene una suite di unit test basata su unittest pensata per verificare la correttezza tecnica e la coerenza metodologica del prototipo.   

I test implementati verificano che BpmnParser, EthicRuleEngine e il calcolo delle metriche (ERI, EPS, RVC, STR) restino coerenti al variare del codice o dei modelli di esempio. Verificano le regole e i casi limite: testano le condizioni di applicabilità e di violazione delle regole R1–R8, controllando l'allineamento del prototipo con il framework dell'articolo, in particolare sul caso di studio dello "shift scheduling" (Sezione 5), modelli P, P1 e P2.

Infine verificano il round-trip XML e i warning di parsing: controllano che l'esportazione nel formato .bpmn preservi le annotazioni etiche e che i valori non canonici o malformati nell'XML generino avvisi espliciti senza bloccare il parsing.   

### Come eseguire i test

Con l'ambiente virtuale attivo, posizionarsi nella cartella principale del progetto ed eseguire:
```bash
python -m unittest discover -s tests -t .
```
