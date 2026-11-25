"""API HTTP local y distribución del frontend compilado, sin dependencias."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from threading import Lock
from urllib.parse import unquote, urlsplit

from . import ConfiguracionAG, algoritmo_genetico, trabajos
from .io.recuperacion import recuperar_ejecucion
from .io.serialization import problema_desde_dict, resultado_a_dict

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "app/frontend/dist"
MAX_BODY = 2_000_000
OPTIMIZER_LOCK = Lock()


class Handler(BaseHTTPRequestHandler):
    """Atiende la API de planificación y sirve los archivos compilados de Turnia."""

    def json_response(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path.startswith('/api/trabajos/'):
            return self.estado_trabajo(path.split('/')[-1])
        if path == "/api/health":
            return self.json_response(200, {"estado": "ok"})
        if path == "/api/ejemplo":
            return self.json_response(200, {"problema": json.loads((ROOT / "examples/urgencias_semana.json").read_text(encoding="utf-8")), "configuracion": asdict(ConfiguracionAG(semilla=42))})
        if path.startswith("/api/"):
            return self.json_response(404, {"error": "Endpoint inexistente"})
        target = (DIST / (path.lstrip("/") or "index.html")).resolve()
        if not target.is_relative_to(DIST.resolve()) or not target.is_file():
            return self.json_response(404, {"error": "Recurso no encontrado. Compila el frontend con npm run build."})
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(target)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def estado_trabajo(self, identificador, cancelar=False):
        estado = trabajos.consultar(identificador, cancelar)
        if estado is None:
            return self.json_response(404, {"error": "Ejecución desconocida"})
        return self.json_response(200, estado)

    def do_POST(self):
        ruta = urlsplit(self.path).path
        partes = ruta.split("/")
        if len(partes) == 5 and partes[1:3] == ["api", "trabajos"] and partes[4] == "cancelar":
            return self.estado_trabajo(partes[3], cancelar=True)
        if ruta not in ("/api/validar", "/api/planificar", "/api/trabajos", "/api/recuperar"):
            return self.json_response(404, {"error": "Endpoint inexistente"})
        if self.headers.get_content_type() != "application/json":
            return self.json_response(415, {"error": "Se requiere application/json"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                return self.json_response(413, {"error": "El cuerpo debe ocupar entre 1 byte y 2 MB"})
            data = json.loads(self.rfile.read(length))
            ejecucion = data.pop('ejecucion', None) if ruta == '/api/recuperar' and isinstance(data, dict) else None
            limite = 300
            if ruta == '/api/trabajos' and isinstance(data, dict):
                limite = data.pop('limite_segundos', 300)
                if type(limite) is not int or not 1 <= limite <= 3600:
                    raise ValueError('El límite debe ser de 1 a 3600 segundos')
            if not isinstance(data, dict) or set(data) - {"problema", "configuracion"}:
                raise ValueError("Se espera un objeto con problema y configuracion")
            problem = problema_desde_dict(data["problema"])
            parametros = data.get("configuracion", {})
            if ruta == '/api/recuperar' and isinstance(parametros, dict):
                parametros = {"reparacion": "aleatoria", **parametros}
            config = ConfiguracionAG(**parametros)
            if (problem.fin - problem.inicio).days > 366 or len(problem.turnos) > 1500 or len(problem.enfermeros) > 200 or sum(t.cobertura_minima for t in problem.turnos) > 3000:
                raise ValueError("El servidor local admite hasta 367 días, 1500 turnos, 200 personas y 3000 plazas")
            if config.tam_poblacion > 100 or config.generaciones > 200 or config.tam_torneo > 100:
                raise ValueError("Máximos del servidor: población 100, generaciones 200 y torneo 100")
            if ruta == '/api/recuperar':
                resultado = recuperar_ejecucion(ejecucion, problem, config)
                return self.json_response(200, {'resultado': resultado, 'configuracion': asdict(config)})
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as error:
            return self.json_response(400, {"error": f"Entrada inválida: {error}"})
        if ruta == "/api/validar":
            return self.json_response(200, {"valido": True})
        if not OPTIMIZER_LOCK.acquire(blocking=False):
            return self.json_response(409, {"error": "Ya hay una planificación en ejecución. Inténtalo al terminar."})
        try:
            if ruta == '/api/trabajos':
                identificador = trabajos.iniciar(problem, config, limite, OPTIMIZER_LOCK)
                return self.json_response(202, {'id': identificador})
            result = resultado_a_dict(algoritmo_genetico(problem, config), problem)
        except Exception:
            self.log_error("Error interno del optimizador")
            return self.json_response(500, {"error": "No se pudo completar la planificación"})
        finally:
            if ruta != '/api/trabajos':
                OPTIMIZER_LOCK.release()
        self.json_response(200, result)


def main() -> None:
    """Inicia el servidor HTTP en la dirección local y el puerto indicado."""
    parser = argparse.ArgumentParser(description="Servidor local de planificación")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Planificador disponible en http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
