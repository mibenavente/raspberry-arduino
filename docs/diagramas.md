# Diagramas de arquitectura y conexiones

## Arquitectura general

```
        +---------------------+          USB Serial (9600 baudios, texto)
        |   Raspberry Pi      |<--------------------------------------------+
        |  (Python 3)         |                                             |
        |                     |                                             |
        |  indicador.py       |   Pi -> Arduino:  NIVEL:<0|1|2>\n           |
        |   - OpenCV vision   |   Arduino -> Pi:  LISTO\n                    |
        |   - agregacion 5min |                   RUIDO,<0-1023>\n          |
        |   - CSV agregado    |                   BOTON:1\n                  |
        |   - puerto serie    |                                             |
        +---------------------+                                             |
                    |                                                       |
          (solo porcentaje agregado,                                         |
           nunca fotogramas)                                                |
                    v                                                       |
             datos_atencion.csv                                    +--------+---------+
             fecha_hora, atencion_pct,                             |   Arduino Uno    |
             analisis, ruido, nivel, tipo                          |   (C/C++)        |
                                                                   |                  |
                                                                   |  A0  <- micro    |
                                                                   |  D2  <- boton    |
                                                                   |  D5  -> LED verde|
                                                                   |  D6  -> LED amarr|
                                                                   |  D7  -> LED rojo |
                                                                   |  D8  -> buzzer   |
                                                                   +------------------+
```

## Flujo de una ventana (5 minutos)

```
fotogramas de camara/video
        |
        |  descarte: 1 de cada INTERVALO_MUESTREO_S
        v
deteccion frontal (orientado) + perfil (no orientado)
        |
        |  fraccion = frontales / (frontales + perfiles)
        v
promedio de muestras de la ventana  ->  atencion_pct
        |
        |  nivel_de(atencion_pct)
        v
nivel 0/1/2  ---->  CSV (fila agregada)  +  NIVEL:<n> al Arduino
                                             |
                                             v
                                    verde / amarillo / rojo + buzzer
                                    (nivel 2 hasta pulsar BOTON)
```

## Conexiones del Arduino

| Señal            | Pin Arduino | Destino                         |
|------------------|-------------|---------------------------------|
| Micrófono OUT    | A0          | Salida analógica del módulo     |
| Pulsador         | D2          | A GND (INPUT_PULLUP)            |
| LED verde        | D5          | Ánodo (+ resistencia 220 Ω)     |
| LED amarillo     | D6          | Ánodo (+ resistencia 220 Ω)     |
| LED rojo         | D7          | Ánodo (+ resistencia 220 Ω)     |
| Buzzer           | D8          | Terminal positivo               |
| Alimentación     | 5V / GND    | Módulos y LEDs                  |

## Niveles de tensión

- Arduino Uno: lógica **5 V**. Raspberry Pi: lógica **3.3 V**.
- El enlace es **USB**, que ya aísla y adapta los niveles: **no requiere
  divisor de tensión**.
- Si en el futuro se usara **UART por GPIO** (TX Arduino 5 V → RX Raspberry
  3.3 V), sería obligatorio un **divisor resistivo 1 kΩ + 2 kΩ**.
- Los pines GPIO de la Raspberry, si se usaran, se referencian en **numeración
  BCM** (p. ej. BCM14 = TXD, BCM15 = RXD). En este proyecto el enlace es USB,
  por lo que no se ocupa ningún GPIO para la comunicación.

## Diagrama de estados del Arduino

```
                 NIVEL:0                 NIVEL:1
   [ VERDE ] <------------ [ cualquier ] -----------> [ AMARILLO ]
       ^                        |                          |
       |                        | NIVEL:2                  | NIVEL:0
       |                        v                          |
       |                   [ ROJO + BUZZER ] <------------+
       |                        |
       +------------------------+
              BOTON:1 (reconocer: apaga buzzer, mantiene LED rojo)
```
