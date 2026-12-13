# Prueba del puente serial (sin hardware)

Objetivo: validar el intercambio de mensajes entre el **simulador del Arduino**
y `indicador.py` usando un **puerto serie virtual** emparejado.

## Opción A — Linux / macOS / WSL con `socat`

```bash
# Crea dos extremos enlazados y estables:
socat -d -d pty,raw,echo=0,link=/tmp/ttyA pty,raw,echo=0,link=/tmp/ttyB
```

- `/tmp/ttyA` → lo abre el simulador del Arduino.
- `/tmp/ttyB` → lo abre la Raspberry Pi (`indicador.py`).

### Pasos

1. Terminal 1: crear el puente con `socat` (comando anterior). Dejar abierto.
2. Terminal 2: simulador del Arduino.

   ```bash
   python raspberry/tests/simulador_arduino.py --puerto /tmp/ttyA
   ```

3. Terminal 3: Raspberry Pi, apuntando al otro extremo.

   ```bash
   python raspberry/indicador.py --puerto /tmp/ttyB --video 0 --ventana 300
   ```

   (o fijar `PUERTO_SERIE = "/tmp/ttyB"` en `raspberry/config.py`)

### Resultado esperado

- El simulador imprime `[simulador] LISTO enviado ...` y un `RUIDO,<valor>`
  cada segundo.
- Al cerrarse una ventana, la Raspberry envía `NIVEL:<n>` y el simulador
  imprime:

  ```
  [simulador] NIVEL recibido: 2 -> bajo (LED rojo + buzzer)
  ```

- Se crea/actualiza `datos_atencion.csv` con la cabecera
  `fecha_hora,atencion_pct,analisis,ruido,nivel,tipo`.

> Para ver resultados rápido se puede usar una ventana corta, por ejemplo
> `--ventana 10`, en lugar de 300 s.

## Opción B — Windows con `com0com`

1. Instalar [com0com](https://sourceforge.net/projects/com0com/) y crear un par
   `COM5 <-> COM6`.
2. Simulador: `python raspberry/tests\simulador_arduino.py --puerto COM5`
3. Indicador: `python raspberry\indicador.py --puerto COM6 --ventana 10`

## Opción C — Autoprueba sin puertos (`loop://`)

`pyserial` incluye la URL `loop://`, que reenvía lo escrito a la lectura. Sirve
para comprobar que el simulador emite los mensajes correctos:

```bash
python raspberry/tests/simulador_arduino.py --puerto loop:// --intervalo 0.3
```

Salida verificada en esta entrega:

```
[simulador] LISTO enviado por loop://
[simulador] RUIDO,275
[simulador] RUIDO,129
[simulador] RUIDO,522
...
```

> Nota de honestidad: en el entorno Windows de esta entrega **no se ejecutó el
> puente `socat` extremo a extremo** (no está instalado). Las opciones A y B
> quedan documentadas para validarse en Linux/WSL con hardware o drivers
> virtuales. La Opción C sí se ejecutó y pasó.
