# Plotly ridotto

`vendor/plotly.min.js` non è la versione completa di Plotly (4,8 MB) ma una versione con solo i tipi di grafico
che la dashboard usa: `scatter` (nel nucleo), `scattergl`, `bar` e `heatmap`. Pesa circa 1,6 MB.

Per rigenerarla (serve Node.js):

```sh
cd tools/plotly
npm install
npm run build
```

Se un giorno app.js usa un altro tipo di grafico (per esempio `box` o `pie`), aggiungilo in `entry.js`
(`require('plotly.js/lib/box')`) e rilancia `npm run build`. Senza questo passo Plotly mostra un grafico vuoto e
scrive un avviso nella console.
