# -*- coding: utf-8 -*-
"""Simulador del Arduino para pruebas con puerto serie virtual (sin hardware).

Reproduce el lado Arduino del protocolo descrito en AGENTS.md:
  - Envía `LISTO` al iniciar.
  - Envía `RUIDO,<0-1023>` cada 1 segundo (valor aleatorio).
  - Al recibir `NIVEL:<n>` imprime el nivel recibido.

Uso típico con socat (Linux/macOS):

    # Crea dos extremos enlazados; el simulador usa ttyA y el indicador ttyB.
    socat -d -d pty,raw,echo=0,link=/tmp/ttyA pty,raw,echo=0,link=/tmp/ttyB

    # Terminal 1: simulador del Arduino
    python raspberry/tests/simulador_arduino.py --puerto /tmp/ttyA

    # Terminal 2: indicador apuntando a config.PUERTO_SERIE = "/tmp/ttyB"
    python raspberry/indicador.py --puerto /tmp/ttyB

En Windows no existe socat nativo; puede usarse WSL, o dos puertos COM
virtuales emparejados (por ejemplo con com0com) e indicar --puerto COMx.
"""

import argparse
import random
import sys
import threading
import time

BAUDIOS_DEFECTO = 9600
PUERTO_DEFECTO = "/tmp/ttyA"
INTERVALO_RUIDO_S = 1.0


# ===========================================================================
# Lógica pura (con pruebas unitarias)
# ===========================================================================
def generar_ruido(rng, minimo=0, maximo=1023):
    """Devuelve un valor entero de ruido dentro del rango [minimo, maximo]."""
    if minimo > maximo:
        minimo, maximo = maximo, minimo
    return rng.randint(int(minimo), int(maximo))


def parsear_nivel(linea):
    """Extrae el nivel de una línea `NIVEL:<n>`.

    Devuelve un entero 0..2, o None si la línea no es un comando de nivel.
    """
    if linea is None:
        return None
    texto = linea.strip()
    if not texto.startswith("NIVEL:"):
        return None
    try:
        nivel = int(texto.split(":", 1)[1])
    except (ValueError, IndexError):
        return None
    if nivel < 0:
        nivel = 0
    elif nivel > 2:
        nivel = 2
    return nivel


def nivel_a_texto(nivel):
    """Texto descriptivo del nivel para la consola del simulador."""
    return {
        0: "normal (LED verde)",
        1: "medio (LED amarillo)",
        2: "bajo (LED rojo + buzzer)",
    }.get(nivel, "desconocido")


def formatear_ruido(valor):
    """Construye la línea `RUIDO,<valor>\\n` del protocolo."""
    return "RUIDO,%d\n" % int(valor)


def abrir_puerto(puerto, baudios):
    """Abre un puerto serie real o una URL de pyserial (p. ej. `loop://`)."""
    import serial  # pyserial (importación diferida)

    if "://" in puerto:
        # Permite pruebas sin hardware, por ejemplo con `loop://`.
        return serial.serial_for_url(puerto, baudios, timeout=0.5)
    return serial.Serial(puerto, baudios, timeout=0.5)


# ===========================================================================
# Hilo lector de comandos de la Raspberry Pi
# ===========================================================================
def leer_comandos(conexion, detener):
    """Lee líneas del puerto y muestra los NIVEL recibidos."""
    while not detener.is_set():
        try:
            crudo = conexion.readline()
        except Exception:
            break
        if not crudo:
            continue

        linea = crudo.decode("utf-8", errors="ignore")
        nivel = parsear_nivel(linea)
        if nivel is not None:
            print("[simulador] NIVEL recibido: %d -> %s" % (nivel, nivel_a_texto(nivel)))
            sys.stdout.flush()


# ===========================================================================
# Bucle principal
# ===========================================================================
def main(argv=None):
    parser = argparse.ArgumentParser(description="Simulador del Arduino por puerto virtual")
    parser.add_argument("--puerto", default=PUERTO_DEFECTO,
                        help="Puerto del simulador (extremo socat, p. ej. /tmp/ttyA)")
    parser.add_argument("--baudios", type=int, default=BAUDIOS_DEFECTO)
    parser.add_argument("--min", type=int, default=0, help="Ruido mínimo")
    parser.add_argument("--max", type=int, default=1023, help="Ruido máximo")
    parser.add_argument("--intervalo", type=float, default=INTERVALO_RUIDO_S,
                        help="Segundos entre mensajes RUIDO")
    parser.add_argument("--semilla", type=int, default=None,
                        help="Semilla del generador aleatorio (opcional)")
    args = parser.parse_args(argv)

    import serial  # pyserial (importación diferida)

    try:
        conexion = abrir_puerto(args.puerto, args.baudios)
    except Exception as error:
        print("[error] No se pudo abrir %s: %s" % (args.puerto, error))
        return 1

    rng = random.Random(args.semilla)
    detener = threading.Event()
    hilo = threading.Thread(target=leer_comandos, args=(conexion, detener), daemon=True)
    hilo.start()

    # El protocolo exige anunciar el arranque con LISTO.
    conexion.write(b"LISTO\n")
    conexion.flush()
    print("[simulador] LISTO enviado por %s" % args.puerto)

    try:
        while True:
            valor = generar_ruido(rng, args.min, args.max)
            conexion.write(formatear_ruido(valor).encode("ascii"))
            conexion.flush()
            print("[simulador] RUIDO,%d" % valor)
            sys.stdout.flush()
            time.sleep(args.intervalo)
    except KeyboardInterrupt:
        print("\n[simulador] Detenido por el usuario.")
    finally:
        detener.set()
        try:
            conexion.close()
        except Exception:
            pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
