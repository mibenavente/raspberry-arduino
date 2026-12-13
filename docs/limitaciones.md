# Limitaciones del sistema

## Sobre lo que se mide

- **Orientación ≠ atención.** Que un rostro mire hacia la cámara no garantiza
  que la persona esté prestando atención cognitiva. El sistema solo estima la
  orientación física del rostro del grupo.
- El resultado es un **indicador agregado** por ventana de 5 minutos; no evalúa
  a personas concretas.

## Sobre la detección

- Se usa la **cascada frontal de OpenCV** (`haarcascade_frontalface_default`)
  como aproximación de "rostro orientado hacia la cámara". La cascada de
  **perfil** (`haarcascade_profileface`) aproxima los rostros que no miran de
  frente. La relación frontal/(frontal+perfil) es una **estimación gruesa**.
- La detección de perfil es menos fiable que la frontal, por lo que el
  porcentaje puede sesgarse cuando hay muchas caras giradas.
- Es sensible a las condiciones reales de un aula:
  - iluminación insuficiente o contraluz,
  - oclusiones (mascarillas, manos, cabello, objetos),
  - ángulos extremos, personas muy lejos o muy cerca,
  - resoluciones y calidades de cámara bajas.
- Si no se detecta ningún rostro, la fracción de orientación se define como
  `0.0` (no hay evidencia de orientación). Una aula vacía también daría 0.
- El **descarte de fotogramas** (analizar 1 cada `INTERVALO_MUESTREO_S` segundos)
  ahorra CPU, pero puede perder cambios rápidos de orientación.

## Sobre el indicador y los niveles

- Los umbrales (`UMBRAL_NIVEL_0 = 70 %`, `UMBRAL_NIVEL_1 = 40 %`) son valores
  de partida que deben **calibrarse** según el aula, la cámara y la actividad.
- El **ruido** (amplitud pico a pico del micrófono) se registra en el CSV, pero
  **no** modifica el nivel; el nivel depende solo de la orientación.
- El buzzer del nivel 2 suena hasta que se pulsa el botón (reconocimiento).

## Sobre el hardware y la comunicación

- Enlace **USB Serial** a 9600 baudios: no requiere divisor de tensión. Si se
  usara UART por GPIO (no es el caso), haría falta un divisor 1 kΩ + 2 kΩ entre
  el TX de 5 V del Arduino y el RX de 3.3 V de la Raspberry.
- La lectura del micrófono toma una ventana de 50 ms bloqueante cada 1 s; el
  pulsador tiene antirrebote de 50 ms.
- La prueba **socat extremo a extremo no se ejecutó** en el entorno Windows de
  esta entrega (sin `socat`); ver `simulacion/velxio.md`.

## Sobre la privacidad

- No hay reconocimiento de identidad ni almacenamiento de imágenes. Solo se
  publica un porcentaje agregado por ventana.

## Mejoras posibles

- Calibrar umbrales con datos reales del aula.
- Añadir un detector de landmarks (fuera de las dependencias permitidas) para
  estimar el ángulo de la cabeza con mayor precisión.
- Suavizar el indicador con varias ventanas para evitar falsas alarmas.
