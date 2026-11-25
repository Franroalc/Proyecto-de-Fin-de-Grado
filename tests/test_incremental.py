from dataclasses import replace
from datetime import date, time, timedelta
from random import Random
import unittest

from app.backend.algorithm.incremental import EstadoReparacion
from app.backend.domain.fitness import calcular_fitness
from app.backend.domain.models import (AsignacionHistorica, Ausencia, Contrato, Enfermero, Preferencia,
                                       ProblemaPlanificacion, Restricciones, TipoTurno, Turno)


class DeltaTests(unittest.TestCase):
    def comprobar(self, estado):
        referencia = calcular_fitness(estado.genes, estado.problema)
        self.assertEqual(estado.duras, len(referencia.incumplimientos))
        for clave, valor in estado.desglose_blandas().items():
            self.assertAlmostEqual(valor, referencia.desglose_blandas[clave], places=9)

    def test_inserciones_y_reversiones_anidadas(self):
        inicio = date(2020, 12, 31)
        fin = inicio + timedelta(days=8)
        tipos = [TipoTurno.MANANA, TipoTurno.NOCHE, TipoTurno.GUARDIA_24]
        for semilla in range(120):
            with self.subTest(semilla=semilla):
                rng = Random(semilla)
                def turno(i, dia):
                    tipo = rng.choice(tipos)
                    horas = 24 if tipo == TipoTurno.GUARDIA_24 else rng.choice([6.1, 8, 10])
                    return Turno(str(i), dia, tipo, time(rng.choice([0, 8, 22])), horas, 2,
                                 competencias_requeridas=rng.choice([frozenset(), frozenset({"U"})]),
                                 cuenta_como_noche=rng.choice([True, False]), festivo=bool(i % 2))

                plantilla = tuple(Enfermero(
                    id_, id_, Contrato(0.8, 16, 32, 48, 3),
                    ausencias=(Ausencia(inicio, inicio),),
                    preferencias=tuple(Preferencia(inicio + timedelta(days=rng.randrange(9)),
                                                   rng.choice(list(TipoTurno)), 1.1) for _ in range(8)),
                    competencias=frozenset({"U"}) if id_ == "b" else frozenset()
                ) for id_ in ("a", "b"))
                historial = tuple(AsignacionHistorica("a", turno(i, inicio - timedelta(days=i % 4 + 1)))
                                  for i in range(5))
                turnos = tuple(turno(i, inicio + timedelta(days=rng.randrange(9))) for i in range(9))
                reglas = Restricciones(rng.choice([0, 12]), 36, 24, 2, 3)
                problema = ProblemaPlanificacion(inicio, fin, plantilla, turnos, reglas, historial)
                estado = EstadoReparacion(problema)
                self.comprobar(estado)
                pila = []
                plazas = list(range(len(estado.genes)))
                rng.shuffle(plazas)
                for plaza in plazas:
                    cambio = estado.apply(plaza, rng.choice(plantilla).id)
                    self.comprobar(estado)
                    if rng.random() < .25:
                        estado.rollback(cambio)
                        self.comprobar(estado)
                    else:
                        pila.append(cambio)
                while pila:
                    estado.rollback(pila.pop())
                    self.comprobar(estado)
                self.assertEqual(estado.genes, [None] * len(plazas))

    def test_descanso_exacto_y_descanso_largo_no_adyacente(self):
        dia = date(2026, 1, 1)
        t = Turno("a", dia, TipoTurno.NOCHE, time(0), 4)
        b = replace(t, id="b", tipo=TipoTurno.MANANA, hora_inicio=time(5))
        c = replace(b, id="c", hora_inicio=time(11))
        d = replace(b, id="d", hora_inicio=time(12))
        p = ProblemaPlanificacion(dia, dia, (Enfermero("a", "Ana"),), (t, b, c, d),
                                  Restricciones(0, 8, 0))
        estado = EstadoReparacion(p)
        for i in (2, 3, 1, 0):
            estado.apply(i, "a")
            self.comprobar(estado)
