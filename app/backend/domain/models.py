"""Entidades inmutables del planificador. Las políticas del centro son datos."""

from bisect import bisect_left
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import Enum
from functools import cached_property
from math import isfinite
from types import MappingProxyType


def validar_numero(valor: float, nombre: str, minimo: float = 0) -> None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not isfinite(valor) or valor < minimo:
        raise ValueError(f"{nombre} debe ser un número finito >= {minimo}")


def validar_entero(valor: int, nombre: str, minimo: int = 0) -> None:
    if type(valor) is not int or valor < minimo:
        raise ValueError(f"{nombre} debe ser un entero >= {minimo}")


def validar_id(valor: str, nombre: str) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nombre} debe ser un texto no vacío")


class TipoTurno(str, Enum):
    """Tipos de cobertura y estados derivados de saliente y descanso."""

    MANANA = "M"
    TARDE = "T"
    NOCHE = "N"
    GUARDIA_12 = "G12"
    GUARDIA_24 = "G24"
    SALIENTE = "S"
    DESCANSO = "D"


class MotivoAusencia(str, Enum):
    VACACIONES = "vacaciones"
    PERMISO = "permiso"
    BAJA = "baja"
    NO_DISPONIBLE = "no_disponible"


@dataclass(frozen=True)
class Ausencia:
    """Período inclusivo de días completos que impide asignar turnos solapados."""

    inicio: date
    fin: date
    motivo: MotivoAusencia = MotivoAusencia.NO_DISPONIBLE

    def __post_init__(self) -> None:
        if self.fin < self.inicio:
            raise ValueError("La ausencia termina antes de comenzar")

    def afecta(self, turno: "Turno") -> bool:
        return turno.inicio < datetime.combine(self.fin + timedelta(days=1), time()) and turno.fin > datetime.combine(self.inicio, time())


@dataclass(frozen=True)
class Contrato:
    """Fracción de jornada y máximos efectivos opcionales por período."""

    fraccion_jornada: float = 1.0
    max_horas_semanales: float | None = None
    max_horas_mensuales: float | None = None
    max_horas_anuales: float | None = None
    max_turnos_periodo: int | None = None

    def __post_init__(self) -> None:
        validar_numero(self.fraccion_jornada, "fraccion_jornada")
        if not 0 < self.fraccion_jornada <= 1:
            raise ValueError("fraccion_jornada debe estar entre 0 (excluido) y 1")
        for nombre in ("max_horas_semanales", "max_horas_mensuales", "max_horas_anuales"):
            valor = getattr(self, nombre)
            if valor is not None:
                validar_numero(valor, nombre)
        if self.max_turnos_periodo is not None:
            validar_entero(self.max_turnos_periodo, "max_turnos_periodo")


@dataclass(frozen=True)
class Preferencia:
    """Tipo de turno o estado deseado en una fecha, con peso blando."""

    fecha: date
    tipo: TipoTurno
    peso: float = 1.0

    def __post_init__(self) -> None:
        validar_numero(self.peso, "peso de preferencia")
        if not isinstance(self.tipo, TipoTurno):
            raise ValueError("La preferencia debe utilizar un TipoTurno válido")


@dataclass(frozen=True)
class Enfermero:
    """Profesional identificado por un ID estable, con contrato y disponibilidad."""

    id: str
    nombre: str
    contrato: Contrato = field(default_factory=Contrato)
    ausencias: tuple[Ausencia, ...] = ()
    preferencias: tuple[Preferencia, ...] = ()
    competencias: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        validar_id(self.id, "id de enfermero")
        validar_id(self.nombre, "nombre de enfermero")


@dataclass(frozen=True)
class Turno:
    """Intervalo de cobertura con duración, número de plazas y competencias."""

    id: str
    fecha: date
    tipo: TipoTurno
    hora_inicio: time
    duracion_horas: float
    cobertura_minima: int = 1
    competencias_requeridas: frozenset[str] = frozenset()
    cuenta_como_noche: bool = False
    festivo: bool = False

    def __post_init__(self) -> None:
        validar_id(self.id, "id de turno")
        if not isinstance(self.tipo, TipoTurno):
            raise ValueError("El turno debe utilizar un TipoTurno válido")
        validar_numero(self.duracion_horas, "duracion_horas")
        if not 0 < self.duracion_horas <= 24:
            raise ValueError("La duración del turno debe estar entre 0 (excluido) y 24 horas")
        validar_entero(self.cobertura_minima, "cobertura_minima")
        if self.tipo in (TipoTurno.DESCANSO, TipoTurno.SALIENTE):
            raise ValueError("D y S son estados derivados del calendario, no turnos de cobertura")
        duracion_guardia = {TipoTurno.GUARDIA_12: 12, TipoTurno.GUARDIA_24: 24}.get(self.tipo)
        if duracion_guardia is not None and self.duracion_horas != duracion_guardia:
            raise ValueError(f"{self.tipo.value} debe durar {duracion_guardia} horas")
        if type(self.cuenta_como_noche) is not bool or type(self.festivo) is not bool:
            raise ValueError("cuenta_como_noche y festivo deben ser booleanos")
        if self.hora_inicio.tzinfo is not None:
            raise ValueError("Esta versión utiliza horarios civiles locales sin zona horaria")

    @cached_property
    def inicio(self) -> datetime:
        return datetime.combine(self.fecha, self.hora_inicio)

    @cached_property
    def fin(self) -> datetime:
        return self.inicio + timedelta(hours=self.duracion_horas)

    @cached_property
    def es_noche(self) -> bool:
        return self.tipo == TipoTurno.NOCHE or self.cuenta_como_noche

    @cached_property
    def tramos(self) -> tuple[tuple[date, float], ...]:
        """Horas civiles por fecha, compartidas por todas las plazas del turno."""
        cursor = self.inicio
        resultado = []
        while cursor < self.fin:
            fin = min(self.fin, datetime.combine(cursor.date() + timedelta(days=1), time()))
            resultado.append((cursor.date(), (fin - cursor).total_seconds() / 3600))
            cursor = fin
        return tuple(resultado)


@dataclass(frozen=True)
class Restricciones:
    """Descansos y rachas máximas, junto con pesos de preferencias y equidad."""

    descanso_minimo_horas: float = 12
    descanso_tras_noche_horas: float = 12
    descanso_tras_guardia_24_horas: float = 24
    max_noches_consecutivas: int = 2
    max_dias_consecutivos: int = 6
    peso_preferencias: float = 1
    peso_equidad_horas: float = 1
    peso_equidad_noches: float = 1
    peso_equidad_festivos: float = 1

    def __post_init__(self) -> None:
        for nombre in ("descanso_minimo_horas", "descanso_tras_noche_horas", "descanso_tras_guardia_24_horas", "peso_preferencias", "peso_equidad_horas", "peso_equidad_noches", "peso_equidad_festivos"):
            validar_numero(getattr(self, nombre), nombre)
        validar_entero(self.max_noches_consecutivas, "max_noches_consecutivas")
        validar_entero(self.max_dias_consecutivos, "max_dias_consecutivos", 1)


@dataclass(frozen=True)
class AsignacionHistorica:
    """Turno fijo de un profesional que empezó antes del horizonte."""

    enfermero_id: str
    turno: Turno


@dataclass(frozen=True)
class ProblemaPlanificacion:
    """Horizonte inclusivo, plantilla, demanda, reglas e historial fijo."""

    inicio: date
    fin: date
    enfermeros: tuple[Enfermero, ...]
    turnos: tuple[Turno, ...]
    restricciones: Restricciones = field(default_factory=Restricciones)
    historial: tuple[AsignacionHistorica, ...] = ()

    def __post_init__(self) -> None:
        if self.fin < self.inicio:
            raise ValueError("El horizonte termina antes de comenzar")
        ids = [e.id for e in self.enfermeros]
        if len(ids) != len(set(ids)):
            raise ValueError("Los identificadores de enfermero deben ser únicos")
        ids_turno = [t.id for t in self.turnos]
        if len(ids_turno) != len(set(ids_turno)):
            raise ValueError("Los identificadores de turno deben ser únicos")
        if any(not self.inicio <= t.fecha <= self.fin for t in self.turnos):
            raise ValueError("Los turnos deben comenzar dentro del horizonte")
        claves_historial = set()
        for asignacion in self.historial:
            if asignacion.enfermero_id not in ids or asignacion.turno.fecha >= self.inicio:
                raise ValueError("El historial debe pertenecer a la plantilla y comenzar antes del horizonte")
            clave = (asignacion.enfermero_id, asignacion.turno.id)
            if clave in claves_historial:
                raise ValueError("Asignación histórica duplicada")
            claves_historial.add(clave)

    @cached_property
    def puestos(self) -> tuple[Turno, ...]:
        """Un gen por plaza requerida, con orden estable de entrada."""
        return tuple(t for t in self.turnos for _ in range(t.cobertura_minima))

    @cached_property
    def candidatos_por_turno(self) -> Mapping[str, tuple[Enfermero, ...]]:
        return MappingProxyType({
            t.id: tuple(e for e in self.enfermeros if t.competencias_requeridas <= e.competencias
                        and not any(a.afecta(t) for a in e.ausencias))
            for t in self.turnos if t.cobertura_minima
        })

    @cached_property
    def rangos_solapamiento(self) -> Mapping[str, tuple[int, int]]:
        """Para el turno i, los posteriores con índice j < fin_exclusivo solapan."""
        orden = sorted((t for t in self.turnos if t.cobertura_minima), key=lambda t: (t.inicio, t.id))
        inicios = [t.inicio for t in orden]
        return MappingProxyType({t.id: (i, bisect_left(inicios, t.fin)) for i, t in enumerate(orden)})


Cromosoma = tuple[str | None, ...]
