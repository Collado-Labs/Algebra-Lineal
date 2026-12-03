(() => {
    "use strict";
    const plano = document.getElementById("plano-analisis");
    if (!plano || !window.Plotly) return;
    const datos = JSON.parse(document.getElementById("datos-plano-analisis").textContent);
    const estilo = document.documentElement;
    const color = token => getComputedStyle(estilo).getPropertyValue(token).trim();
    function opciones() {
        const eje = {gridcolor: color("--color-border"), zerolinecolor: color("--color-muted"), fixedrange: false};
        return {
            xaxis: {...eje, range: datos.x, title: {text: "x"}}, yaxis: {...eje, range: datos.y, title: {text: "y"}, scaleanchor: "x"},
            font: {color: color("--color-text")}, paper_bgcolor: "transparent", plot_bgcolor: "transparent",
            margin: {l: 49, r: 18, b: 70, t: 21}, height: 350, uirevision: "inicial",
            showlegend: true, legend: {orientation: "h", x: 0, y: -0.22},
        };
    }
    function series() {
        return datos.series.map(({puntos, tipo, nombre}) => ({
            x: puntos.map(p => p?.[0] ?? null), y: puntos.map(p => p?.[1] ?? null),
            name: nombre, type: "scatter", mode: tipo === "puntos" ? "markers" : "lines", connectgaps: false,
            line: {color: color(tipo === "campo" ? "--color-muted" : "--color-accent"), width: tipo === "campo" ? 1 : 2.5},
            marker: {symbol: "diamond", size: 9, color: color("--color-text")},
            hoverinfo: tipo === "campo" ? "skip" : undefined,
        }));
    }
    plano.hidden = false;
    const config = {responsive: true, locale: "es", displaylogo: false, scrollZoom: false,
        modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d", "toImage"]};
    Plotly.newPlot(plano, series(), opciones(), config).then(() => {
        new MutationObserver(() => Plotly.react(plano, series(), opciones(), config))
            .observe(estilo, {attributes: true, attributeFilter: ["data-theme", "data-estilo"]});
    }).catch(() => { plano.hidden = true; });
})();
