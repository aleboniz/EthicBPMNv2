# Modifiche per l'allineamento all'articolo

Struttura, nomi dei file, classi, firme dei metodi, stile e doppia lingua (ITA/ENG) del progetto originale
sono stati mantenuti. Sono cambiate solo le parti incoerenti con l'articolo
*Ethics-by-Design in Process Modeling for Fair and Responsible Decision-Making* e alcuni errori.

## File modificati

| File | Cosa cambia | Riferimento |
|---|---|---|
| `src/models.py` | `TaskProfile` diventa la tupla `⟨f_τ, B, EP, sD, c⟩` (+ attore): tipo funzionale, beneficiari, **principi etici**, **dati sensibili come lista**, criteri. Rimossi `EquityAction` e i campi `is_automated`, `acc_owner`, `critical_task`, `equity_*`, `impacts_wellbeing`, `outside_working_hours`, `default_action`. `RuleLevel` a 3 livelli (ERROR/WARNING/SUGGESTION). Costanti `FUNCTIONAL_TYPES`, `ETHICAL_PRINCIPLES`, `ATOMIC_TASK_TYPES`. | Def. 3, Sez. 4.2 |
| `src/rule_engine.py` | Le 12 regole diventano le 6 dell'articolo (R1 Privacy, R2 Fairness, R3 Conflitto di interessi, R4 Responsabilità, R5 Trasparenza, R6 Beneficiari). Stessa struttura (`run_all_rules`, `_check_rule_N_*`, `_add_violation`, `calculate_eps_metrics`). Nuova `_is_applicable` = `app(r, t)`. Pesi 3/2/1. ERI = peso violazioni / peso delle coppie task–regola applicabili; **N/A** (`None`) se nessuna regola è applicabile. Aggiunti RVC (per priorità) e STR. Solo i task atomici sono analizzati. | Tab. 3–5, Sez. 4.3 |
| `src/parser.py` | Legge `ethic:taskProfile` con elementi figli (Listing 1). L'**attore è la lane** (altrimenti il pool). Valori non validi → `parser.warnings` (mostrati nell'app). | Sez. 6, Listing 1 |
| `src/bpmn_fixer.py` | Stessa classe e stesso metodo, ma **non corregge più nulla in automatico** (prima assegnava un `Compliance_Officer`, azzerava `outside_working_hours`, ecc.): scrive nel BPMN le etichette confermate nel formato del Listing 1. Preserva anche gli altri prefissi namespace del file. | Sez. 6 |
| `src/ai_complete.py` | L'LLM propone le etichette dell'articolo (JSON validato). Se l'AI non è disponibile o risponde male, il task entra comunque nell'analisi come "Execution" senza etichette (prima veniva saltato in silenzio e il processo risultava senza violazioni). Solo task atomici. | Sez. 6 |
| `src/ai_assistant.py` | Mappe delle regole a 6; riepilogo dei task con i nuovi campi; rimosso il glossario delle azioni di equità. Il resto (prompt, chiave API, modello) è invariato. | Sez. 6 |
| `src/reporterpdf.py` | Dettaglio task con le nuove etichette; riquadro di sintesi con RVC C/H/M e STR; "N/A" per ERI/EPS non applicabili. | Sez. 6 |
| `app.py` | Form di revisione con i campi dell'articolo (tipo, criteri, principi, dati sensibili, beneficiari; attore in sola lettura); 6 regole selezionabili; metriche con N/A, RVC per priorità e STR; avvisi (AI assente, annotazioni non valide). | Fig. 10 |
| `readme.md`, `.gitignore` | Aggiornati (6 regole, formato XML, test). | |

## File aggiunti
`data/shift_scheduling_P.bpmn`, `_P1.bpmn`, `_P2.bpmn` (esempio della Sez. 5, formato nuovo) e
`tests/test_paper_alignment.py` (21 test).

## Errori corretti
1. **Tipo azzerato:** il form usava `index=2` e riportava sempre "Execution"; ora usa il tipo del task.
2. **Beneficiari:** passavano da lista a stringa (`"['A', 'B']"`) e il fixer li scriveva così nell'XML; ora sono sempre liste.
3. **ERI/EPS:** `r_max` non coincideva con le condizioni delle regole (ERI poteva superare 1 o dare EPS = 1 con errori presenti); ora la stessa `_is_applicable` serve a regole e denominatore.
4. **Falso "nessuna violazione":** senza chiave API i task non annotati venivano saltati; ora entrano nell'analisi con un avviso.
5. **Violazioni accumulate:** rieseguire `run_all_rules` duplicava le violazioni; ora si riparte da zero.
6. **File temporanei condivisi** (`temp_process.bpmn`, `report_audit.pdf`, `Corrected_process.bpmn`): ora hanno un id di sessione, per evitare collisioni tra utenti.
7. **Conflitto di interessi:** il confronto attore/beneficiari ora ignora maiuscole, spazi e punteggiatura ("Shift Manager" = "ShiftManager").

## Lasciato invariato
`interface/bpmn_visualizer.py`, `requirements.txt`, `src/__init__.py`, le immagini e i vecchi file in `data/`.
Sono rimasti anche, volutamente: il nome `BpmnAutoFixer` (anche se non corregge più), la lettura della chiave
`OPENAI_API_KEY` per Groq, il modello `llama-3.1-8b-instant` e la struttura a stadi dell'app.

## Da sapere
* **Vecchi file `.bpmn`** (`data/test_process*.bpmn`, `temp*.bpmn`) usano `ethic:TaskProfile` con attributi: il nuovo parser non li legge come annotati, quindi l'AI li annota di nuovo. I due `temp*.bpmn` sono nel `.gitignore` ma risultano versionati: conviene toglierli da git.
* **CTR, BCR, EAC** non sono implementati, come dichiara la Sez. 6 dell'articolo.
* Punti aperti per la docente: riga **P08** della Tabella 9 non realizzabile con le regole (R3 richiede beneficiari non vuoti, due R6 li richiedono vuoti: `tests/test_paper_alignment.py::test_P08…`); `sD ⊆ D` (i dati sensibili sono nomi, non collegati ai data object BPMN); URI del namespace `ethic` da scegliere; indicare modello/versione dell'LLM; pubblicare i 10 BPMN annotati della valutazione.

## Test
```
python -m unittest discover -s tests -t .
```
