# Protocolo Mnemosine

Aventura de detective noir en el navegador. Una tormenta aísla el Instituto Forense San Marcos:
despiertas en tu sedán accidentado con una venda en la sien y un mensaje de un hombre que ya está
muerto en una cámara hermética. Uno de los cuatro invitados lo hizo… o eso dice el expediente.

## Cómo jugar

1. Abre `protocolo-mnemosine-deluxe.html` en un navegador moderno (Chrome, Edge, Safari o Firefox).
   No necesita instalación ni servidor; solo debe estar junto a la carpeta `imagenes/`.
2. Elige **Abrir expediente** (con sonido y narración) o **Iniciar en silencio**.
3. Investiga las salas, interroga a los sospechosos y consulta la terminal **S.I.L.A.S.**
4. En el **Tablero de Contradicciones** cruza las pruebas para quebrar coartadas y confirmar anomalías.
5. Ajusta los relojes en la **Línea Temporal** y, cuando tengas suficiente, convoca el **Tribunal Final**.

Hay seis finales. Los que descubras quedan registrados en la galería aunque reinicies la partida.

## Controles

- **Ratón o pantalla táctil** para todo. En el teléfono, la barra inferior lleva a Salas, Plano,
  S.I.L.A.S., Tablero, Tiempo y Tribunal.
- **Teclado**: `Tab` para moverte, `Enter` o `Espacio` para elegir, `Esc` para cerrar ventanas o
  detener la voz. En la terminal puedes escribir los comandos (`AYUDA` muestra la lista).
- **Sonido**: *Ambiente* (lluvia), *Efectos* (pitidos e interferencias) y *Voz* (narración) se
  activan por separado desde la barra superior.

## Partidas guardadas

El progreso y el cuaderno del inspector se guardan solos en el navegador (`localStorage`). Al volver,
la portada ofrece **Continuar expediente** o **Empezar de cero**. Borrar los datos del sitio en el
navegador elimina la partida.

## Detalles técnicos

- HTML, CSS y JavaScript sin dependencias.
- Ilustraciones: las escenas y retratos ya rehechos están en `imagenes/` (WebP), generados con
  Blueprint Studio Asset Generator en estilo de novela gráfica noir; el resto siguen siendo SVG
  dibujados en el propio archivo.
- La narración usa la síntesis de voz del navegador (Web Speech API); su calidad depende de las voces
  en español instaladas en el equipo.
- El sonido ambiente y los efectos se generan con Web Audio API.
- Las tipografías se cargan desde Google Fonts; sin conexión, el juego usa las fuentes del sistema.
