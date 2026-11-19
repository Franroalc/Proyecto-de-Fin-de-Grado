"""Pruebas del contrato HTTP con un servidor real en puerto efímero."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from threading import Thread
import unittest
from app.backend.server import Handler, OPTIMIZER_LOCK


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, data=None, content_type='application/json'):
        connection = HTTPConnection(*self.server.server_address, timeout=30)
        connection.request(method, path, None if data is None else json.dumps(data), {'Content-Type': content_type})
        response = connection.getresponse()
        status, body = response.status, response.read()
        connection.close()
        return status, json.loads(body)

    def example(self):
        status, body = self.request('GET', '/api/ejemplo')
        self.assertEqual(status, 200)
        body['configuracion'].update(tam_poblacion=3, generaciones=0, elitismo=1)
        return body

    def test_interrumpir_y_reutilizar_motor(self):
        from time import monotonic, sleep
        data = self.example()
        data["configuracion"].update(tam_poblacion=100, generaciones=200)
        for esperado in ("cancelado", "tiempo_agotado"):
            data["limite_segundos"] = 1 if esperado == "tiempo_agotado" else 60
            status, inicio = self.request("POST", "/api/trabajos", data)
            self.assertEqual(status, 202)
            ruta = "/api/trabajos/" + inicio["id"]
            if esperado == "cancelado":
                self.assertEqual(self.request("POST", ruta + "/cancelar", {})[0], 200)
            fin = monotonic() + 5
            while monotonic() < fin:
                _, estado = self.request("GET", ruta)
                if estado["estado"] != "ejecutando":
                    break
                sleep(.1)
            self.assertEqual(estado["estado"], esperado)
        self.assertEqual(self.request("POST", "/api/planificar", self.example())[0], 200)

    def test_health_and_unknown(self):
        self.assertEqual(self.request('GET', '/api/health'), (200, {'estado': 'ok'}))
        self.assertEqual(self.request('GET', '/api/missing')[0], 404)

    def test_validate_and_plan(self):
        data = self.example()
        self.assertEqual(self.request('POST', '/api/validar', data), (200, {'valido': True}))
        status, result = self.request('POST', '/api/planificar', data)
        self.assertEqual(status, 200)
        self.assertEqual(len(result['calendario']), 8)
        self.assertEqual(len(result['asignaciones']), 21)
        self.assertEqual(result['configuracion']['semilla'], 42)

    def test_infeasible_is_a_result(self):
        data = self.example()
        data['problema']['enfermeros'] = []
        status, result = self.request('POST', '/api/planificar', data)
        self.assertEqual(status, 200)
        self.assertFalse(result['factible'])
        self.assertTrue(result['evaluacion']['incumplimientos'])

    def test_invalid_shapes_and_configuration(self):
        for data in ([], {}, {'problema': None}, {'problema': {'enfermeros': 1}}):
            self.assertEqual(self.request('POST', '/api/validar', data)[0], 400)
        data = self.example()
        data['configuracion']['generaciones'] = 201
        self.assertEqual(self.request('POST', '/api/validar', data)[0], 400)
        self.assertEqual(self.request('POST', '/api/validar', data, 'text/plain')[0], 415)

    def test_busy_and_traversal(self):
        data = self.example()
        with OPTIMIZER_LOCK:
            self.assertEqual(self.request('POST', '/api/planificar', data)[0], 409)
        self.assertEqual(self.request('GET', '/%2e%2e/package.json')[0], 404)
