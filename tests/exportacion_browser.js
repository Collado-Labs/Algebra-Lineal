/* Exportar PDF con la plantilla y exportar.js de producción, en un iframe. */
(async () => {
    const cierto = (valor, mensaje) => { if (!valor) throw new Error(mensaje); };
    const q = (w, selector) => w.document.querySelector(selector);
    const texto = (w, selector) => q(w, selector)?.textContent.replace(/\s+/g, " ").trim() ?? "";
    const esperar = ms => new Promise(resolve => setTimeout(resolve, ms));
    const hasta = async (condicion, mensaje, limite = 30000) => {
        const inicio = Date.now();
        while (!condicion()) {
            if (Date.now() - inicio > limite) throw new Error(`Tiempo agotado: ${mensaje}`);
            await esperar(100);
        }
    };
    const abrir = (frame, url) => new Promise((resolve, reject) => {
        const limite = setTimeout(() => reject(new Error("La página no respondió")), 15000);
        frame.onload = () => { clearTimeout(limite); frame.onload = null; resolve(frame.contentWindow); };
        frame.contentWindow.location.href = url;
    });
    const paginas = w => Number((texto(w, "[data-exportar-estado]").match(/(\d+) página/) || [])[1] || 0);
    const listo = w => /página/.test(texto(w, "[data-exportar-estado]")) && q(w, "[data-exportar-componiendo]").hidden;
    const ids = await (await fetch("/__pruebas/proyectos")).json();
    const pagina = `/resoluciones/exportar/?proyecto=${ids.datos}`;

    const casos = [
        ["El borrador del proyecto enlaza a Exportar PDF", async (w, frame) => {
            w = await abrir(frame, `/resoluciones/proyectos/${ids.datos}/`);
            const enlace = [...w.document.querySelectorAll("a")].find(a => a.textContent.includes("Exportar PDF"));
            cierto(enlace && enlace.getAttribute("href").endsWith(`?proyecto=${ids.datos}`), "falta el acceso en el borrador");
        }],
        ["La página compone sola y muestra el PDF real con su descarga", async (w, frame) => {
            w = await abrir(frame, pagina);
            await hasta(() => listo(w), "composición inicial");
            const src = q(w, "[data-exportar-pdf]").getAttribute("src");
            cierto(/\/resoluciones\/exportar\/[0-9a-f]{64}\/documento\.pdf#view=FitH$/.test(src), `src: ${src}`);
            const descarga = q(w, "[data-exportar-descargar]");
            cierto(descarga.getAttribute("href")?.endsWith("?descargar=1"), "descarga sin enlace");
            cierto(!q(w, "[data-sin-js]") || q(w, "[data-sin-js]").hidden, "el botón sin JavaScript sigue visible");
            cierto(texto(w, "[data-exportar-antes]").includes("Antes de guardar"), "faltan los avisos previos");
            const respuesta = await fetch(src.split("#")[0]);
            cierto(respuesta.headers.get("Content-Type") === "application/pdf", "no es un PDF");
        }],
        ["Más opciones empieza plegado y su resumen sigue al diseño elegido", async (w, frame) => {
            w = await abrir(frame, pagina);
            const mas = q(w, "[data-exportar-mas]");
            cierto(!mas.open, "Más opciones abierto de entrada");
            mas.open = true;
            q(w, "input[name=diseno][value=compacto]").click();
            cierto(texto(w, "[data-exportar-resumen]").startsWith("Compacto"), texto(w, "[data-exportar-resumen]"));
        }],
        ["Cambiar el detalle recompone y cambia el documento", async (w, frame) => {
            w = await abrir(frame, pagina);
            await hasta(() => listo(w), "composición inicial");
            const antes = paginas(w), src = q(w, "[data-exportar-pdf]").getAttribute("src");
            q(w, "input[name=nivel][value=respuestas]").click();
            await hasta(() => listo(w) && q(w, "[data-exportar-pdf]").getAttribute("src") !== src, "recomposición");
            cierto(paginas(w) < antes, `Respuestas no reduce páginas: ${antes} → ${paginas(w)}`);
        }],
        ["Cambios rápidos: gana la última opción elegida", async (w, frame) => {
            w = await abrir(frame, pagina);
            await hasta(() => listo(w), "composición inicial");
            const inicial = q(w, "[data-exportar]").dataset.trabajo;
            q(w, "input[name=nivel][value=esencial]").click();
            await esperar(50);
            q(w, "input[name=nivel][value=respuestas]").click();
            await esperar(50);
            q(w, "input[name=nivel][value=completo]").click();
            await esperar(500);
            await hasta(() => listo(w), "composición final");
            // Las mismas opciones dan la misma huella: el documento final es el de «Completo».
            const huella = q(w, "[data-exportar]").dataset.trabajo;
            cierto(huella === inicial, `el visor quedó en otro trabajo: ${huella}`);
            cierto(q(w, "[data-exportar-pdf]").getAttribute("src").includes(huella), "el visor no muestra el último trabajo");
        }],
        ["Cancelar deja la vista anterior y no permite descargar opciones que no se ven", async (w, frame) => {
            w = await abrir(frame, pagina);
            await hasta(() => listo(w), "composición inicial");
            q(w, "[data-exportar-mas]").open = true;
            q(w, "input[name=papel][value=a4]").click();
            await hasta(() => !q(w, "[data-exportar-cancelar]").hidden, "botón Cancelar", 3000);
            q(w, "[data-exportar-cancelar]").click();
            await esperar(300);
            cierto(texto(w, "[data-exportar-estado]").includes("opciones anteriores"), texto(w, "[data-exportar-estado]"));
            cierto(q(w, "[data-exportar-descargar]").getAttribute("aria-disabled") === "true", "la descarga sigue activa");
        }],
        ["Un proyecto vacío no compone", async (w, frame) => {
            w = await abrir(frame, `/resoluciones/exportar/?proyecto=${ids.vacio}`);
            await esperar(400);
            cierto(texto(w, "[data-exportar-vacio]").includes("El documento está vacío"), "falta el estado vacío");
            cierto(!q(w, "[data-exportar-pdf]"), "hay visor en un documento vacío");
        }],
        ["Una resolución suelta propone documento sin portada ni índice", async (w, frame) => {
            w = await abrir(frame, `/resoluciones/exportar/?resolucion=${ids.resolucion}`);
            cierto(!q(w, "[name=portada]").checked && !q(w, "[name=indice]").checked, "portada o índice marcados");
            await hasta(() => listo(w), "composición de una resolución");
        }],
        ["El cuaderno ofrece exportar lo marcado", async (w, frame) => {
            w = await abrir(frame, "/resoluciones/");
            const boton = [...w.document.querySelectorAll("button")].find(b => b.textContent.includes("Exportar PDF"));
            cierto(boton && boton.getAttribute("formaction") === "/resoluciones/exportar/" && boton.getAttribute("formmethod") === "get",
                   "falta la acción en la barra de selección");
        }],
    ];

    const lista = document.getElementById("resultados");
    const frame = document.createElement("iframe");
    frame.style.cssText = "width:1280px;height:860px;border:1px solid #999";
    document.body.append(frame);
    await new Promise(r => { frame.onload = r; frame.src = "/resoluciones/"; });
    let bien = 0;
    for (const [nombre, prueba] of casos) {
        const fila = document.createElement("li");
        try {
            await prueba(frame.contentWindow, frame);
            fila.textContent = `✓ ${nombre}`;
            bien++;
        } catch (error) {
            fila.textContent = `✗ ${nombre}: ${error.message}`;
            fila.style.color = "crimson";
        }
        lista.append(fila);
    }
    document.getElementById("total").textContent = `${bien}/${casos.length}`;
})();
