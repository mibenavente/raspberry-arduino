/*
 * atencion.ino — Indicador de atención grupal (lado Arduino Uno)
 *
 * Curso: Arquitectura del Computador (24UC00147)
 *
 * Funciones:
 *   - Lee el micrófono en A0 y publica su amplitud pico a pico cada 1 s.
 *   - Lee un pulsador en D2 (INPUT_PULLUP) con antirrebote de 50 ms.
 *   - Controla LEDs verde/amarillo/rojo en D5/D6/D7 y un buzzer en D8.
 *   - Implementa el protocolo de texto a 9600 baudios definido en AGENTS.md.
 *
 * Protocolo (9600 baudios, líneas terminadas en '\n'):
 *   Arduino -> Raspberry Pi:  LISTO | RUIDO,<0-1023> | BOTON:1
 *   Raspberry Pi -> Arduino:  NIVEL:<0|1|2>
 */

// ---------------------------------------------------------------------------
// Pines
// ---------------------------------------------------------------------------
const uint8_t PIN_RUIDO       = A0;  // Micrófono (entrada analógica)
const uint8_t PIN_BOTON       = 2;   // Pulsador a GND, con resistencia pull-up interna
const uint8_t PIN_LED_VERDE   = 5;   // Nivel 0 (normal)
const uint8_t PIN_LED_AMARILLO = 6;  // Nivel 1 (medio)
const uint8_t PIN_LED_ROJO    = 7;   // Nivel 2 (bajo)
const uint8_t PIN_BUZZER      = 8;   // Buzzer / zumbador

// ---------------------------------------------------------------------------
// Constantes de tiempo
// ---------------------------------------------------------------------------
const unsigned long INTERVALO_RUIDO_MS = 1000;  // Envío de RUIDO cada 1 s
const unsigned long VENTANA_RUIDO_MS   = 50;    // Muestreo pico a pico de 50 ms
const unsigned long ANTIRREBOTE_MS      = 50;    // Antirrebote del pulsador
const unsigned int  FRECUENCIA_BUZZER   = 1000;  // Hz del tono del buzzer

// ---------------------------------------------------------------------------
// Estado global
// ---------------------------------------------------------------------------
unsigned long t_ultimo_ruido = 0;   // Marca de tiempo del último envío de RUIDO

int  nivel_actual   = 0;            // Último nivel aplicado (0, 1 o 2)
bool buzzer_activo  = false;        // Indica si la alerta sonora está activa

// Antirrebote del pulsador
int          lectura_anterior = HIGH;  // Última lectura cruda del pin
int          estado_estable    = HIGH; // Estado ya filtrado (sin rebote)
unsigned long t_cambio         = 0;    // Instante del último cambio de lectura

// Búfer de recepción serie
const uint8_t MAX_LINEA = 32;
char    buffer_serie[MAX_LINEA];
uint8_t indice_buffer = 0;

// ---------------------------------------------------------------------------
// Configuración
// ---------------------------------------------------------------------------
void setup() {
  pinMode(PIN_BOTON, INPUT_PULLUP);
  pinMode(PIN_LED_VERDE, OUTPUT);
  pinMode(PIN_LED_AMARILLO, OUTPUT);
  pinMode(PIN_LED_ROJO, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  Serial.begin(9600);

  // Estado inicial: nivel normal, buzzer apagado.
  aplicarNivel(0);

  // El protocolo exige anunciar el arranque con LISTO.
  Serial.println(F("LISTO"));

  t_ultimo_ruido = millis();
}

// ---------------------------------------------------------------------------
// Bucle principal
// ---------------------------------------------------------------------------
void loop() {
  leerBoton();
  leerSerie();

  // Publica la amplitud pico a pico del micrófono cada 1 s.
  if (millis() - t_ultimo_ruido >= INTERVALO_RUIDO_MS) {
    int ruido = medirRuido();
    Serial.print(F("RUIDO,"));
    Serial.println(ruido);
    t_ultimo_ruido = millis();
  }
}

// ---------------------------------------------------------------------------
// Medición del ruido
// ---------------------------------------------------------------------------
// Captura el valor mínimo y máximo de A0 durante VENTANA_RUIDO_MS y devuelve
// la diferencia (amplitud pico a pico) acotada al rango 0-1023.
int medirRuido() {
  int minimo = 1023;
  int maximo = 0;
  unsigned long inicio = millis();

  while (millis() - inicio < VENTANA_RUIDO_MS) {
    int valor = analogRead(PIN_RUIDO);
    if (valor < minimo) minimo = valor;
    if (valor > maximo) maximo = valor;
  }

  int pico_a_pico = maximo - minimo;
  if (pico_a_pico < 0)    pico_a_pico = 0;
  if (pico_a_pico > 1023) pico_a_pico = 1023;
  return pico_a_pico;
}

// ---------------------------------------------------------------------------
// Lectura del pulsador con antirrebote
// ---------------------------------------------------------------------------
void leerBoton() {
  int lectura = digitalRead(PIN_BOTON);

  // Si cambió la lectura cruda, reinicia el temporizador de rebote.
  if (lectura != lectura_anterior) {
    t_cambio = millis();
    lectura_anterior = lectura;
  }

  // Solo acepta el cambio si se mantuvo estable al menos ANTIRREBOTE_MS.
  if ((millis() - t_cambio) >= ANTIRREBOTE_MS && lectura != estado_estable) {
    estado_estable = lectura;

    // Con INPUT_PULLUP, LOW significa pulsado: flanco de bajada.
    if (estado_estable == LOW) {
      Serial.println(F("BOTON:1"));

      // El pulsador reconoce la alerta: detiene el buzzer del nivel 2.
      if (buzzer_activo) {
        controlarBuzzer(false);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Recepción serie (comandos NIVEL:<n>)
// ---------------------------------------------------------------------------
void leerSerie() {
  while (Serial.available() > 0) {
    char c = Serial.read();

    if (c == '\n') {
      buffer_serie[indice_buffer] = '\0';
      procesarLinea(buffer_serie);
      indice_buffer = 0;
    } else if (c != '\r') {
      if (indice_buffer < MAX_LINEA - 1) {
        buffer_serie[indice_buffer++] = c;
      }
    }
  }
}

void procesarLinea(const char *linea) {
  if (strncmp(linea, "NIVEL:", 6) == 0) {
    int n = atoi(linea + 6);
    if (n < 0) n = 0;
    if (n > 2) n = 2;
    aplicarNivel(n);
  }
}

// ---------------------------------------------------------------------------
// Actuadores
// ---------------------------------------------------------------------------
// Aplica el nivel recibido: enciende el LED correspondiente y, en nivel 2,
// activa el buzzer hasta que el pulsador reconozca la alerta.
void aplicarNivel(int n) {
  digitalWrite(PIN_LED_VERDE, LOW);
  digitalWrite(PIN_LED_AMARILLO, LOW);
  digitalWrite(PIN_LED_ROJO, LOW);

  switch (n) {
    case 0:
      digitalWrite(PIN_LED_VERDE, HIGH);
      controlarBuzzer(false);
      break;
    case 1:
      digitalWrite(PIN_LED_AMARILLO, HIGH);
      controlarBuzzer(false);
      break;
    case 2:
      digitalWrite(PIN_LED_ROJO, HIGH);
      controlarBuzzer(true);
      break;
    default:
      n = 0;
      digitalWrite(PIN_LED_VERDE, HIGH);
      controlarBuzzer(false);
      break;
  }

  nivel_actual = n;
}

// Enciende o apaga el buzzer (tono de 1 kHz) y recuerda su estado.
void controlarBuzzer(bool activo) {
  if (activo) {
    tone(PIN_BUZZER, FRECUENCIA_BUZZER);
  } else {
    noTone(PIN_BUZZER);
    digitalWrite(PIN_BUZZER, LOW);
  }
  buzzer_activo = activo;
}
