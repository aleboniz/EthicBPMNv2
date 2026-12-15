# EthicBPMNv2

Versione 2.0 del prototipo **EthicBPMN** allineata al framework e alla formalizzazione presentati nell'articolo *Ethics-by-Design in Process Modeling for Fair and Responsible Decision-Making* (B. Oliboni, E. Quintarelli, 2026), a partire dal lavoro di tesi magistrale (A. Bonizzato, C. Messali).

È possibile provare il software direttamente online tramite la web app su Streamlit all'indirizzo [https://ethicbpmnv2.streamlit.app/](https://ethicbpmnv2.streamlit.app/).
---

## Descrizione del Progetto

**EthicBPMN** è un prototipo in Python per la modellazione, la verifica e l'analisi etica di processi di business in formato **BPMN** (`.bpmn` / XML).

Il software estrae i nodi del diagramma (focalizzandosi sulle attività atomiche e ricavando l'attore responsabile dalla *lane* BPMN), associa a ciascun task la tupla delle annotazioni etiche $\langle \text{tipo funzionale}, \text{beneficiari}, \text{principi etici}, \text{dati sensibili}, \text{criteri} \rangle$ — che il progettista rivede e conferma manualmente (*human-in-the-loop*) — ed esegue una verifica deterministica basata su un catalogo di **8 regole formali (R1–R8)**:

* **R1 — Privacy** (*ERROR* / Critica): verifica che il trattamento di dati sensibili sia associato al principio *Privacy*.
* **R2 — Fairness** (*ERROR* / Critica): verifica che attività di decisione, assegnazione o valutazione che trattano dati sensibili considerino almeno un principio di equità (*Fairness*, *Equality*, *Equity*).
* **R3 — Conflict of Interest** (*ERROR* / Critica): verifica che l'attore responsabile non figuri tra i beneficiari del task.
* **R4 — Accountability** (*WARNING* / Alta): verifica che sia presente un attore responsabile identificato per il task.
* **R5 — Transparency** (*WARNING* / Alta): verifica che i criteri alla base del task siano esplicitati.
* **R6 — Beneficiary Identification** (*SUGGESTION* / Media): verifica che i beneficiari dei task di assegnazione o valutazione siano indicati.
* **R7 — Cross-Task Evaluation Independence** (*WARNING* / Alta): verifica che un task di valutazione non sia svolto dallo stesso ruolo organizzativo che in precedenza, lungo il control flow, ha trattato dati sensibili sugli stessi beneficiari.
* **R8 — Independent Review Enforcement** (*WARNING* / Alta): verifica che i task che richiedono revisione siano associati a un task di tipo review con ruolo distinto e senza percorsi di bypass verso la fine del processo.

Le regole sono valutate in modo indipendente e deterministico su una rappresentazione astratta del task. Al termine dell'analisi, la dashboard mostra:

* gli indicatori di processo: **EPS** (*Ethical-rule Process Score* $= 1 - \text{ERI}$), **ERI** (*Ethical Risk Index* con pesi `3` per *ERROR*, `2` per *WARNING* e `1` per *SUGGESTION*), **RVC** (*Rule Violation Count*, totale e distinto per priorità) e **STR** (*Sensitive Task Ratio*). Quando non vi sono regole applicabili al processo, `ERI` ed `EPS` risultano `N/A`;
* la visualizzazione interattiva del processo BPMN con evidenziazione delle criticità rilevate;
* l'esportazione del **Report PDF** di audit e del file **`.bpmn` annotato** con le etichette salvate in `<bpmn:extensionElements>` (`<ethic:taskProfile>`), senza duplicare l'attore già espresso tramite la *lane* BPMN.

> **Nota metodologica:** il software non applica correzioni automatiche al processo né certifica la conformità etica sostanziale; le regole verificano la coerenza e la completezza delle annotazioni per supportare il progettista nell'analisi e nell'eventuale reingegnerizzazione (*TO-BE*) del processo.

---

## Modulo AI di Supporto (Commentato per Default)

Nell'architettura del framework, un modello linguistico (es. `llama-3.1-8b-instant` su [GroqCloud](https://console.groq.com/)) può essere impiegato esclusivamente come supporto *human-in-the-loop* (suggerimento iniziale delle etichette, spiegazioni contestuali e proposte di reingegnerizzazione), senza mai determinare l'esito della verifica deterministica.

Per garantire l'eseguibilità immediata del prototipo senza richiedere chiavi API o configurazioni esterne, il modulo AI (`src/ai_assistant.py` e `src/ai_complete.py`) è **implementato ma commentato di default** e privo di chiavi API. Per riattivarlo:

1. Inserisci la chiave API di GroqCloud nella variabile d'ambiente / `.env` o in `st.secrets`.
2. Decommenta i blocchi contrassegnati con `[ATTIVA AI]` in `src/ai_assistant.py` e `src/ai_complete.py`.

---

## Guida all'Installazione e Avvio

È richiesto **Python 3.10+**. Dalla cartella del progetto:

### 1. Crea l'ambiente virtuale

```bash
python -m venv venv
```

### 2. Attiva l'ambiente virtuale

* **Windows:**
  ```powershell
  .\venv\Scripts\activate
  ```
* **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### 3. Installa le dipendenze

```bash
pip install -r requirements.txt
```

### 4. Avvia l'applicazione web (Streamlit)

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

### Ruolo dei principali file

| Modulo / File | Responsabilità principale |
| :--- | :--- |
| `app.py` | Entry point Streamlit e coordinamento del flusso *human-in-the-loop* nell'interfaccia. |
| `src/models.py` | Definizione delle strutture dati di dominio (`BpmnNode`, `TaskProfile`, `RuleLevel`, violazioni). |
| `src/parser.py` | Parsing del file BPMN/XML, risoluzione delle *lane* e lettura/validazione di `<ethic:taskProfile>`. |
| `src/rule_engine.py` | Valutazione deterministica delle regole **R1–R8** e calcolo delle metriche (`RVC`, `ERI`, `EPS`, `STR`). |
| `src/bpmn_visualizer.py` | Rendering grafico del processo BPMN con evidenziazione delle violazioni. |
| `src/bpmn_fixer.py` | Esportazione del diagramma `.bpmn` aggiornato mantenendo le annotazioni etiche. |
| `src/reporterpdf.py` | Generazione del report PDF di analisi etica. |
| `src/ai_assistant.py` / `src/ai_complete.py` | Moduli opzionali (commentati di default) per assistenza e completamento/proposte tramite LLM. |
| `tests/test.py` | Suite di unit test (`unittest`) su parser, regole, metriche, *round-trip* XML e casi di studio. |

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
