# -*- coding: utf-8 -*-
"""Indicador de atención grupal — lado Raspberry Pi.

Responsabilidades:
- Estimar la ORIENTACIÓN del rostro del grupo hacia la cámara (no la atención
  cognitiva), usando la cascada frontal/perfil de OpenCV.
- Descartar fotogramas y agregar las muestras en ventanas de 5 minutos.
- Calcular el nivel (0/1/2), escribir el CSV agregado y avisar al Arduino.
- Leer del Arduino los mensajes RUIDO, BOTON y LISTO.

Privacidad: los fotogramas NUNCA se transmiten ni se almacenan. Solo se publica
un porcentaje agregado por ventana.

Las funciones puras (`nivel_de`, `calcular_atencion`, `parsear_linea_arduino`)
no importan OpenCV, de modo que las pruebas unitarias se ejecutan sin video.
"""

import argparse
import csv
import os
import threading
import time
from datetime import datetime

import config


# ===========================================================================
# Lógica pura (con pruebas unitarias en raspberry/tests/test_logica.py)
# ===========================================================================
def nivel_de(atencion_pct):
    """Convierte el porcentaje de orientación en un nivel 0, 1 o 2.

    0 = normal (verde), 1 = medio (amarillo), 2 = bajo (rojo + buzzer).
    Los umbrales se toman de `config`.
    """
    if atencion_pct >= config.UMBRAL_NIVEL_0:
        return 0
    if atencion_pct >= config.UMBRAL_NIVEL_1:
        return 1
    return 2


def calcular_atencion(fracciones):
    """Porcentaje medio de orientación a partir de muestras en el rango [0, 1].

    Cada muestra representa la fracción de rostros orientados hacia la cámara
    en un fotograma analizado (0 = ninguno, 1 = todos). Devuelve el promedio en
    porcentaje con un decimal. Si no hay muestras devuelve 0.0.
    """
    if not fracciones:
        return 0.0

    total = 0.0
    for valor in fracciones:
        v = float(valor)
        if v < 0.0:
            v = 0.0
        elif v > 1.0:
            v = 1.0
        total += v

    return round(100.0 * total / len(fracciones), 1)


def parsear_linea_arduino(linea):
    """Interpreta una línea del protocolo Arduino -> Raspberry Pi.

    Devuelve una tupla (tipo, valor):
      ("LISTO", None) | ("RUIDO", 0-1023) | ("BOTON", 1) | ("DESCONOCIDO", None)
    """
    if linea is None:
        return ("DESCONOCIDO", None)

    texto = linea.strip()
    if texto == "LISTO":
        return ("LISTO", None)

    if texto.startswith("RUIDO,"):
        try:
            valor = int(texto.split(",", 1)[1])
        except (ValueError, IndexError):
            return ("DESCONOCIDO", None)
        if valor < 0:
            valor = 0
        elif valor > 1023:
            valor = 1023
        return ("RUIDO", valor)

    if texto == "BOTON:1":
        return ("BOTON", 1)

    return ("DESCONOCIDO", None)


# ===========================================================================
# Estado compartido de la comunicación serie
# ===========================================================================
class EstadoSerie:
    """Guarda el último RUIDO, si llegó LISTO y el contador de pulsaciones."""

    def __init__(self):
        self._lock = threading.Lock()
        self.ruido = 0
        self.listo = False
        self.pulsaciones = 0

    def actualizar(self, tipo, valor):
        with self._lock:
            if tipo == "RUIDO" and valor is not None:
                self.ruido = int(valor)
            elif tipo == "LISTO":
                self.listo = True
            elif tipo == "BOTON":
                self.pulsaciones += 1

    def instantanea(self):
        with self._lock:
            return self.ruido, self.listo, self.pulsaciones


def leer_serie(conexion, estado, detener):
    """Hilo lector: procesa líneas del Arduino mientras `detener` esté inactivo."""
    while not detener.is_set():
        try:
            crudo = conexion.readline()
        except Exception:
            break
        if not crudo:
            continue
        linea = crudo.decode("utf-8", errors="ignore")
        tipo, valor = parsear_linea_arduino(linea)
        if tipo != "DESCONOCIDO":
            estado.actualizar(tipo, valor)


# ===========================================================================
# Visión (OpenCV se importa aquí para no exigirlo en las pruebas)
# ===========================================================================
def cargar_detector():
    """Crea los detectores de rostro frontal y de perfil de OpenCV."""
    import cv2  # importación diferida: las pruebas puras no necesitan cv2

    base = cv2.data.haarcascades
    frontal = cv2.CascadeClassifier(os.path.join(base, config.CASCADA_ROSTRO))
    perfil = cv2.CascadeClassifier(os.path.join(base, config.CASCADA_PERFIL))

    if frontal.empty():
        raise RuntimeError("No se pudo cargar la cascada frontal de OpenCV")
    return frontal, perfil


def analizar_fotograma(detectores, fotograma):
    """Detecta rostros frontales (orientados) y de perfil (no orientados).

    Devuelve (frontales, perfiles, fraccion_orientados).
    La fracción es 0.0 si no se detecta ningún rostro.
    """
    import cv2  # importación diferida

    frontal, perfil = detectores

    gris = cv2.cvtColor(fotograma, cv2.COLOR_BGR2GRAY)
    gris = cv2.equalizeHist(gris)  # mejora el contraste para la cascada

    comunes = dict(
        scaleFactor=config.ESCALA_CASCADA,
        minNeighbors=config.VECINOS_MINIMOS,
        minSize=config.TAMANO_MINIMO_ROSTRO,
    )

    caras_frontales = frontal.detectMultiScale(gris, **comunes)
    caras_perfil = perfil.detectMultiScale(gris, **comunes)

    n_frontales = len(caras_frontales)
    n_perfiles = len(caras_perfil)
    total = n_frontales + n_perfiles

    if total == 0:
        return 0, 0, 0.0

    return n_frontales, n_perfiles, n_frontales / float(total)


def redimensionar(fotograma):
    """Reescala el fotograma al tamaño de proceso configurado."""
    import cv2  # importación diferida

    return cv2.resize(fotograma, (config.ANCHO_PROCESO, config.ALTO_PROCESO))


# ===========================================================================
# Salida: CSV agregado y envío de nivel
# ===========================================================================
def escribir_csv(ruta, fila):
    """Añade una fila al CSV, creando la cabecera si el archivo no existe."""
    existe = os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        if not existe or os.path.getsize(ruta) == 0:
            escritor.writerow(config.CABECERA_CSV)
        escritor.writerow(fila)


def enviar_nivel(conexion, nivel):
    """Envía `NIVEL:<n>` al Arduino. Silencioso si no hay conexión."""
    if conexion is None:
        return False
    try:
        conexion.write(("NIVEL:%d\n" % nivel).encode("ascii"))
        conexion.flush()
        return True
    except Exception:
        return False


def abrir_serie(puerto, baudios):
    """Abre el puerto serie o una URL de pyserial (p. ej. `loop://`).

    Devuelve None si no está disponible.
    """
    try:
        import serial  # pyserial

        if "://" in puerto:
            # Pruebas sin hardware: `loop://` reenvía lo escrito a la lectura.
            return serial.serial_for_url(puerto, baudios, timeout=1)
        return serial.Serial(puerto, baudios, timeout=1)
    except Exception as error:
        print("[aviso] No se pudo abrir el puerto serie %s: %s" % (puerto, error))
        return None


def cerrar_ventana(estado, muestras, acumulados, conexion, ruta_csv):
    """Cierra una ventana: calcula atención/nivel, escribe CSV y avisa."""
    atencion = calcular_atencion(muestras)
    nivel = nivel_de(atencion)
    ruido, _listo, _pulsaciones = estado.instantanea()

    frontales, perfiles, n_muestras = acumulados
    analisis = "muestras=%d;frontales=%d;perfiles=%d" % (
        n_muestras,
        frontales,
        perfiles,
    )
    tipo = "alerta" if nivel == 2 else "periodica"
    fecha_hora = datetime.now().isoformat(timespec="seconds")

    escribir_csv(ruta_csv, [fecha_hora, atencion, analisis, ruido, nivel, tipo])
    enviar_nivel(conexion, nivel)

    print(
        "[ventana] atencion=%.1f%% nivel=%d ruido=%d (%s)"
        % (atencion, nivel, ruido, analisis)
    )
    return atencion, nivel


# ===========================================================================
# Bucle principal
# ===========================================================================
def main(argv=None):
    parser = argparse.ArgumentParser(description="Indicador de atención grupal")
    parser.add_argument("--video", default=config.RUTA_VIDEO,
                        help="Índice de cámara o ruta de video")
    parser.add_argument("--puerto", default=config.PUERTO_SERIE,
                        help="Puerto serie (real o virtual socat)")
    parser.add_argument("--csv", default=config.RUTA_CSV,
                        help="Ruta del CSV de salida")
    parser.add_argument("--ventana", type=float, default=config.VENTANA_SEGUNDOS,
                        help="Duración de la ventana en segundos")
    args = parser.parse_args(argv)

    import cv2  # importación diferida

    detectores = cargar_detector()

    estado = EstadoSerie()
    conexion = abrir_serie(args.puerto, config.BAUDIOS)
    detener = threading.Event()
    if conexion is not None:
        hilo = threading.Thread(
            target=leer_serie, args=(conexion, estado, detener), daemon=True
        )
        hilo.start()

    # Permite tanto un índice de cámara ("0") como una ruta de video.
    fuente = args.video
    if isinstance(fuente, str) and fuente.isdigit():
        fuente = int(fuente)

    captura = cv2.VideoCapture(fuente)
    if not captura.isOpened():
        print("[error] No se pudo abrir la fuente de video: %s" % (fuente,))
        detener.set()
        if conexion is not None:
            conexion.close()
        return 1

    fps = captura.get(cv2.CAP_PROP_FPS) or 25.0
    es_archivo = isinstance(fuente, str)
    n_frame = 0

    def reloj():
        # Video de archivo: tiempo del propio video, independiente de la velocidad de CPU.
        # Cámara: reloj de pared.
        return n_frame / fps if es_archivo else time.time()

    muestras = []
    acumulados = [0, 0, 0]  # frontales, perfiles, n_muestras
    inicio_ventana = reloj()
    ultimo_muestreo = -config.INTERVALO_MUESTREO_S  # analiza el primer fotograma

    print("[info] Procesando video. Ventana = %.0f s." % args.ventana)
    try:
        while True:
            ok, fotograma = captura.read()
            if not ok:
                break
            n_frame += 1
            ahora = reloj()

            # Descarte de fotogramas: analiza uno cada INTERVALO_MUESTREO_S.
            if ahora - ultimo_muestreo >= config.INTERVALO_MUESTREO_S:
                ultimo_muestreo = ahora
                fotograma = redimensionar(fotograma)
                frontales, perfiles, fraccion = analizar_fotograma(
                    detectores, fotograma
                )
                muestras.append(fraccion)
                acumulados[0] += frontales
                acumulados[1] += perfiles
                acumulados[2] += 1

            # Fin de ventana: se publica el indicador agregado.
            if ahora - inicio_ventana >= args.ventana:
                cerrar_ventana(
                    estado, muestras, tuple(acumulados), conexion, args.csv
                )
                muestras = []
                acumulados = [0, 0, 0]
                inicio_ventana = ahora
    except KeyboardInterrupt:
        print("\n[info] Interrumpido por el usuario.")

    # Cierre: se publica la ventana parcial si alcanzó a tener muestras.
    if muestras:
        cerrar_ventana(estado, muestras, tuple(acumulados), conexion, args.csv)

    detener.set()
    captura.release()
    if conexion is not None:
        conexion.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
