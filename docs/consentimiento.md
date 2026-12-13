# Consentimiento informado y privacidad

## Qué mide el sistema

El sistema estima la **orientación del rostro del grupo hacia la cámara**. No
mide atención cognitiva, comprensión ni interés. Es un indicador aproximado y
agregado, pensado solo como apoyo al docente.

## Qué datos se recogen

- **Fotogramas de video:** se procesan en memoria y **nunca se transmiten ni se
  almacenan**. No salen de la Raspberry Pi.
- **CSV agregado:** únicamente contiene
  `fecha_hora, atencion_pct, analisis, ruido, nivel, tipo`.
- **No se registran identidades:** no hay reconocimiento facial, ni nombres, ni
  fotografías. El video debe ser de **stock o sintético**.

## Uso ético

- El indicador es **agregado por ventana** (5 minutos); no evalúa a personas.
- No debe usarse para calificar, sancionar ni vigilar individualmente.
- El docente decide cómo interpretar la alerta; el sistema solo sugiere.

## Consentimiento

- Se informa al grupo que existe un sistema que estima la orientación grupal.
- La participación es voluntaria; quien no desee ser observado puede ubicarse
  fuera del encuadre de la cámara.
- Se recomienda colocar un aviso visible indicando que hay un sistema de
  estimación de orientación grupal sin grabación de imágenes.

## Retención y acceso

- El CSV agregado se conserva solo el tiempo necesario para la evaluación de la
  asignatura y se elimina después.
- El acceso al CSV se limita al docente responsable.

## Cumplimiento

Este diseño sigue el principio de **minimización de datos**: solo se guarda lo
estrictamente necesario (un porcentaje agregado por ventana) y se evita
cualquier dato que permita identificar a una persona.
