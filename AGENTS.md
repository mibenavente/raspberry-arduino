# AGENTS.md — Indicador de atención grupal en el aula

Curso: Arquitectura del Computador (24UC00147), Universidad Continental.
Evaluación final individual.

## Objetivo

Sistema que estima la ORIENTACIÓN del rostro del grupo hacia la cámara (no la
atención cognitiva), calcula un indicador agregado cada 5 minutos y avisa al
docente con LED y buzzer. Un pulsador permite reconocer (silenciar) la alerta.

## Restricciones obligatorias

- Raspberry Pi: Python 3. Arduino Uno: C/C++ (sketch `.ino`).
- Comunicación USB Serial a 9600 baudios, protocolo de texto.
- Privacidad: los fotogramas NUNCA se transmiten. El CSV solo contiene
  `fecha_hora, atencion_pct, analisis, ruido, nivel, tipo`.
- No registrar identidades (usar video de stock o sintético).
- Los niveles de tensión (5 V Arduino / 3.3 V Raspberry) se documentan; el
  enlace USB no requiere divisor. Si se usa UART por GPIO, documentar el
  divisor (1 kΩ + 2 kΩ).
- Si se usan pines GPIO de la Raspberry, usar numeración BCM.
- Código comentado en español. Sin dependencias fuera de `pyserial` y
  `opencv-python-headless`.

## Protocolo serie (9600 baudios, texto, líneas terminadas en `\n`)

Arduino -> Raspberry Pi:
- `RUIDO,<0-1023>` cada 1 s (amplitud pico a pico del micrófono en A0).
- `BOTON:1` al pulsar el botón (antirrebote de 50 ms).
- `LISTO` al iniciar.

Raspberry Pi -> Arduino:
- `NIVEL:<0|1|2>` cada ventana de 5 min.
  - 0 = normal / LED verde
  - 1 = medio / LED amarillo
  - 2 = bajo / LED rojo + buzzer hasta reconocer (pulsador)

## Estructura de carpetas

```
indicador-atencion/
├── AGENTS.md
├── README.md
├── arduino/atencion/atencion.ino
├── raspberry/
│   ├── indicador.py
│   ├── config.py
│   ├── requirements.txt
│   └── tests/
│       ├── test_logica.py
│       └── simulador_arduino.py
├── docs/
│   ├── consentimiento.md
│   ├── limitaciones.md
│   └── diagramas.md
└── simulacion/
    ├── tinkercad.md
    └── velxio.md
```

## Reglas de trabajo para el agente

1. Trabaja por fases.
2. Antes de escribir código, muestra el plan de la fase en 5 líneas máximo.
3. No cambies el protocolo serie sin avisar.
4. Cada función de procesamiento debe tener prueba unitaria.
5. No inventes resultados de simulación: si no pudiste ejecutar algo, dilo.
6. Compila el sketch con
   `arduino-cli compile --fqbn arduino:avr:uno arduino/atencion`
   antes de dar la fase por terminada.
7. Ejecuta `python3 -m pytest raspberry/tests` (o `unittest`) antes de dar por
   terminada la fase Python.

## Privacidad y ética

El sistema no identifica personas ni transmite imágenes. Solo se publica un
porcentaje agregado por ventana de tiempo. Ver `docs/consentimiento.md` y
`docs/limitaciones.md`.
