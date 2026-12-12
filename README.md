# Risultati dei modelli · previsione della potenza fotovoltaica

Dashboard interattiva con i risultati dei modelli sviluppati per la tesi triennale, organizzata per dataset:

- **Generation data**: confronto tra LSTM esogena e LSTM endogena, una pagina per ogni
  modello, esploratore del periodo di test, architetture e grafici originali.
- **Monomega Abruzzo**: confronto tra le configurazioni LSTM endogene (finestra, orizzonte, celle), dettaglio di
  una configurazione, esploratore del test, architetture e grafici originali.

Apri la dashboard: **https://marcodezan.github.io/Tesi-triennale/**

La pagina funziona interamente nel browser; i dati sono già inclusi in `data.js`.

## Come è fatta (prestazioni)

- `data.js` contiene solo i dati che servono subito (circa 2 MB). Le serie del test, la potenza dei fogli di
  Generation data e le serie delle reti con lo stato aggiornato sono in `data/*.js` e la pagina le carica solo quando
  una pagina le usa.
- Dopo aver rigenerato `data.js` con `build_dashboard.py`, lancia:

  ```sh
  python tools/split_data.py
  ```

  Lo script divide il file e controlla che i dati ricomposti siano identici, carattere per carattere, all'originale;
  se il controllo fallisce non modifica niente. Se lo dimentichi la pagina funziona lo stesso, solo più lenta.
- `vendor/plotly.min.js` contiene solo i tipi di grafico usati (vedi `tools/plotly/README.md`), si carica in
  parallelo alla pagina e ogni grafico viene disegnato quando arriva vicino alla parte visibile.
- Il font dei titoli è in `fonts/`, senza richieste a Google Fonts.
