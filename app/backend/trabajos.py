"""Trabajos locales en memoria. El servidor comparte el bloqueo con la API síncrona."""
from dataclasses import asdict
from threading import Event, Lock, Thread
from time import monotonic
from uuid import uuid4

from . import algoritmo_genetico
from .io.serialization import resultado_a_dict


class Interrupcion(Exception):
    """Señala la cancelación o el vencimiento del plazo de búsqueda."""


class Trabajo:
    """Estado compartido entre las peticiones HTTP y el hilo de optimización."""

    def __init__(self, limite: int):
        self.id = uuid4().hex
        self.cancelacion = Event()
        self.lock = Lock()
        self.inicio = monotonic()
        self.limite = limite
        self.datos = {"id": self.id, "estado": "ejecutando", "progreso": None}

    def consultar(self, cancelar=False):
        with self.lock:
            if cancelar and self.datos["estado"] == "ejecutando":
                self.cancelacion.set()
            return dict(self.datos)

    def comprobar(self):
        if self.cancelacion.is_set():
            raise Interrupcion("cancelado")
        if monotonic() - self.inicio >= self.limite:
            raise Interrupcion("tiempo_agotado")

    def informar(self, generacion):
        with self.lock:
            self.datos["progreso"] = asdict(generacion)

    def ejecutar(self, problema, config, bloqueo):
        try:
            resultado = algoritmo_genetico(problema, config, comprobar=self.comprobar, informar=self.informar)
            self.comprobar()
            final = {"estado": "completo", "resultado": resultado_a_dict(resultado, problema)}
        except Interrupcion as error:
            final = {"estado": str(error)}
        except Exception:
            final = {"estado": "error"}
        with self.lock:
            if self.cancelacion.is_set():
                final = {"estado": "cancelado"}
            self.datos.update(final)
            bloqueo.release()


_registro = {}
_lock = Lock()


def iniciar(problema, config, limite, bloqueo):
    """Arranca una búsqueda en segundo plano y devuelve su identificador."""
    trabajo = Trabajo(limite)
    with _lock:
        _registro[trabajo.id] = trabajo
        try:
            Thread(target=trabajo.ejecutar, args=(problema, config, bloqueo), daemon=True).start()
        except RuntimeError:
            del _registro[trabajo.id]
            bloqueo.release()
            raise
        if len(_registro) > 4:
            del _registro[next(iter(_registro))]
    return trabajo.id


def consultar(id_, cancelar=False):
    """Devuelve el estado del trabajo, si existe, y permite solicitar su cancelación."""
    with _lock:
        trabajo = _registro.get(id_)
    return trabajo.consultar(cancelar) if trabajo else None
