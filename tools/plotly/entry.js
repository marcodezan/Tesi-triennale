'use strict';
// Plotly with only the parts the dashboard uses: core (scatter, layout components) + bar, heatmap, scattergl.
var Plotly = require('plotly.js/lib/core');
Plotly.register([require('plotly.js/lib/bar'), require('plotly.js/lib/heatmap'), require('plotly.js/lib/scattergl')]);
module.exports = Plotly;
