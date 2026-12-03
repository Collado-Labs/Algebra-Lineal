(() => {
    "use strict";

    const selector = document.getElementById("selector-modulos");
    if (!selector?.showPopover) return;
    const tarjeta = document.getElementById("otros");
    const abrir = tarjeta.querySelector("button[popovertarget]");

    selector.addEventListener("beforetoggle", () => {
        // La traslación empieza y termina en dirección a la tarjeta, incluso al redimensionar.
        const { left, top, width, height } = tarjeta.getBoundingClientRect();
        selector.style.setProperty("--selector-x", (left + width / 2 - innerWidth / 2) + "px");
        selector.style.setProperty("--selector-y", (top + height / 2 - innerHeight / 2) + "px");
    });

    document.querySelector("[data-enlace-otros]")?.addEventListener("click", (event) => {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (!selector.matches(":popover-open")) selector.showPopover();
    });

    function abrirDesdeFragmento() {
        if (location.hash !== "#otros" || selector.matches(":popover-open")) return;
        abrir.focus({ preventScroll: true });
        selector.showPopover({ source: abrir });
    }

    // El navegador aplica el fragmento de la URL al terminar la carga inicial.
    if (location.hash === "#otros") {
        window.addEventListener("load", () => requestAnimationFrame(abrirDesdeFragmento), { once: true });
    }
    window.addEventListener("hashchange", abrirDesdeFragmento);
})();
