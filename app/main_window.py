import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import os
import json
from PIL import Image, ImageTk

from core.planner import MonthlyPlanner
from core.models import Tarea
from config.tasks_data import create_default_dataset
from config.default_configs import create_default_config_file

class TaskFitApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TASKFIT+ Planificador Inteligente y Configurable")
        self.root.geometry("1000x750")
        
        self.planner = MonthlyPlanner([], {})
        
        self.tasks_dataset_path = 'tasks.json'
        self.config_path = 'config.json'
        
        self.create_widgets()
        self.cargar_configuracion_inicial()
        self.cargar_tareas_iniciales()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        left_column = ttk.Frame(main_frame)
        left_column.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        right_column = ttk.Frame(main_frame)
        right_column.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        config_frame = ttk.LabelFrame(left_column, text="A. Configuración de Disponibilidad")
        config_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(config_frame, text="Mañana Inicio:").grid(row=0, column=0, padx=5, pady=3, sticky="w")
        self.manana_inicio_entry = ttk.Entry(config_frame, width=10); self.manana_inicio_entry.grid(row=0, column=1)
        ttk.Label(config_frame, text="Mañana Fin:").grid(row=0, column=2, padx=5, pady=3, sticky="w")
        self.manana_fin_entry = ttk.Entry(config_frame, width=10); self.manana_fin_entry.grid(row=0, column=3)
        ttk.Label(config_frame, text="Tarde Inicio:").grid(row=1, column=0, padx=5, pady=3, sticky="w")
        self.tarde_inicio_entry = ttk.Entry(config_frame, width=10); self.tarde_inicio_entry.grid(row=1, column=1)
        ttk.Label(config_frame, text="Tarde Fin:").grid(row=1, column=2, padx=5, pady=3, sticky="w")
        self.tarde_fin_entry = ttk.Entry(config_frame, width=10); self.tarde_fin_entry.grid(row=1, column=3)
        ttk.Button(config_frame, text="Guardar Horarios", command=self.save_config).grid(row=2, column=0, columnspan=4, pady=5)

        task_frame = ttk.LabelFrame(left_column, text="B. Añadir/Editar Tarea")
        task_frame.pack(fill="x", pady=(0, 10))
        labels = ["Nombre:", "Duración (min):", "Frecuencia:", "Esfuerzo (1-5):", "Lugar:", "Prioridad (1-3):", "Tipo de Bloque:", "Aplicar en:"]
        for i, label_text in enumerate(labels):
            ttk.Label(task_frame, text=label_text).grid(row=i, column=0, padx=5, pady=3, sticky="w")
        self.nombre_entry = ttk.Entry(task_frame, width=28); self.duracion_entry = ttk.Entry(task_frame, width=28)
        self.frecuencia_combo = ttk.Combobox(task_frame, values=['diaria', 'semanal', 'quincenal', 'mensual'], width=25)
        self.esfuerzo_entry = ttk.Entry(task_frame, width=28); self.lugar_entry = ttk.Entry(task_frame, width=28)
        self.prioridad_entry = ttk.Entry(task_frame, width=28)
        self.bloque_combo = ttk.Combobox(task_frame, values=['cualquiera', 'mañana', 'mañana_fin', 'tarde_inicio'], width=25)
        self.tipo_dia_combo = ttk.Combobox(task_frame, values=['cualquier_dia', 'entre_semana', 'fin_de_semana'], width=25)
        entries = [self.nombre_entry, self.duracion_entry, self.frecuencia_combo, self.esfuerzo_entry, self.lugar_entry, self.prioridad_entry, self.bloque_combo, self.tipo_dia_combo]
        for i, entry in enumerate(entries): entry.grid(row=i, column=1, padx=5, pady=3)
        self.frecuencia_combo.set('diaria'); self.bloque_combo.set('cualquiera'); self.tipo_dia_combo.set('cualquier_dia')
        ttk.Button(task_frame, text="Añadir Tarea", command=self.add_task).grid(row=8, column=1, pady=10)

        list_frame = ttk.LabelFrame(left_column, text="C. Dataset de Tareas")
        list_frame.pack(fill="both", expand=True, pady=(0, 10))
        self.task_listbox = tk.Listbox(list_frame, height=12)
        self.task_listbox.pack(side="top", fill="both", expand=True, padx=5, pady=5)
        button_frame = ttk.Frame(list_frame)
        button_frame.pack(fill='x', pady=5)
        ttk.Button(button_frame, text="Guardar Tareas", command=self.save_tasks).pack(side='left', expand=True)
        ttk.Button(button_frame, text="Cargar Tareas", command=self.load_tasks).pack(side='left', expand=True)
        
        ttk.Button(left_column, text="4. Generar Plan Mensual", command=self.run_generation_thread, style="Accent.TButton").pack(pady=10, fill="x")
        self.root.style = ttk.Style(); self.root.style.configure("Accent.TButton", font=("Helvetica", 12, "bold"))
        
        result_frame = ttk.LabelFrame(right_column, text="Plan Mensual Optimizado")
        result_frame.pack(fill="both", expand=True)
        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, state="disabled", font=("Courier New", 10))
        self.result_text.pack(fill="both", expand=True, padx=5, pady=5)

        # Tabla comparativa
        self.tabla_frame = ttk.LabelFrame(right_column, text="Comparación de Opciones")
        self.tabla_frame.pack(fill="both", pady=10)
        self.tabla = ttk.Treeview(self.tabla_frame, columns=("Fecha", "Opción", "Tiempo", "Esfuerzo", "Cambios", "Fitness"), show="headings")
        self.tabla.heading("Fecha", text="Fecha")
        self.tabla.heading("Opción", text="Opción")
        self.tabla.heading("Tiempo", text="Tiempo (min)")
        self.tabla.heading("Esfuerzo", text="Esfuerzo")
        self.tabla.heading("Cambios", text="Cambios de Lugar")
        self.tabla.heading("Fitness", text="Fitness")
        self.tabla.column("Fecha", width=100)
        self.tabla.column("Opción", width=80)
        self.tabla.column("Tiempo", width=80)
        self.tabla.column("Esfuerzo", width=80)
        self.tabla.column("Cambios", width=100)
        self.tabla.column("Fitness", width=80)
        self.tabla.pack(fill="both", padx=5, pady=5)

    def add_task(self):
         # Se activa cuando el usuario hace clic en "Añadir Tarea".
        try:
            # Recoge los datos de los campos de texto y combos de la UI.
            # Crea un objeto 'Tarea' con esos datos.
            tarea = Tarea(self.nombre_entry.get(), self.frecuencia_combo.get(), self.esfuerzo_entry.get(), self.duracion_entry.get(), self.lugar_entry.get(), self.prioridad_entry.get(), bloque_horario=self.bloque_combo.get(), tipo_dia=self.tipo_dia_combo.get())
            # Añade la nueva tarea a la lista de tareas del planificador.
            self.planner.todas_las_tareas.append(tarea); 
             # Actualiza la lista visual en la UI.
            self.update_task_listbox()
        except Exception as e: messagebox.showerror("Error de Entrada", f"Por favor, verifica los datos de la tarea: {e}")
    
    def update_task_listbox(self):
         # Borra y vuelve a dibujar la lista de tareas en la UI.
        self.task_listbox.delete(0, tk.END)
        for task in sorted(self.planner.todas_las_tareas, key=lambda t: t.nombre):
            tipo_bloque_map = {'cualquiera': 'Flex', 'mañana_fin': 'Límite', 'tarde_inicio': 'Límite', 'mañana': 'Fija'}; tipo_bloque = tipo_bloque_map.get(task.bloque_horario, 'Fija')
            tipo_dia_map = {'entre_semana':'Sem', 'fin_de_semana':'Finde', 'cualquier_dia':'Todos'}; tipo_dia = tipo_dia_map.get(task.tipo_dia, '')
            self.task_listbox.insert(tk.END, f"[{tipo_bloque} - {tipo_dia}] {task.nombre}")

    def cargar_tareas_iniciales(self):
        # Al iniciar, no cargamos ninguna tarea por defecto para permitir al usuario
        # crear su propio conjunto de datos desde cero.
        if not os.path.exists(self.tasks_dataset_path):
            create_default_dataset(self.tasks_dataset_path) # Crea el archivo con datos por defecto la primera vez
        
        # Ahora, en lugar de cargar, simplemente inicializamos la lista vacía.
        self.planner.todas_las_tareas = []
        self.update_task_listbox()

    def save_tasks(self):
        # Permite al usuario guardar su lista actual de tareas en un archivo JSON.
        filepath = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")], initialfile="tasks.json")
        if not filepath: return
        try:
            # IMPORTANTE: Convierte la lista de objetos 'Tarea' a una lista de diccionarios,
            # que es el formato que JSON puede entender.
            tasks_as_dicts = [task.__dict__ for task in self.planner.todas_las_tareas]
            with open(filepath, 'w', encoding='utf-8') as f: json.dump(tasks_as_dicts, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Éxito", f"Tareas guardadas en {os.path.basename(filepath)}")
        except Exception as e: messagebox.showerror("Error al Guardar", f"No se pudo guardar el archivo: {e}")

    def load_tasks(self, path=None):
         # Permite al usuario cargar una lista de tareas desde un archivo JSON.
        if not path: path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not path or not os.path.exists(path): return
        try:
            with open(path, 'r', encoding='utf-8') as f: tasks_from_json = json.load(f)
            self.planner.todas_las_tareas = [Tarea(**data) for data in tasks_from_json]
            self.update_task_listbox()
        except Exception as e: messagebox.showerror("Error al Cargar", f"El archivo no es un dataset de tareas válido: {e}")

    def cargar_configuracion_inicial(self):
        # Carga los horarios del usuario desde 'config.json' al iniciar.
        if not os.path.exists(self.config_path): create_default_config_file(self.config_path)
        self.load_config()

    def load_config(self):
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f: config = json.load(f)
            self.manana_inicio_entry.delete(0, tk.END); self.manana_inicio_entry.insert(0, config.get("hora_inicio_manana", "06:00"))
            self.manana_fin_entry.delete(0, tk.END); self.manana_fin_entry.insert(0, config.get("hora_fin_manana", "08:00"))
            self.tarde_inicio_entry.delete(0, tk.END); self.tarde_inicio_entry.insert(0, config.get("hora_inicio_tarde", "16:00"))
            self.tarde_fin_entry.delete(0, tk.END); self.tarde_fin_entry.insert(0, config.get("hora_fin_tarde", "22:00"))
        except Exception as e: messagebox.showerror("Error de Configuración", f"No se pudo cargar config.json: {e}")

    def save_config(self):
        try:
            config = {
                "hora_inicio_manana": self.manana_inicio_entry.get(), "hora_fin_manana": self.manana_fin_entry.get(),
                "hora_inicio_tarde": self.tarde_inicio_entry.get(), "hora_fin_tarde": self.tarde_fin_entry.get()
            }
            with open(self.config_path, 'w', encoding='utf-8') as f: json.dump(config, f, indent=4)
            messagebox.showinfo("Éxito", "Configuración de horarios guardada.")
        except Exception as e: messagebox.showerror("Error al Guardar", f"No se pudo guardar la configuración: {e}")

    def run_generation_thread(self):
        self.result_text.config(state="normal"); self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, "Iniciando planificación con tus horarios...\nRevisa la consola para ver el progreso...")
        self.result_text.config(state="disabled")
        self.tabla.delete(*self.tabla.get_children())  # Limpiar tabla
        current_config = {
            "hora_inicio_manana": self.manana_inicio_entry.get(), "hora_fin_manana": self.manana_fin_entry.get(),
            "hora_inicio_tarde": self.tarde_inicio_entry.get(), "hora_fin_tarde": self.tarde_fin_entry.get()
        }
        thread = threading.Thread(target=self.generar_plan_en_hilo, 
                                 args=(list(self.planner.todas_las_tareas), current_config), 
                                 daemon=True)
        thread.start()

    def generar_plan_en_hilo(self, tareas_actuales, availability_config):
        try:
            planner_hilo = MonthlyPlanner(tareas_actuales, availability_config)
            plan_resultado, opciones_resultados = planner_hilo.generate_plan_mensual()
            self.root.after(0, self.actualizar_ui_post_plan, plan_resultado, planner_hilo.fitness_plot_path, opciones_resultados)
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            self.root.after(0, messagebox.showerror, "Error en Planificación", f"Ocurrió un error:\n{e}\n\nDetalles:\n{error_details}")

    def actualizar_ui_post_plan(self, plan_str, plot_path, opciones_resultados):
        self.result_text.config(state="normal"); self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, plan_str); self.result_text.config(state="disabled")
        for opcion in opciones_resultados:
            self.tabla.insert("", "end", values=(
                opcion['fecha'], opcion['opcion'], f"{opcion['tiempo']:.0f}", 
                opcion['esfuerzo'], opcion['cambios_lugar'], f"{opcion['fitness']:.2f}"
            ))
        if os.path.exists(plot_path): self.mostrar_grafica(plot_path)

    def mostrar_grafica(self, plot_path):
        top = tk.Toplevel(self.root)
        top.title("Gráfica de Evolución del Fitness")
        img = Image.open(plot_path)
        ph = ImageTk.PhotoImage(img)
        label = tk.Label(top, image=ph)
        label.image = ph
        label.pack()