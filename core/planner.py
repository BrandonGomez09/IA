import datetime
import random
import matplotlib.pyplot as plt
from core.models import TimeSlot

class MonthlyPlanner:
    def __init__(self, todas_las_tareas, availability_config):
        """
        Inicializa el planificador con la lista de tareas y la configuración de horarios.
        - Entradas: todas_las_tareas (lista de objetos Tarea con nombre, frecuencia, esfuerzo, duración, lugar, prioridad, bloque_horario, tipo_dia),
                    availability_config (diccionario con horarios de mañana y tarde).
        - Base de conocimiento: Almacena las tareas con sus atributos (tiempo, esfuerzo, lugar, prioridad).
        """
        self.todas_las_tareas = todas_las_tareas
        self.tareas_flexibles_dia = []
        self.gaps_disponibles = []
        self.fitness_plot_path = "output/fitness_plot.png"
        self.fitness_history = {'mejor': [], 'promedio': [], 'peor': []}
        try:
            self.hora_inicio_manana = datetime.datetime.strptime(availability_config.get("hora_inicio_manana", "05:00"), "%H:%M")
            self.hora_fin_manana = datetime.datetime.strptime(availability_config.get("hora_fin_manana", "08:00"), "%H:%M")
            self.hora_inicio_tarde = datetime.datetime.strptime(availability_config.get("hora_inicio_tarde", "16:00"), "%H:%M")
            self.hora_fin_tarde = datetime.datetime.strptime(availability_config.get("hora_fin_tarde", "22:00"), "%H:%M")
        except (ValueError, KeyError) as e:
            raise ValueError(f"El formato de hora en la configuración es inválido. Usa HH:MM. Error: {e}")

    def generate_plan_mensual(self):
        hoy = datetime.date.today()
        plan_mensual_str = f"--- PLAN MENSUAL LÓGICO Y OPTIMIZADO (Inicia: {hoy.strftime('%d-%m-%Y')}) ---\n\n"
        resultados_opciones = []
        for i in range(30):
            plan_diario, opciones_diarias = self.generar_plan_diario(hoy, i)
            plan_mensual_str += plan_diario
            resultados_opciones.extend(opciones_diarias)
        return plan_mensual_str, resultados_opciones

    def generar_plan_diario(self, hoy, dia_offset):
        fecha_actual = hoy + datetime.timedelta(days=dia_offset)
        plan_diario_tuplas = []
        opciones_diarias = []
        tareas_hoy_todas = self._determinar_tareas_para_hoy(fecha_actual)

        #Esto asegura que OBJ1 (minimizar tiempo total)
        self.gaps_disponibles = self._calcular_gaps_logicos(tareas_hoy_todas, plan_diario_tuplas, fecha_actual)
        self.tareas_flexibles_dia = [t for t in tareas_hoy_todas if t.bloque_horario == 'cualquiera']
        if len(self.tareas_flexibles_dia) > 1:
            self.fitness_history = {'mejor': [], 'promedio': [], 'peor': []}

            #Evalua todas las soluciones en cada generación y seleccionar las mejores
            best_solutions = self._run_genetic_algorithm()
            for idx, (solution, solution_fitness) in enumerate(best_solutions):
                mejor_plan_simulado = self._simular_plan(solution)
                if mejor_plan_simulado:
                    
                    total_time = sum((end - start).total_seconds() / 60 for start, end, _ in mejor_plan_simulado)
                    total_effort = sum(tarea.esfuerzo for _, _, tarea in mejor_plan_simulado)
                    location_changes = sum(1 for i in range(1, len(mejor_plan_simulado)) if mejor_plan_simulado[i][2].lugar != mejor_plan_simulado[i-1][2].lugar)
                    opciones_diarias.append({
                        'fecha': fecha_actual.strftime('%Y-%m-%d'),
                        'opcion': f'Opción {idx+1}',
                        'plan': mejor_plan_simulado,
                        'tiempo': total_time,
                        'esfuerzo': total_effort,
                        'cambios_lugar': location_changes,
                        'fitness': solution_fitness
                    })
                    if idx == 0:
                        plan_diario_tuplas.extend(mejor_plan_simulado)
                self._plot_custom_fitness(f"Evolución del Fitness - {fecha_actual.strftime('%Y-%m-%d')}")
        elif len(self.tareas_flexibles_dia) == 1:
            solution = [0]

            #: Convierte la solución (índices de tareas)

            plan_simulado = self._simular_plan(solution)
            if plan_simulado:
                plan_diario_tuplas.extend(plan_simulado)
        plan_diario_tuplas.sort(key=lambda x: x[0])
        plan_diario_str = self._formatear_plan_diario(fecha_actual, plan_diario_tuplas, opciones_diarias)
        return plan_diario_str, opciones_diarias

    def _run_genetic_algorithm(self):
        """
        Algoritmo genético para optimizar el orden de tareas flexibles.
        - Variables a optimizar:
          * Tiempo total (OBJ1): Minimizado al asignar tareas en huecos disponibles sin solapamiento.
          * Esfuerzo físico acumulado (OBJ2): Minimizado en _fitness_func al penalizar esfuerzo alto y fatiga.
          * Cambios de lugar (OBJ3): Minimizado en _fitness_func al penalizar transiciones entre ubicaciones.
        - Proceso:
          1. Inicializa una población de 100 permutaciones aleatorias de tareas flexibles.
          2. Evalúa cada solución con _fitness_func.
          3. Selecciona padres mediante torneo (para diversidad).
          4. Aplica cruza (OX) y mutación (40% probabilidad) para generar nuevas soluciones.
          5. Guarda soluciones únicas de cada generación y selecciona las 3 mejores al final.
        - Salida: Lista de 3 soluciones únicas (orden de tareas y su fitness) para mostrar como opciones.
        """
        num_generations = 100
        population_size = 100
        num_parents = 10
        mutation_probability = 0.4  # Alta probabilidad para mantener diversidad
        population = [random.sample(range(len(self.tareas_flexibles_dia)), len(self.tareas_flexibles_dia)) for _ in range(population_size)]
        best_solutions_by_generation = []  # Almacena soluciones únicas por generación

        for generation in range(num_generations):
            fitness_values = [self._fitness_func(solution) for solution in population]
            self.fitness_history['mejor'].append(max(fitness_values))
            self.fitness_history['promedio'].append(sum(fitness_values) / len(fitness_values))
            self.fitness_history['peor'].append(min(fitness_values))
            print(f"Generación {generation + 1} | Mejor Fitness: {max(fitness_values):.2f}")

            # Guardar la mejor solución de esta generación si es única e Identifica la solución con el mayor fitness en la generación actual.
            best_idx = fitness_values.index(max(fitness_values))

            best_solution = population[best_idx].copy()
            best_fitness = fitness_values[best_idx]
            if not any(tuple(best_solution) == tuple(sol) for sol, _ in best_solutions_by_generation):

                #Almacena la mejor solución si es única.
                best_solutions_by_generation.append((best_solution, best_fitness))

            # Selección por torneo para aumentar diversidad
            parents = self._select_parents_tournament(population, fitness_values, num_parents)
            offspring = []
            for i in range(0, len(parents), 2):
                if i + 1 < len(parents):
                    child1, child2 = self._crossover(parents[i], parents[i+1])
                    offspring.extend([child1, child2])
            for child in offspring:
                if random.random() < mutation_probability:
                    self._mutate(child)
            combined_population = population + offspring
            combined_fitness = [self._fitness_func(sol) for sol in combined_population]
            population = [combined_population[i] for i in sorted(range(len(combined_fitness)), key=lambda k: combined_fitness[k], reverse=True)[:population_size]]

        # Seleccionar las tres mejores soluciones únicas
        best_solutions_by_generation.sort(key=lambda x: x[1], reverse=True)
        best_solutions = []
        seen_solutions = set()
        for sol, fit in best_solutions_by_generation:
            sol_tuple = tuple(sol)
            if sol_tuple not in seen_solutions:
                best_solutions.append((sol, fit))
                seen_solutions.add(sol_tuple)
            if len(best_solutions) >= 3:
                break

        # Si no hay suficientes soluciones únicas, generar algunas adicionales
        while len(best_solutions) < 3 and population:
            extra_solution = random.choice(population)
            extra_fitness = self._fitness_func(extra_solution)
            if tuple(extra_solution) not in seen_solutions:
                best_solutions.append((extra_solution, extra_fitness))
                seen_solutions.add(tuple(extra_solution))
            population = [sol for sol in population if tuple(sol) != tuple(extra_solution)]

        return best_solutions[:3]

    def _select_parents_tournament(self, population, fitness_values, num_parents, tournament_size=3):

        parents = []
        for _ in range(num_parents):
            tournament_indices = random.sample(range(len(population)), tournament_size)
            tournament_fitness = [fitness_values[i] for i in tournament_indices]
            winner_idx = tournament_indices[tournament_fitness.index(max(tournament_fitness))]
            parents.append(population[winner_idx].copy())
        return parents

    def _select_parents(self, population, fitness_values, num_parents):
        """
        Selección por ruleta: Selecciona padres proporcionalmente a su fitness.
        - Usado como respaldo, pero el torneo es preferido para diversidad.
        """
        total_fitness = sum(max(f, 0) for f in fitness_values)
        if total_fitness == 0:
            total_fitness = 1
        probabilities = [max(f, 0) / total_fitness for f in fitness_values]
        parents = []
        for _ in range(num_parents):
            r = random.random()
            cumulative_prob = 0
            for i, prob in enumerate(probabilities):
                cumulative_prob += prob
                if r <= cumulative_prob:
                    parents.append(population[i].copy())
                    break
            else:
                parents.append(random.choice(population).copy())
        return parents

    def _crossover(self, parent1, parent2):
        size = len(parent1)
        start, end = sorted(random.sample(range(size), 2))
        child1 = [-1] * size
        child2 = [-1] * size
        child1[start:end+1] = parent1[start:end+1]
        child2[start:end+1] = parent2[start:end+1]
        p1_remaining = [x for x in parent2 if x not in child1[start:end+1]]
        p2_remaining = [x for x in parent1 if x not in child2[start:end+1]]
        p1_idx = p2_idx = 0
        for i in range(size):
            if child1[i] == -1:
                child1[i] = p1_remaining[p1_idx]
                p1_idx += 1
            if child2[i] == -1:
                child2[i] = p2_remaining[p2_idx]
                p2_idx += 1
        return child1, child2

    def _mutate(self, solution):
        """
        Mutación: Reordena aleatoriamente un segmento de la solución.
        - Probabilidad de mutación (0.4) asegura diversidad en las soluciones.
        - Ayuda a explorar nuevos órdenes de tareas.
        """
        size = len(solution)
        start, end = sorted(random.sample(range(size), 2))
        segment = solution[start:end+1]
        random.shuffle(segment)
        solution[start:end+1] = segment

    def _calcular_gaps_logicos(self, tareas_hoy, plan_diario, fecha_actual):
        """
        Calcula huecos disponibles para tareas flexibles, respetando tareas fijas y de límite.
        - Entrada: Lista de tareas del día, plan parcial, fecha actual.
        - Proceso: Asigna tareas fijas (bloque_horario='mañana') y de límite ('mañana_fin', 'tarde_inicio'),
                  y calcula los huecos de tiempo libre.
        - Salida: Lista de huecos (TimeSlot) disponibles para tareas flexibles.
        - Planeación a un mes: Evita interrupciones al respetar franjas horarias ocupadas.
        """
        es_finde = fecha_actual.weekday() >= 5
        eventos = []
        tareas_fijas = sorted([t for t in tareas_hoy if t.bloque_horario == 'mañana'], key=lambda x: x.nombre)
        hora_actual = self.hora_inicio_manana
        for tarea in tareas_fijas:
            inicio, fin = hora_actual, hora_actual + datetime.timedelta(minutes=tarea.duracion)
            eventos.append({'inicio': inicio, 'fin': fin, 'tarea': tarea})
            hora_actual = fin
        tareas_limite_manana = [t for t in tareas_hoy if t.bloque_horario == 'mañana_fin']
        if not es_finde and tareas_limite_manana:
            tarea_trabajo = tareas_limite_manana[0]
            inicio = self.hora_fin_manana - datetime.timedelta(minutes=tarea_trabajo.duracion)
            eventos.append({'inicio': inicio, 'fin': self.hora_fin_manana, 'tarea': tarea_trabajo})
        tareas_limite_tarde = sorted([t for t in tareas_hoy if t.bloque_horario == 'tarde_inicio'], key=lambda x: x.nombre)
        hora_actual_tarde = self.hora_inicio_tarde
        for tarea in tareas_limite_tarde:
            inicio, fin = hora_actual_tarde, hora_actual_tarde + datetime.timedelta(minutes=tarea.duracion)
            eventos.append({'inicio': inicio, 'fin': fin, 'tarea': tarea})
            hora_actual_tarde = fin
        eventos.sort(key=lambda x: x['inicio'])
        plan_diario.extend([(e['inicio'], e['fin'], e['tarea']) for e in eventos])
        gaps = []
        tiempo_libre_actual = self.hora_inicio_manana
        for evento in eventos:
            if evento['inicio'] > tiempo_libre_actual:
                gaps.append(TimeSlot(tiempo_libre_actual, evento['inicio']))
            tiempo_libre_actual = max(tiempo_libre_actual, evento['fin'])
        if tiempo_libre_actual < self.hora_fin_tarde:
            gaps.append(TimeSlot(tiempo_libre_actual, self.hora_fin_tarde))
        return [g for g in gaps if (g.end - g.start).total_seconds() > 0]

    def _simular_plan(self, solution):
        """
        Simula un plan asignando tareas flexibles a los huecos disponibles.
        - Entrada: Solución (orden de índices de tareas flexibles).
        - Proceso: Asigna cada tarea a un hueco disponible, actualizando los huecos restantes.
        - Salida: Lista de tuplas (inicio, fin, tarea) o None si no se puede asignar.
        - OBJ1 (Minimizar tiempo): Asegura que las tareas se asignen sin solapamiento en los huecos disponibles.
        """
        orden_tareas = [self.tareas_flexibles_dia[i] for i in solution]
        gaps_mutables = sorted(list(self.gaps_disponibles), key=lambda g: g.start)
        plan_simulado = []
        for tarea in orden_tareas:
            asignada = False
            for i, gap in enumerate(gaps_mutables):
                if tarea.duracion <= (gap.end - gap.start).total_seconds() / 60:
                    hora_inicio, hora_fin = gap.start, gap.start + datetime.timedelta(minutes=tarea.duracion)
                    plan_simulado.append((hora_inicio, hora_fin, tarea))
                    gaps_mutables[i] = TimeSlot(hora_fin, gap.end)
                    asignada = True
                    break
            if not asignada:
                return None
        return plan_simulado

    def _fitness_func(self, solution):
        """
        Calcula el fitness de una solución (orden de tareas).
        - Fórmula de fitness:
          fitness = (peso_prioridad * beneficio_prioridad_norm) -
                    (peso_esfuerzo * costo_esfuerzo_norm) -
                    (peso_cambios * costo_cambios_norm) -
                    (peso_horario * costo_horario_norm)
        """
        plan_simulado = self._simular_plan(solution)
        if plan_simulado is None:
            return 0.0
        distancia_lugares = {
            ('cocina', 'lavanderia'): 2, ('cocina', 'gimnasio'): 3, ('cocina', 'oficina'): 2,
            ('oficina', 'cocina'): 2, ('oficina', 'cuarto'): 1, ('oficina', 'gimnasio'): 3,
            ('cuarto', 'cocina'): 2, ('cuarto', 'baño'): 0.5, ('cuarto', 'gimnasio'): 3,
            ('gimnasio', 'cocina'): 3, ('gimnasio', 'oficina'): 3, ('gimnasio', 'cuarto'): 3,
        }
        max_distancia = 3
        esfuerzo_acumulado, factor_fatiga, costo_total_cambios, penalizacion_horario, puntaje_prioridad = 0.0, 1.0, 0, 0, 0.0
        for i, (inicio, fin, tarea) in enumerate(plan_simulado):
            esfuerzo_acumulado += tarea.esfuerzo * factor_fatiga
            factor_fatiga += 0.05 * tarea.esfuerzo
            if i > 0:
                lugar_anterior = plan_simulado[i-1][2].lugar
                if tarea.lugar != lugar_anterior:
                    costo_cambio = distancia_lugares.get((lugar_anterior, tarea.lugar), 1)
                    costo_total_cambios += costo_cambio
            if tarea.esfuerzo >= 4 and inicio.hour < 12:
                penalizacion_horario += 1
            puntaje_prioridad += tarea.prioridad * (len(plan_simulado) - i)
        num_tareas = len(plan_simulado)
        if num_tareas == 0:
            return 0.0
        max_esfuerzo_posible = sum(t.esfuerzo for t in self.tareas_flexibles_dia) * (1 + 0.05 * num_tareas)
        
        #Normaliza entre 0 y 1 (menor es mejor).
        costo_esfuerzo_norm = esfuerzo_acumulado / max_esfuerzo_posible if max_esfuerzo_posible > 0 else 0
        max_costo_cambios_posible = (num_tareas - 1) * max_distancia
        costo_cambios_norm = costo_total_cambios / max_costo_cambios_posible if max_costo_cambios_posible > 0 else 0
        costo_horario_norm = penalizacion_horario / num_tareas
        max_prioridad_posible = sum(t.prioridad * (num_tareas - i) for i, t in enumerate(self.tareas_flexibles_dia))
        beneficio_prioridad_norm = puntaje_prioridad / max_prioridad_posible if max_prioridad_posible > 0 else 0

        #FORMULAS DE TODO JUNTO
        peso_esfuerzo, peso_cambios, peso_horario, peso_prioridad = 0.3, 0.2, 0.15, 0.35
        fitness = (peso_prioridad * beneficio_prioridad_norm) - \
                  (peso_esfuerzo * costo_esfuerzo_norm) - \
                  (peso_cambios * costo_cambios_norm) - \
                  (peso_horario * costo_horario_norm)
        return fitness

    def _plot_custom_fitness(self, title):
        if not self.fitness_history['mejor']:
            return
        plt.figure(figsize=(10, 6))
        plt.plot(self.fitness_history['mejor'], label='Mejor Solución', color='green')
        plt.plot(self.fitness_history['promedio'], label='Promedio de Población', color='blue', linestyle='--')
        plt.plot(self.fitness_history['peor'], label='Peor Solución', color='red', linestyle=':')
        plt.title(title, fontsize=16)
        plt.xlabel("Generación", fontsize=12)
        plt.ylabel("Aptitud (Fitness)", fontsize=12)
        plt.legend()
        plt.grid(True)
        plt.savefig(self.fitness_plot_path)
        plt.close()

    def _determinar_tareas_para_hoy(self, fecha):

        es_finde = fecha.weekday() >= 5
        tareas_hoy = []
        for tarea in self.todas_las_tareas:
            tipo_dia_valido = (tarea.tipo_dia == 'cualquier_dia') or (tarea.tipo_dia == 'entre_semana' and not es_finde) or (tarea.tipo_dia == 'fin_de_semana' and es_finde)
            if tipo_dia_valido:
                if tarea.frecuencia == 'diaria':
                    tareas_hoy.append(tarea)
                elif tarea.frecuencia == 'semanal' and fecha.weekday() == 6:
                    tareas_hoy.append(tarea)
                elif tarea.frecuencia == 'quincenal' and (fecha.day == 15 or fecha.day == 30):
                    tareas_hoy.append(tarea)
                elif tarea.frecuencia == 'mensual' and fecha.day == 1:
                    tareas_hoy.append(tarea)
        return tareas_hoy

    def _formatear_plan_diario(self, fecha, plan, opciones_diarias):

        es_finde = fecha.weekday() >= 5
        header = f"{'='*16} DÍA: {fecha.strftime('%A, %d de %B')} ({'Fin de Semana' if es_finde else 'Día Laboral'}) {'='*16}\n"
        body = ""
        if not plan and not self.tareas_flexibles_dia:
            body = "🎉 ¡Día libre! No hay tareas programadas.\n"
        elif not any(t[2] for t in plan) and not self.tareas_flexibles_dia:
            body = "🎉 ¡Día libre! No hay tareas programadas.\n"
        else:
            if opciones_diarias:
                body += "MEJOR PLAN (Opción 1):\n"
                for start, end, tarea in plan:
                    if tarea:
                        body += f"  [{start.strftime('%H:%M')}-{end.strftime('%H:%M')}] {tarea.nombre:<35} (📍 {tarea.lugar.title()})\n"
                body += "\nOtras Opciones:\n"
                for opcion in opciones_diarias[1:]:
                    body += f"{opcion['opcion']}:\n"
                    for start, end, tarea in opcion['plan']:
                        body += f"    [{start.strftime('%H:%M')}-{end.strftime('%H:%M')}] {tarea.nombre:<35} (📍 {tarea.lugar.title()})\n"
                    body += f"    Tiempo: {opcion['tiempo']:.0f} min, Esfuerzo: {opcion['esfuerzo']}, Cambios de Lugar: {opcion['cambios_lugar']}, Fitness: {opcion['fitness']:.2f}\n\n"
            else:
                body += "PLAN DEL DÍA:\n"
                for start, end, tarea in plan:
                    if tarea:
                        body += f"  [{start.strftime('%H:%M')}-{end.strftime('%H:%M')}] {tarea.nombre:<35} (📍 {tarea.lugar.title()})\n"
        return header + body + "\n"