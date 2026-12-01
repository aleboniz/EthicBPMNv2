# EthicBPMN

## Descrizione del Progetto
**EthicBPMN** è un motore di validazione (Rule Engine) scritto in Python per l'analisi basata sui principi etici dei business process. 

Il software prende in input file di processo standard (`.bpmn` in formato XML), se non rispettano EthicBPMN grazie all'Intelligenza Artificiale vengono arricchiti proponendo, per ogni task, le **etichette etiche** `⟨tipo funzionale, beneficiari, principi etici, dati sensibili, criteri⟩`, che il designer rivede e conferma prima dell'analisi. Il sfotware analizza il processo applicando un'architettura di validazione a due livelli:

1. **Hard Compliance (Analisi Deterministica):** Un parser incrocia la topologia del diagramma (i costrutti BPMN) con i parametri etici della matrice EthicBPMN per rilevare violazioni delle 6 regole etiche R1–R6 (Privacy, Equità, Conflitto di interessi, Responsabilità, Trasparenza, Identificazione dei beneficiari), classificate come errori (critiche), avvisi (alte) e suggerimenti (medie). L'attore di un task è la sua lane BPMN.
2. **Soft Compliance (Analisi Semantica):** Un'integrazione con LLM (Intelligenza Artificiale) analizza il contesto semantico dei nodi per suggerire ulteriori ottimizzazioni. L'LLM non partecipa mai alla valutazione delle regole: suggerisce etichette, spiegazioni e proposte di redesign.
Il progetto utilizza **Llama-3.1-8b-instant** ospitato sull'infrastruttura di [GroqCloud](https://console.groq.com/), un'architettura hardware che garantisce un'inferenza ad alta velocità e che offre l'utilizzo perfetto per un progetto accademico come questo.
Le API di Groq sono progettate per essere compatibili al 100% con lo standard di mercato.

Dopo l'analisi la dashboard mostrerà i punteggi relativi all'analisi etica del processo (EPS, ERI, numero di violazioni per priorità e Sensitive Task Ratio; ERI ed EPS sono "N/A" se nessuna regola è applicabile), una rappresentazione grafica del processo con indicazione degli elementi BPMN problematici e un resoconto dell'analisi LLM.
L'output finale è un **Ethical Audit Report** formattato in PDF e scaricabile direttamente dalla dashboard, contenente i log degli errori classificati e il feedback dell'Intelligenza Artificiale.
Dalla dashboard è possibile scaricare anche un ulteriore file in formato .bpmn con le etichette etiche confermate, salvate come elementi di estensione standard (`ethic:taskProfile`). Il file non viene corretto automaticamente: le violazioni si risolvono modificando etichette o processo (reingegnerizzazione), eventualmente seguendo i suggerimenti proposti dal software.

NB: i problemi etici non vengono risolti dal software, ma tramite reingegnerizzazione del processo, anche basata sui suggerimenti proposti dal software. Le regole verificano la coerenza e la completezza delle annotazioni, non la conformità etica del processo.

---

## Guida all'Installazione

Per eseguire questo progetto, è necessario utilizzare un **Ambiente Virtuale Python** per mantenere le librerie isolate, di seguito i passaggi:

### 1. Creare l'ambiente virtuale
Nella cartella del progetto lanciare il comando (valido su Windows, Mac o Linux): python -m venv venv

### 2. Attivare l'Ambiente Virtuale
- Su Windows: .\venv\Scripts\activate
- Su Mac/Linux: source venv/bin/activate

### 3. Installare le dipendenze
pip install -r requirements.txt

### 4. Eseguire il software
streamlit run app.py

### 5. Formato delle annotazioni
Le etichette etiche di un task sono salvate nel file BPMN (Listing 1 dell'articolo):

```xml
<bpmn:userTask id="CMA" name="Crew Members Assignment">
  <bpmn:extensionElements>
    <ethic:taskProfile functionalType="assignment" criteriaSpecified="true">
      <ethic:beneficiaries><ethic:beneficiary role="Employee"/></ethic:beneficiaries>
      <ethic:ethicalPrinciples><ethic:principle name="Equity"/><ethic:principle name="Privacy"/></ethic:ethicalPrinciples>
      <ethic:sensitiveData><ethic:data name="Availability"/><ethic:data name="Disability"/></ethic:sensitiveData>
    </ethic:taskProfile>
  </bpmn:extensionElements>
</bpmn:userTask>
```

Nella cartella `data/` ci sono `shift_scheduling_P.bpmn` (processo originale della Sez. 5 dell'articolo) e le due versioni ridisegnate `shift_scheduling_P1.bpmn` e `shift_scheduling_P2.bpmn`.

### 6. Test
Richiede Python 3.10 o superiore. Dalla cartella del progetto:

python -m unittest discover -s tests -t .

I test verificano le regole, l'esempio della Sez. 5 (RVC = 3, ERI ≈ 0.12, EPS ≈ 0.88, STR = 1/7) e le righe della Tabella 9.
