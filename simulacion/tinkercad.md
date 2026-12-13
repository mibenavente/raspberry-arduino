# Simulación en Tinkercad — conexiones

Circuito del Arduino Uno. Todos los componentes comparten GND con la placa.

## Tabla de conexiones

| Componente            | Pin del componente | Pin Arduino | Nota                                              |
|-----------------------|--------------------|-------------|---------------------------------------------------|
| Micrófono (módulo)    | VCC                | 5V          | Módulo con salida analógica                       |
| Micrófono (módulo)    | GND                | GND         |                                                   |
| Micrófono (módulo)    | OUT / AO           | A0          | Amplitud pico a pico leída en `medirRuido()`      |
| Pulsador              | Terminal 1         | D2          | `INPUT_PULLUP`: no requiere resistencia externa   |
| Pulsador              | Terminal 2         | GND         | Activo en bajo (LOW = pulsado)                    |
| LED verde             | Ánodo              | D5          | Nivel 0 (normal). Cátodo -> GND                   |
| LED amarillo          | Ánodo              | D6          | Nivel 1 (medio). Cátodo -> GND                    |
| LED rojo              | Ánodo              | D7          | Nivel 2 (bajo). Cátodo -> GND                     |
| Buzzer (piezo)        | Terminal +         | D8          | Se activa con `tone(D8, 1000)`                    |
| Buzzer (piezo)        | Terminal -         | GND         |                                                   |

> En un montaje real, cada LED debe llevar su resistencia limitadora
> (≈220 Ω) entre el ánodo y el pin digital. En Tinkercad se puede omitir para
> la simulación, pero es obligatoria en hardware físico.

## Pines usados

| Pin | Uso                       |
|-----|---------------------------|
| A0  | Micrófono (analógico)     |
| D2  | Pulsador (Pull-up)        |
| D5  | LED verde                 |
| D6  | LED amarillo              |
| D7  | LED rojo                  |
| D8  | Buzzer                    |
| USB | Enlace serie a 9600 baudios con la Raspberry Pi |

## Cómo probar en Tinkercad

1. Crear un proyecto **Circuits > Arduino Uno**.
2. Montar los componentes según la tabla.
3. Pegar el contenido de `arduino/atencion/atencion.ino`.
4. Iniciar la simulación: debe enviarse `LISTO` y, cada segundo, `RUIDO,<valor>`.
5. Abrir el **Monitor Serie** a 9600 baudios y escribir `NIVEL:2` + Enter:
   debe encenderse el LED rojo y sonar el buzzer.
6. Pulsar el botón: el Arduino envía `BOTON:1` y el buzzer se detiene.

> Nota: Tinkercad no conecta el monitor serie con una Raspberry Pi real; solo
> permite verificar el comportamiento del sketch y del protocolo.
