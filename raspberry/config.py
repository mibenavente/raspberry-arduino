# -*- coding: utf-8 -*-
"""Configuración central del indicador de atención grupal.

Todas las constantes ajustables del sistema (Raspberry Pi) viven aquí para
facilitar la puesta a punto sin tocar la lógica de `indicador.py`.

Requisitos cubiertos:
- Comunicación USB Serial a 9600 baudios (enlace real o puerto virtual socat).
- Ventana de agregación de 5 minutos.
- Umbrales del indicador de orientación.
"""

# ---------------------------------------------------------------------------
# Comunicación serie (Arduino <-> Raspberry Pi)
# ---------------------------------------------------------------------------
# Enlace USB real: en Linux suele ser "/dev/ttyACM0" o "/dev/ttyUSB0".
# Prueba con puerto virtual (socat): apuntar al extremo opuesto al simulador.
#   socat -d -d pty,raw,echo=0,link=/tmp/ttyA pty,raw,echo=0,link=/tmp/ttyB
#   -> el simulador usa /tmp/ttyA y el indicador usa /tmp/ttyB.
PUERTO_SERIE = "/tmp/ttyB"
BAUDIOS = 9600

# ---------------------------------------------------------------------------
# Captura y procesamiento de video
# ---------------------------------------------------------------------------
# 0 = cámara por defecto. Para un video de stock/sintético: "video_prueba.mp4".
RUTA_VIDEO = 0

ANCHO_PROCESO = 640          # Ancho al que se reescala cada fotograma
ALTO_PROCESO = 480           # Alto al que se reescala cada fotograma

# Descarte de fotogramas: solo se analiza un fotograma cada N segundos.
INTERVALO_MUESTREO_S = 2.0

# ---------------------------------------------------------------------------
# Ventana de agregación y niveles
# ---------------------------------------------------------------------------
VENTANA_SEGUNDOS = 300        # 5 minutos por ventana

# Porcentaje de orientación hacia la cámara -> nivel.
#   >= UMBRAL_NIVEL_0 ............ nivel 0 (normal / verde)
#   >= UMBRAL_NIVEL_1 ............ nivel 1 (medio / amarillo)
#   <  UMBRAL_NIVEL_1 ............ nivel 2 (bajo / rojo + buzzer)
UMBRAL_NIVEL_0 = 70.0
UMBRAL_NIVEL_1 = 40.0

# ---------------------------------------------------------------------------
# Detección de orientación (proxy con cascada frontal de OpenCV)
# ---------------------------------------------------------------------------
# Un rostro se considera "orientado hacia la cámara" cuando la cascada frontal
# de OpenCV lo detecta. Es una aproximación honesta: no se estiman identidades.
CASCADA_ROSTRO = "haarcascade_frontalface_default.xml"
# Los rostros que NO miran a la cámara se aproximan con la cascada de perfil.
CASCADA_PERFIL = "haarcascade_profileface.xml"
ESCALA_CASCADA = 1.1          # Factor de escala del detector
VECINOS_MINIMOS = 5           # Vecinos mínimos para aceptar una detección
TAMANO_MINIMO_ROSTRO = (60, 60)

# ---------------------------------------------------------------------------
# Salida de datos (privacidad: solo datos agregados)
# ---------------------------------------------------------------------------
RUTA_CSV = "datos_atencion.csv"

# Cabecera exacta exigida por el enunciado.
CABECERA_CSV = ["fecha_hora", "atencion_pct", "analisis", "ruido", "nivel", "tipo"]
