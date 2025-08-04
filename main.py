# main.py
import tkinter as tk
import os
from app.main_window import TaskFitApp
from config.tasks_data import create_default_dataset
from config.default_configs import create_default_config_file

if __name__ == "__main__":

    if not os.path.exists('output'):
        os.makedirs('output')
    if not os.path.exists('tasks.json'):
        create_default_dataset('tasks.json')
    if not os.path.exists('config.json'):
        create_default_config_file('config.json')
        
    root = tk.Tk()
    app = TaskFitApp(root)
    root.mainloop()