# /core/models.py
from collections import namedtuple

TimeSlot = namedtuple('TimeSlot', ['start', 'end'])

class Tarea:
    def __init__(self, nombre, frecuencia, esfuerzo, duracion, lugar, prioridad, 
                 bloque_horario='cualquiera', tipo_dia='cualquier_dia'):
        self.nombre = nombre
        self.frecuencia = frecuencia
        self.esfuerzo = int(esfuerzo)
        self.duracion = int(duracion)  
        self.lugar = lugar.lower()
        self.prioridad = int(prioridad)
        self.bloque_horario = bloque_horario
        self.tipo_dia = tipo_dia

    def __repr__(self):
        return f"{self.nombre} ({self.duracion} min)"