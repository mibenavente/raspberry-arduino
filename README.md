# Indicador de atención grupal en el aula

Curso: **Arquitectura del Computador (24UC00147)** — Universidad Continental.
Evaluación final individual.

Sistema que estima la **orientación del rostro del grupo hacia la cámara** (no
la atención cognitiva), calcula un indicador agregado cada **5 minutos** y avisa
al docente con **LED + buzzer**. Un pulsador permite **reconocer** la alerta.

- **Raspberry Pi (Python 3):** visión con OpenCV, agregación, CSV y enlace serie.
- **Arduino Uno (C/C++):** micrófono, LEDs, buzzer y pulsador.
- **Enlace:** USB Serial, texto, 9600 baudios.
- **Privacidad:** los fotogramas nunca se transmiten ni se guardan. El CSV solo
  contiene datos agregados: `fecha_hora, atencion_pct, analisis, ruido, nivel, tipo`.

## Estructura

```
indicador-atencion/
├── arduino/atencion/atencion.ino   # Sketch del Arduino Uno
├── raspberry/
│   ├── config.py                   # Constantes (puerto, umbrales, ventana)
│   ├── indicador.py                # Visión, agregación, CSV y serie
│   ├── requirements.txt
│   └── tests/
│       ├── test_logica.py          # Pruebas unitarias
│       └── simulador_arduino.py    # Arduino emulado por puerto virtual
├── docs/                           # Consentimiento, limitaciones, diagramas
└── simulacion/                     # Tinkercad y prueba del puente serial
```

## Requisitos

- Python 3 (probado con 3.14) y las dependencias permitidas:

  ```bash
  pip install -r raspberry/requirements.txt
  ```

  Solo `pyserial` y `opencv-python-headless` (se fija `< 5` porque OpenCV 5
  eliminó la API clásica `CascadeClassifier`).

- [Opcional] `arduino-cli` con el core `arduino:avr` para compilar el sketch.

## Uso

### 1) Arduino

Compilar y subir:

```bash
arduino-cli compile --fqbn arduino:avr:uno arduino/atencion
arduino-cli upload  --fqbn arduino:avr:uno -p /dev/ttyACM0 arduino/atencion
```

Conexiones en `simulacion/tinkercad.md`. Al arrancar envía `LISTO`.

### 2) Raspberry Pi

Editar `raspberry/config.py`:

| Constante            | Significado                                        |
|----------------------|----------------------------------------------------|
| `PUERTO_SERIE`       | Puerto del Arduino o extremo virtual (`/tmp/ttyB`) |
| `RUTA_VIDEO`         | `0` cámara, o ruta de video (`"video.mp4"`)        |
| `VENTANA_SEGUNDOS`   | Duración de la ventana (300 s = 5 min)             |
| `UMBRAL_NIVEL_0/1`   | Umbrales de nivel en porcentaje                    |
| `INTERVALO_MUESTREO_S` | Descarte de fotogramas (analiza 1 cada N s)      |

Ejecutar (también admite `--video`, `--puerto`, `--csv`, `--ventana`):

```bash
python raspberry/indicador.py
```

Cada ventana añade una fila al CSV `datos_atencion.csv` y envía `NIVEL:<n>`.

## Protocolo serie (9600 baudios, texto, `\n`)

| Dirección          | Mensaje              | Significado                              |
|--------------------|----------------------|------------------------------------------|
| Arduino → Raspberry | `LISTO`             | Arranque                                 |
| Arduino → Raspberry | `RUIDO,<0-1023>`    | Amplitud pico a pico cada 1 s            |
| Arduino → Raspberry | `BOTON:1`           | Pulsador (antirrebote 50 ms)             |
| Raspberry → Arduino | `NIVEL:<0\|1\|2>`   | Nivel calculado cada ventana             |

Niveles: **0** normal (verde), **1** medio (amarillo), **2** bajo (rojo +
buzzer hasta que se pulse el botón).

## Prueba con puerto virtual (sin hardware)

En Linux/macOS se pueden emparejar dos extremos con `socat`:

```bash
socat -d -d pty,raw,echo=0,link=/tmp/ttyA pty,raw,echo=0,link=/tmp/ttyB
```

Esto crea `/tmp/ttyA` (simulador del Arduino) y `/tmp/ttyB` (lado Raspberry).

1. **Apuntar el indicador a `/tmp/ttyB`** en `raspberry/config.py`:

   ```python
   PUERTO_SERIE = "/tmp/ttyB"
   ```

   (o bien ejecutar `python raspberry/indicador.py --puerto /tmp/ttyB`).

2. **Terminal 1 — simulador del Arduino:**

   ```bash
   python raspberry/tests/simulador_arduino.py --puerto /tmp/ttyA
   ```

3. **Terminal 2 — Raspberry Pi:**

   ```bash
   python raspberry/indicador.py --video 0 --puerto /tmp/ttyB
   ```

El simulador envía `LISTO` y `RUIDO,<valor>` cada segundo; al recibir
`NIVEL:<n>` imprime, por ejemplo:

```
[simulador] NIVEL recibido: 2 -> bajo (LED rojo + buzzer)
```

> En **Windows** no hay `socat` nativo. Alternativas: usar WSL con `socat`, o
> dos puertos COM virtuales emparejados (p. ej. `com0com`) e indicar
> `--puerto COMx`. Para una verificación sin puertos, el simulador también
> acepta la URL `loop://` de pyserial.

## Pruebas

```bash
python -m unittest discover -s raspberry/tests -p "test_*.py" -v
# o bien
python -m pytest raspberry/tests
```

## Estado de verificación

Resultados reales de esta entrega (Windows, Python 3.14):

- **Sketch Arduino:** compila con `arduino-cli` (arduino:avr 1.8.8).
  Uso de flash 3640 bytes (11 %), RAM global 259 bytes (12 %). Sin errores.
- **Pruebas unitarias:** `Ran 28 tests ... OK`.
- **Simulador:** arranca con `--puerto loop://` y emite `LISTO` + `RUIDO` cada
  segundo (verificado, ver `simulacion/velxio.md`).
- **Pipeline de visión:** ejecutado con un **video sintético** (rectángulos,
  sin rostros reales). Generó `datos_atencion.csv` con cabecera correcta. Como
  el video no contiene rostros, `atencion_pct` resultó `0.0` (nivel 2), lo cual
  es el comportamiento esperado.
- **Prueba socat extremo a extremo:** **no ejecutada en Windows** (no hay
  `socat` ni puertos COM virtuales instalados). Queda como paso a validar en
  Linux/WSL siguiendo esta sección.

## Privacidad y ética

Ver `docs/consentimiento.md` y `docs/limitaciones.md`. El sistema no identifica
personas, no guarda fotogramas y solo publica un porcentaje agregado por
ventana.
