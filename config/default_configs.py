# /config/default_configs.py
import json

def get_default_availability():
    """Retorna los horarios por defecto."""
    return {
        "hora_inicio_manana": "06:00",
        "hora_fin_manana": "08:00",
        "hora_inicio_tarde": "16:00",
        "hora_fin_tarde": "22:00"
    }

def create_default_config_file(filepath='config.json'):
    """Crea el archivo de configuración de horarios por defecto si no existe."""
    default_config = get_default_availability()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(default_config, f, indent=4)