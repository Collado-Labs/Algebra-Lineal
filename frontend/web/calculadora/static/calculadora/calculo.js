(() => {
    "use strict";
    const datos = JSON.parse(document.querySelector("#calculo-muestras").textContent);
    const figura = document.querySelector(".calculo-grafica");
    const svg = figura.querySelector("svg");
    const [a, b, inferior, superior] = datos.ventana;
    const px = x => 42 + (x - a) / (b - a) * 520;
    const py = y => 253 - (y - inferior) / (superior - inferior) * 234;
    const proyectar = (x, y) => [px(x), py(y)];
    const inicial = svg.getAttribute("viewBox");
    const limit = (valor, min, max) => Math.max(min, Math.min(max, valor));
    const formato = new Intl.NumberFormat("es", {maximumSignificantDigits: 7});

    figura.querySelector("[data-calculo-controles]").hidden = false;
    figura.querySelector("[data-calculo-zoom]").addEventListener("click", () => {
        const centro = datos.punto ?? (a + b) / 2;
        const x = limit(px(centro) - 182, 10, 215);
        const y = limit(py(datos.imagen ?? (inferior + superior) / 2) - 88, 10, 100);
        svg.setAttribute("viewBox", `${x} ${y} 365 176`);
    });
    figura.querySelector("[data-calculo-restablecer]").addEventListener("click", () => {
        svg.setAttribute("viewBox", inicial);
    });

    const controles = figura.querySelector("[data-calculo-sondeo]");
    if (!controles) return;
    const lado = controles.querySelector("select");
    const distancia = controles.querySelector("input");
    const sonda = svg.querySelector("[data-sonda]");
    const secante = svg.querySelector("[data-secante]");
    const salida = controles.querySelector("output");

    function mostrar() {
        const muestras = datos.sondeos[lado.value];
        distancia.max = muestras.length - 1;
        const [x, y] = muestras[Number(distancia.value)];
        const [cx, cy] = proyectar(x, y);
        sonda.setAttribute("cx", cx);
        sonda.setAttribute("cy", cy);
        sonda.setAttribute("visibility", "visible");
        const d = Math.abs(x - datos.punto);
        let lectura = `x ≈ ${formato.format(x)} · f(x) ≈ ${formato.format(y)} · distancia ≈ ${formato.format(d)}`;
        if (datos.imagen !== null && figura.dataset.operacion === "derivada") {
            const m = (y - datos.imagen) / (x - datos.punto);
            if (Number.isFinite(m)) {
                const [p, q] = proyectar(datos.punto, datos.imagen);
                secante.setAttribute("d", `M${p},${q} L${cx},${cy}`);
                lectura += ` · pendiente secante ≈ ${formato.format(m)}`;
            }
        }
        distancia.setAttribute("aria-valuetext", `Distancia aproximada ${formato.format(d)}`);
        salida.textContent = lectura;
    }

    controles.hidden = false;
    lado.addEventListener("change", mostrar);
    distancia.addEventListener("input", mostrar);
    mostrar();
})();
