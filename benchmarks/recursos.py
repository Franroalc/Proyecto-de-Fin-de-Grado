"""Límites del proceso hijo en Windows, sin dependencias externas."""

import ctypes as c
from ctypes import wintypes as w
import os
import platform
import sys
from pathlib import Path


MIB = 1024 ** 2
MIN_LIBRE = 4096 * MIB
LIMITE_WORKER = 512 * MIB
MAX_SEGUNDOS = 115
MAX_FASE = 720


class EstadoMemoria(c.Structure):
    _fields_ = [("longitud", w.DWORD), ("carga", w.DWORD)] + [
        (nombre, c.c_ulonglong) for nombre in (
            "total", "libre", "total_compromiso", "libre_compromiso",
            "total_virtual", "libre_virtual", "extendida",
        )
    ]


class LimitesBasicos(c.Structure):
    _fields_ = [
        ("tiempo_proceso", c.c_longlong), ("tiempo_job", c.c_longlong),
        ("banderas", w.DWORD), ("working_set_min", c.c_size_t),
        ("working_set_max", c.c_size_t), ("procesos_activos", w.DWORD),
        ("afinidad", c.c_size_t), ("prioridad", w.DWORD), ("planificacion", w.DWORD),
    ]


class LimitesExtendidos(c.Structure):
    _fields_ = [
        ("basicos", LimitesBasicos), ("contadores_io", c.c_ulonglong * 6),
        ("limite_proceso", c.c_size_t), ("limite_job", c.c_size_t),
        ("pico_proceso", c.c_size_t), ("pico_job", c.c_size_t),
    ]


def windows():
    if sys.platform != "win32":
        raise RuntimeError("La ejecución medida requiere Windows y su Job Object.")
    return c.WinDLL("kernel32", use_last_error=True)


def memoria():
    estado = EstadoMemoria()
    estado.longitud = c.sizeof(estado)
    if not windows().GlobalMemoryStatusEx(c.byref(estado)):
        raise c.WinError(c.get_last_error())
    return estado


def asegurar_memoria():
    estado = memoria()
    if min(estado.libre, estado.libre_compromiso) < MIN_LIBRE:
        raise RuntimeError("Se requieren 4 GiB físicos y de compromiso disponibles.")


def entorno():
    import winreg

    estado = memoria()
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as clave:
        cpu = winreg.QueryValueEx(clave, "ProcessorNameString")[0].strip()
    tamano = w.DWORD()
    api = windows()
    api.GetLogicalProcessorInformationEx(0, None, c.byref(tamano))
    buffer = c.create_string_buffer(tamano.value)
    if not api.GetLogicalProcessorInformationEx(0, buffer, c.byref(tamano)):
        raise c.WinError(c.get_last_error())
    inicio = fisicos = 0
    while inicio < tamano.value:
        longitud = w.DWORD.from_buffer(buffer, inicio + 4).value
        inicio += longitud
        fisicos += 1
    return {
        "sistema": platform.platform(), "python": sys.version,
        "procesador": cpu, "nucleos_fisicos": fisicos, "hilos_logicos": os.cpu_count(),
        "ram_total_mib": estado.total / MIB, "ram_libre_mib": estado.libre / MIB,
        "compromiso_libre_mib": estado.libre_compromiso / MIB,
        "ram_minima_libre_mib": MIN_LIBRE // MIB,
        "limite_proceso_mib": LIMITE_WORKER // MIB,
        "max_procesos_de_calculo": 1, "timeout_maximo_s": MAX_SEGUNDOS,
    }


class LimiteProceso:
    """El sistema aplica el máximo de memoria comprometida privada del worker."""

    def __init__(self):
        self.api = windows()
        self.api.CreateJobObjectW.argtypes = (c.c_void_p, w.LPCWSTR)
        self.api.CreateJobObjectW.restype = w.HANDLE
        self.api.GetCurrentProcess.restype = w.HANDLE
        self.api.SetInformationJobObject.argtypes = (w.HANDLE, c.c_int, c.c_void_p, w.DWORD)
        self.api.AssignProcessToJobObject.argtypes = (w.HANDLE, w.HANDLE)
        self.api.QueryInformationJobObject.argtypes = (
            w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD),
        )
        self.api.CloseHandle.argtypes = (w.HANDLE,)
        self.job = self.api.CreateJobObjectW(None, None)
        if not self.job:
            raise c.WinError(c.get_last_error())
        limites = LimitesExtendidos()
        limites.basicos.banderas = 0x00000100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        limites.limite_proceso = LIMITE_WORKER
        if not self.api.SetInformationJobObject(self.job, 9, c.byref(limites), c.sizeof(limites)):
            error = c.get_last_error()
            self.api.CloseHandle(self.job)
            raise c.WinError(error)
        if not self.api.AssignProcessToJobObject(self.job, self.api.GetCurrentProcess()):
            error = c.get_last_error()
            self.api.CloseHandle(self.job)
            raise c.WinError(error)

    def pico_mib(self):
        limites = LimitesExtendidos()
        if not self.api.QueryInformationJobObject(
            self.job, 9, c.byref(limites), c.sizeof(limites), None,
        ):
            raise c.WinError(c.get_last_error())
        return limites.pico_proceso / MIB

    def cerrar(self):
        self.api.CloseHandle(self.job)
