from dataclasses import replace
from random import Random
from unittest import TestCase
from unittest.mock import patch

from app.backend.algorithm import operators
from app.backend.algorithm.incremental import EstadoReparacion
from app.backend.domain.fitness import calcular_fitness
from app.backend.domain.models import Contrato, Enfermero
from test_planificador import problema, turno


class ReparacionLocalTests(TestCase):
    def setUp(self):
        self.a = Enfermero("a", "A", Contrato(max_turnos_periodo=1), competencias=frozenset({"uci"}))
        self.b = Enfermero("b", "B", Contrato(max_turnos_periodo=1))
        self.p = problema([turno("general"), turno("especial", competencias_requeridas=frozenset({"uci"}))],
                          [self.a, self.b])

    def test_cadena_reubica_al_especialista(self):
        estado = EstadoReparacion(self.p)
        estado.apply(0, "a")
        operators._cubrir_vacantes(estado, [1, 0], Random(11), None)
        self.assertEqual(estado.genes, ["b", "a"])
        self.assertEqual(estado.duras, 0)
        self.assertTrue(calcular_fitness(estado.genes, self.p).factible)

    def test_relevo_bloqueado_restaura_ambos_calendarios(self):
        p = replace(self.p, enfermeros=(self.a, replace(self.b, contrato=Contrato(max_turnos_periodo=0))))
        estado = EstadoReparacion(p)
        estado.apply(0, "a")
        anterior = estado.personas["a"]
        for _ in range(2):
            operators._cubrir_vacantes(estado, [1, 0], Random(11), None)
            self.assertIs(estado.personas["a"], anterior)
            self.assertEqual(estado.genes, ["a", None])
            self.assertEqual(estado.duras, 1)
            self.assertEqual(estado.desglose_blandas(), calcular_fitness(estado.genes, p).desglose_blandas)

    def test_mrv_dinamico_contra_enumeracion_del_oraculo(self):
        from studies.quality.scripts.escenarios import escenarios
        _, p = next(escenarios())
        orden = list(range(len(p.puestos)))
        Random(9).shuffle(orden)
        estado = EstadoReparacion(p)
        original = operators._orden_candidatos
        vistos = set()
        def cotejar(actual, candidatos, indice, rng):
            # El gen heredado etiqueta la plaza para observar cada elección.
            opciones = {}
            for i in orden:
                if i in vistos or actual.genes[i] is not None:
                    continue
                validos = []
                for e in p.enfermeros:
                    genes = actual.genes.copy()
                    genes[i] = e.id
                    if calcular_fitness(genes, p).clave[0] < actual.duras:
                        validos.append(e.id)
                if validos:
                    opciones[i] = validos
            self.assertEqual(indice, min(opciones, key=lambda i: len(opciones[i])))
            self.assertEqual(set(opciones[indice]), {e.id for e in candidatos})
            vistos.add(indice)
            return original(actual, candidatos, None, rng)
        with patch.object(operators, "_orden_candidatos", cotejar):
            operators._insertar_mrv(estado, tuple(range(len(orden))), orden, Random(9), None)
        self.assertGreater(len(vistos), 1)

    def test_estrategias_reproducibles_y_factibles(self):
        for estrategia in ("adaptativa", "mrv"):
            for semilla in range(12):
                resultado = operators.reparar(("a", None), self.p, Random(semilla), estrategia=estrategia)
                self.assertEqual(resultado, ("b", "a"))
                self.assertEqual(resultado, operators.reparar(("a", None), self.p, Random(semilla), estrategia=estrategia))
