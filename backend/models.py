class Medico:
    def __init__(self, id, nombre, max_turnos, dias_no_disponibles=None):
        self.id = id
        self.nombre = nombre
        self.max_turnos = max_turnos
        self.dias_no_disponibles = dias_no_disponibles or []


class Turno:
    def __init__(self, dia, tipo):
        self.dia = dia  # 0-6 (semana)
        self.tipo = tipo  # "mañana", "tarde", "noche"