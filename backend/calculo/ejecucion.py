"""Ejecuta cada cálculo web en un proceso que se puede terminar realmente."""

from multiprocessing import get_context
from threading import BoundedSemaphore
import logging

_LOG = logging.getLogger(__name__)
_CUPOS = BoundedSemaphore(2)
_ARRANQUE = 30
_PRESUPUESTO = 6


def _trabajar(canal, modo, datos):
    from .motor import resolver

    with canal:
        canal.send("listo")
        try:
            canal.send(("resultado", resolver(modo, datos)))
        except ValueError as error:
            canal.send(("entrada", str(error)))
        except Exception:
            _LOG.exception("Error durante un cálculo simbólico")
            canal.send(("error", None))


def _aislar(trabajo, args, segundos, *, arranque=_ARRANQUE):
    contexto = get_context("spawn")
    lector, escritor = contexto.Pipe(duplex=False)
    proceso = contexto.Process(target=trabajo, args=(escritor, *args), daemon=True)
    with lector, escritor:
        proceso.start()
        escritor.close()
        try:
            if not lector.poll(arranque):
                return "presupuesto", None
            if lector.recv() != "listo":
                return "error", None
            return lector.recv() if lector.poll(segundos) else ("presupuesto", None)
        except EOFError:
            return "error", None
        finally:
            proceso.join(timeout=.1)
            if proceso.is_alive():
                proceso.kill()
                proceso.join()
            proceso.close()


def calcular(modo, datos):
    if not _CUPOS.acquire(blocking=False):
        return "presupuesto", None
    try:
        return _aislar(_trabajar, (modo, datos), _PRESUPUESTO)
    finally:
        _CUPOS.release()
