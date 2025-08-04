import json
from core.models import Tarea

def get_default_tasks():
    """Retorna la lista de tareas por defecto para un nuevo usuario."""
    fijas = [
        Tarea('Ordenar la cama', 'diaria', 1, 10, 'cuarto', 3, bloque_horario='mañana', tipo_dia='cualquier_dia'),
        Tarea('Desayunar', 'diaria', 1, 20, 'cocina', 3, bloque_horario='mañana', tipo_dia='cualquier_dia'),
        Tarea('Lavar trastes (desayuno)', 'diaria', 2, 15, 'cocina', 2, bloque_horario='mañana', tipo_dia='cualquier_dia'),
        Tarea('Regar plantas', 'semanal', 2, 15, 'jardín', 2, bloque_horario='mañana', tipo_dia='cualquier_dia'),
    ]
    limite = [
        Tarea('Ir al trabajo', 'diaria', 1, 20, 'transporte', 3, bloque_horario='mañana_fin', tipo_dia='entre_semana'),
        Tarea('Comer (cena)', 'diaria', 1, 30, 'cocina', 3, bloque_horario='tarde_inicio', tipo_dia='cualquier_dia'),
        Tarea('Lavar trastes (cena)', 'diaria', 2, 15, 'cocina', 2, bloque_horario='tarde_inicio', tipo_dia='cualquier_dia'),
        Tarea('Meditar', 'diaria', 1, 20, 'cuarto', 1, bloque_horario='tarde_inicio', tipo_dia='cualquier_dia'),
    ]
    flexibles = [
        Tarea('Limpieza general de cocina', 'semanal', 4, 75, 'cocina', 2, tipo_dia='fin_de_semana'),
        Tarea('Lavar ropa', 'semanal', 3, 90, 'lavanderia', 2, tipo_dia='fin_de_semana'),
        Tarea('Limpiar baños', 'quincenal', 5, 45, 'baño', 1, tipo_dia='fin_de_semana'),
        Tarea('Pagar cuentas y revisar presupuesto', 'mensual', 1, 30, 'oficina', 3, tipo_dia='entre_semana'),
        Tarea('Ejercicio', 'diaria', 4, 45, 'gimnasio', 2, tipo_dia='entre_semana'),
        Tarea('Organizar correo y escritorio', 'diaria', 1, 20, 'oficina', 1, tipo_dia='entre_semana'),
        Tarea('Preparar almuerzo del día siguiente', 'diaria', 2, 25, 'cocina', 3, tipo_dia='entre_semana'),
        Tarea('Leer un capítulo de un libro', 'diaria', 1, 30, 'cuarto', 1, tipo_dia='entre_semana'),
        Tarea('Hacer compras del supermercado', 'semanal', 3, 60, 'supermercado', 2, tipo_dia='fin_de_semana'),
        Tarea('Revisar correos electrónicos', 'diaria', 1, 15, 'oficina', 2, tipo_dia='entre_semana'),
        Tarea('Planificar la semana', 'semanal', 2, 30, 'oficina', 3, tipo_dia='fin_de_semana'),
        Tarea('Limpiar ventanas', 'quincenal', 4, 60, 'casa', 1, tipo_dia='fin_de_semana'),
    ]
    return fijas + limite + flexibles

def create_default_dataset(filepath='tasks.json'):
    """Crea el archivo JSON con las tareas por defecto si no existe."""
    default_tasks = get_default_tasks()
    tasks_as_dicts = [task.__dict__ for task in default_tasks]
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(tasks_as_dicts, f, indent=4, ensure_ascii=False)