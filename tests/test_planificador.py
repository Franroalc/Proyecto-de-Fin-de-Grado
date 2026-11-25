import contextlib
from dataclasses import replace
from datetime import date, time, timedelta
import io
import json
from pathlib import Path
from random import Random
import tempfile
import unittest

from app.backend import ConfiguracionAG, algoritmo_genetico
from app.backend.algorithm.operators import cruce, mutacion, reparar, seleccion_torneo
from app.backend.domain.fitness import calcular_fitness, estado_dia, tramos_diarios
from app.backend.domain.models import (AsignacionHistorica, Ausencia, Contrato, Enfermero,
                                       Preferencia, ProblemaPlanificacion, Restricciones, TipoTurno, Turno)
from app.backend.io.serialization import cargar_problema, problema_desde_dict, resultado_a_dict
from app.backend.main import main


DIA = date(2026, 9, 14)


def turno(id_="t1", dia=DIA, tipo=TipoTurno.MANANA, hora=8, duracion=7, **kwargs):
    return Turno(id_, dia, tipo, time(hora), duracion, **kwargs)


def problema(turnos=(), enfermeros=None, **kwargs):
    if enfermeros is None:
        enfermeros = (Enfermero("ENF-42", "Ana"), Enfermero("ENF-91", "Bea"))
    return ProblemaPlanificacion(DIA, DIA + timedelta(days=6), tuple(enfermeros), tuple(turnos), **kwargs)


def codigos(evaluacion):
    return {i.codigo for i in evaluacion.incumplimientos}


class RestriccionesTests(unittest.TestCase):
    def test_ids_reales_y_cobertura_multiple(self):
        p = problema([turno(cobertura_minima=2)])
        self.assertTrue(calcular_fitness(("ENF-42", "ENF-91"), p).factible)
        self.assertIn("solapamiento", codigos(calcular_fitness(("ENF-42", "ENF-42"), p)))
        self.assertEqual(codigos(calcular_fitness(("ENF-42", None), p)), {"cobertura"})

    def test_ausencia_bloquea_noche_previa(self):
        e = Enfermero("ENF-42", "Ana", ausencias=(Ausencia(DIA + timedelta(days=1), DIA + timedelta(days=2)),))
        noche = turno(tipo=TipoTurno.NOCHE, hora=22, duracion=10)
        self.assertIn("ausencia", codigos(calcular_fitness((e.id,), problema([noche], [e]))))
        self.assertFalse(e.ausencias[0].afecta(turno(hora=14, duracion=10)))

    def test_competencias(self):
        p = problema([turno(competencias_requeridas=frozenset({"uci"}))])
        self.assertIn("competencias", codigos(calcular_fitness(("ENF-42",), p)))

    def test_descanso_exacto_y_insuficiente(self):
        tarde = turno("tarde", hora=15)
        for hora, esperado in [(9, False), (10, True)]:
            p = problema([tarde, turno("manana", DIA + timedelta(days=1), hora=hora)])
            self.assertEqual(calcular_fitness(("ENF-42",) * 2, p).factible, esperado)

    def test_descanso_tras_noche_y_guardia(self):
        for tipo, hora, duracion in [(TipoTurno.NOCHE, 22, 10), (TipoTurno.GUARDIA_24, 8, 24)]:
            with self.subTest(tipo=tipo):
                p = problema([turno(tipo=tipo, hora=hora, duracion=duracion),
                              turno("siguiente", DIA + timedelta(days=1), hora=22)],
                             restricciones=Restricciones(descanso_tras_noche_horas=24))
                self.assertIn("descanso", codigos(calcular_fitness(("ENF-42",) * 2, p)))

    def test_solapamiento_contenido_en_guardia(self):
        p = problema([turno(tipo=TipoTurno.GUARDIA_24, duracion=24), turno("medio", hora=12), turno("fin", hora=22)])
        ev = calcular_fitness(("ENF-42",) * 3, p)
        self.assertGreaterEqual(sum(i.codigo == "solapamiento" for i in ev.incumplimientos), 2)

    def test_limites_horas_y_turnos(self):
        e = Enfermero("ENF-42", "Ana", Contrato(max_horas_semanales=10, max_horas_mensuales=10, max_horas_anuales=10, max_turnos_periodo=1))
        p = problema([turno(), turno("t2", DIA + timedelta(days=1))], [e])
        self.assertEqual(codigos(calcular_fitness((e.id,) * 2, p)), {"horas_semana", "horas_mes", "horas_ano", "max_turnos"})

    def test_division_noche_en_ano_nuevo(self):
        noche = turno(dia=date(2026, 12, 31), tipo=TipoTurno.NOCHE, hora=22, duracion=10)
        self.assertEqual(list(tramos_diarios(noche)), [(date(2026, 12, 31), 2), (date(2027, 1, 1), 8)])
        e = Enfermero("ENF-42", "Ana", Contrato(max_horas_mensuales=8, max_horas_anuales=8))
        p = ProblemaPlanificacion(noche.fecha, noche.fecha, (e,), (noche,))
        self.assertTrue(calcular_fitness((e.id,), p).factible)

    def test_division_noche_en_semana_nueva(self):
        noche = turno(dia=DIA + timedelta(days=6), tipo=TipoTurno.NOCHE, hora=22, duracion=10)
        e = Enfermero("ENF-42", "Ana", Contrato(max_horas_semanales=8))
        self.assertTrue(calcular_fitness((e.id,), problema([noche], [e])).factible)

    def test_noches_consecutivas(self):
        noches = [turno(str(i), DIA + timedelta(days=i), TipoTurno.NOCHE, 22, 10) for i in range(3)]
        self.assertIn("noches_consecutivas", codigos(calcular_fitness(("ENF-42",) * 3, problema(noches))))

    def test_dias_consecutivos_y_descanso_intermedio(self):
        turnos = [turno(str(i), DIA + timedelta(days=i)) for i in range(7)]
        self.assertIn("dias_consecutivos", codigos(calcular_fitness(("ENF-42",) * 7, problema(turnos))))
        self.assertTrue(calcular_fitness(("ENF-42",) * 6, problema(turnos[:3] + turnos[4:])).factible)

    def test_historial_descansos_y_rachas(self):
        previo = turno("previo", DIA - timedelta(days=1), TipoTurno.NOCHE, 22, 10)
        p = problema([turno()], historial=(AsignacionHistorica("ENF-42", previo),))
        self.assertIn("descanso", codigos(calcular_fitness(("ENF-42",), p)))
        previo = turno("previo", DIA - timedelta(days=1))
        p = problema([turno()], restricciones=Restricciones(max_dias_consecutivos=1), historial=(AsignacionHistorica("ENF-42", previo),))
        self.assertIn("dias_consecutivos", codigos(calcular_fitness(("ENF-42",), p)))

    def test_historial_acumula_horas_del_mes(self):
        previo = turno("previo", DIA - timedelta(days=2))
        e = Enfermero("ENF-42", "Ana", Contrato(max_horas_mensuales=10))
        p = problema([turno()], [e], historial=(AsignacionHistorica(e.id, previo),))
        self.assertIn("horas_mes", codigos(calcular_fitness((e.id,), p)))

    def test_preferencia_descanso_y_saliente(self):
        noche = turno(tipo=TipoTurno.NOCHE, hora=22, duracion=10)
        fecha = DIA + timedelta(days=1)
        self.assertEqual(estado_dia([noche], fecha), ["S"])
        self.assertEqual(estado_dia([noche], fecha + timedelta(days=1)), ["D"])
        e = Enfermero("ENF-42", "Ana", preferencias=(Preferencia(fecha, TipoTurno.DESCANSO, 5),))
        self.assertEqual(calcular_fitness((e.id,), problema([noche], [e])).desglose_blandas["preferencias"], 5)

    def test_equidad_proporcional_y_preferencias_no_superan_duras(self):
        e1 = Enfermero("ENF-42", "Ana", preferencias=(Preferencia(DIA, TipoTurno.DESCANSO, 10000),))
        e2 = Enfermero("ENF-91", "Bea", Contrato(fraccion_jornada=0.5))
        p = problema([turno(), turno("t2", DIA + timedelta(days=1)), turno("t3", DIA + timedelta(days=2))], [e1, e2])
        ev = calcular_fitness((e1.id, e1.id, e2.id), p)
        self.assertEqual(ev.desglose_blandas["equidad_horas"], 0)
        self.assertLess(ev.clave, calcular_fitness((None, e1.id, e2.id), p).clave)

    def test_equidad_noches_y_festivos(self):
        p = problema([turno(tipo=TipoTurno.NOCHE, hora=22, duracion=10, festivo=True)])
        ev = calcular_fitness(("ENF-42",), p)
        self.assertEqual(ev.desglose_blandas["equidad_noches"], 0.5)
        self.assertEqual(ev.desglose_blandas["equidad_festivos"], 0.5)


class ValidacionTests(unittest.TestCase):
    def test_ids_duplicados_y_cromosomas_invalidos(self):
        with self.assertRaises(ValueError):
            problema([turno(), turno()])
        with self.assertRaises(ValueError):
            problema(enfermeros=[Enfermero("a", "A"), Enfermero("a", "B")])
        for gen in [(), ("desconocido",), (0,)]:
            with self.subTest(gen=gen), self.assertRaises(ValueError):
                calcular_fitness(gen, problema([turno()]))

    def test_valores_invalidos(self):
        for kwargs in [{"duracion_horas": 0}, {"duracion_horas": float("nan")}, {"cobertura_minima": -1}, {"cobertura_minima": 1.5}, {"tipo": TipoTurno.DESCANSO}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(turno(), **kwargs)
        for valor in [0, 1.1, float("nan"), True]:
            with self.assertRaises(ValueError):
                Contrato(fraccion_jornada=valor)
        with self.assertRaises(ValueError):
            Ausencia(DIA, DIA - timedelta(days=1))
        with self.assertRaises(ValueError):
            problema([turno(dia=DIA - timedelta(days=1))])

    def test_configuracion_ag_invalida(self):
        for kwargs in [{"tam_poblacion": 1}, {"generaciones": -1}, {"elitismo": 0}, {"elitismo": 30}, {"prob_mutacion": 1.1}, {"prob_cruce": float("nan")}, {"tam_torneo": 0}, {"semilla": "42"}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                ConfiguracionAG(**kwargs)

    def test_guardias_y_tipos_invalidos(self):
        for kwargs in [{"tipo": TipoTurno.GUARDIA_12}, {"tipo": TipoTurno.GUARDIA_24}, {"tipo": "M"}, {"festivo": "false"}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(turno(), **kwargs)
        self.assertEqual(turno(tipo=TipoTurno.GUARDIA_12, duracion=12).duracion_horas, 12)

    def test_competencias_json_deben_ser_lista(self):
        datos = {"inicio": str(DIA), "fin": str(DIA), "turnos": [],
                 "enfermeros": [{"id": "e1", "nombre": "Ana", "competencias": "urgencias"}]}
        with self.assertRaises(ValueError):
            problema_desde_dict(datos)

    def test_campos_desconocidos_no_se_ignoran(self):
        with self.assertRaises(ValueError):
            problema_desde_dict({"inico": str(DIA)})


class AlgoritmoTests(unittest.TestCase):
    def config(self, **kwargs):
        return ConfiguracionAG(tam_poblacion=6, generaciones=5, elitismo=1, semilla=17, **kwargs)

    def test_cero_y_un_gen_y_poblacion_pequena(self):
        for p in [problema(), problema([turno()]), problema(enfermeros=[])]:
            with self.subTest(p=p):
                r = algoritmo_genetico(p, ConfiguracionAG(tam_poblacion=2, elitismo=1, generaciones=0))
                self.assertTrue(r.evaluacion.factible)
                self.assertEqual(len(r.cromosoma), len(p.puestos))
        self.assertEqual(cruce((), (), Random(1)), ())
        self.assertEqual(cruce(("a",), ("b",), Random(1)), ("a",))

    def test_instancia_imposible_se_reporta(self):
        for p in [problema([turno(cobertura_minima=3)]), problema([turno()], [])]:
            r = algoritmo_genetico(p, self.config())
            self.assertFalse(r.evaluacion.factible)
            self.assertIn(None, r.cromosoma)
            self.assertEqual(resultado_a_dict(r, p)["estado"], "sin_solucion_factible_encontrada")

    def test_reparacion_no_inventa_cobertura(self):
        p = problema([turno(cobertura_minima=2)])
        r = reparar(("ENF-42", "ENF-42"), p, Random(4))
        self.assertTrue(calcular_fitness(r, p).factible)
        self.assertEqual(set(r), {"ENF-42", "ENF-91"})

    def test_operadores_no_modifican_padres(self):
        padre = ("a", "b", "a")
        hijo = mutacion(padre, ("a", "b"), Random(2), 1)
        self.assertEqual(padre, ("a", "b", "a"))
        self.assertEqual(len(hijo), 3)
        ev = calcular_fitness((), problema())
        self.assertEqual(seleccion_torneo([padre], [ev], Random(1), k=3), padre)

    def test_traza_y_cuadrante_de_referencia(self):
        p = cargar_problema(Path(__file__).resolve().parents[1] / "examples/urgencias_semana.json")
        r = algoritmo_genetico(p, ConfiguracionAG(tam_poblacion=5, generaciones=5, semilla=41, reparacion="aleatoria"))
        ids = (20, 70, 80, 20, 70, 40, 60, 50, 10, 40, 30, 20, 70, 30, 50, 40, 10, 60, 50, 30, 10)
        self.assertEqual(r.cromosoma, tuple(f"ENF-{i}" for i in ids))
        self.assertEqual([(g.incumplimientos_duros, g.penalizacion_blanda) for g in r.historial],
                         [(0, 3.5)] * 6)
        self.assertEqual(r.evaluacion, calcular_fitness(r.cromosoma, p))
        self.assertEqual(r.evaluacion.desglose_blandas,
                         dict(preferencias=0, equidad_horas=2.5, equidad_noches=1, equidad_festivos=0))

    def test_reparacion_equivalente_en_frontera_de_calendario(self):
        # El 1/1/2021 pertenece a la semana ISO 53 de 2020.
        inicio = date(2020, 12, 31)
        previo = turno("hist", inicio - timedelta(days=1), TipoTurno.NOCHE, 22, 10)
        personas = (Enfermero("a", "A", Contrato(max_horas_semanales=24)),
                    Enfermero("b", "B", ausencias=(Ausencia(inicio, inicio),)),
                    Enfermero("c", "C", competencias=frozenset({"uci"})))
        turnos = (turno("g", inicio, TipoTurno.GUARDIA_24, 8, 24),
                  turno("n", inicio, TipoTurno.NOCHE, 22, 10, cobertura_minima=2),
                  turno("m", inicio + timedelta(days=1), competencias_requeridas=frozenset({"uci"})),
                  turno("lunes", date(2021, 1, 4), cobertura_minima=2))
        p = ProblemaPlanificacion(inicio, date(2021, 1, 4), personas, turnos,
                                  historial=(AsignacionHistorica("a", previo),))
        for semilla in range(60):
            with self.subTest(semilla=semilla):
                rng = Random(semilla)
                heredado = tuple(rng.choice((None, "a", "b", "c")) for _ in p.puestos)
                rng_motor = Random()
                rng_motor.setstate(rng.getstate())
                # Construcción de referencia: consultar siempre al oráculo antes y después.
                genes = [None] * len(heredado)
                carga = dict.fromkeys(("a", "b", "c"), 0.0)
                orden = list(range(len(genes)))
                rng.shuffle(orden)
                for i in orden:
                    t = p.puestos[i]
                    candidatos = [e for e in personas if t.competencias_requeridas <= e.competencias
                                  and not any(a.afecta(t) for a in e.ausencias)]
                    rng.shuffle(candidatos)
                    candidatos.sort(key=lambda e: (e.id != heredado[i], carga[e.id] / e.contrato.fraccion_jornada))
                    base = calcular_fitness(tuple(genes), p).clave[0]
                    for e in candidatos:
                        genes[i] = e.id
                        if calcular_fitness(tuple(genes), p).clave[0] < base:
                            carga[e.id] += t.duracion_horas
                            break
                        genes[i] = None
                self.assertEqual(reparar(heredado, p, rng_motor, estrategia="aleatoria"), tuple(genes))
                self.assertEqual(rng_motor.getstate(), rng.getstate())

    def test_reproducibilidad_y_elitismo(self):
        p = cargar_problema(Path(__file__).resolve().parents[1] / "examples/urgencias_semana.json")
        a = algoritmo_genetico(p, self.config())
        b = algoritmo_genetico(p, self.config())
        self.assertEqual(a.cromosoma, b.cromosoma)
        self.assertEqual(a.historial, b.historial)
        self.assertTrue(a.evaluacion.factible)
        claves = [(g.incumplimientos_duros, g.penalizacion_blanda) for g in a.historial]
        self.assertTrue(all(nueva <= anterior for anterior, nueva in zip(claves, claves[1:])))

    def test_calendario_solo_muestra_salientes_de_turnos_planificados(self):
        previo = turno("previo", DIA - timedelta(days=1), TipoTurno.NOCHE, 22, 10)
        noche = turno("noche", DIA + timedelta(days=1), TipoTurno.NOCHE, 22, 10)
        e = Enfermero("ENF-42", "Ana")
        p = problema([noche], [e], historial=(AsignacionHistorica(e.id, previo),))
        resultado = algoritmo_genetico(p, self.config())
        dias = resultado_a_dict(resultado, p)["calendario"][0]["dias"]

        self.assertEqual(dias[DIA.isoformat()], ["D"])
        self.assertEqual(dias[noche.fecha.isoformat()], ["N"])
        self.assertEqual(dias[noche.fin.date().isoformat()], ["S"])

    def test_cli_exporta_y_codigos_de_salida(self):
        with tempfile.TemporaryDirectory() as temporal, contextlib.redirect_stdout(io.StringIO()):
            salida = Path(temporal) / "resultado.json"
            codigo = main(["--salida", str(salida), "--generaciones", "0", "--poblacion", "4"])
            self.assertEqual(codigo, 0)
            datos = json.loads(salida.read_text(encoding="utf-8"))
            self.assertTrue(datos["factible"])
            self.assertEqual(len(datos["asignaciones"]), 21)
            self.assertEqual(len(datos["calendario"]), 8)
            entrada = Path(temporal) / "imposible.json"
            ejemplo = Path(__file__).resolve().parents[1] / "examples/urgencias_semana.json"
            datos = json.loads(ejemplo.read_text(encoding="utf-8"))
            datos["enfermeros"] = []
            entrada.write_text(json.dumps(datos), encoding="utf-8")
            self.assertEqual(main(["--entrada", str(entrada), "--salida", str(salida), "--generaciones", "0"]), 1)


if __name__ == "__main__":
    unittest.main()
