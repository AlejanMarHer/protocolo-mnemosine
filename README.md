# Protocolo Mnemosine

Aventura de detective noir en el navegador. Una tormenta aísla el Instituto Forense San Marcos:
despiertas en tu sedán accidentado con una venda en la sien y un mensaje de un hombre que ya está
muerto en una cámara hermética. Uno de los cuatro invitados lo hizo… o eso dice el expediente.

**Jugar en línea:** https://protocolo-mnemosine.vercel.app

## Cómo jugar

1. Abre `protocolo-mnemosine-deluxe.html` en un navegador moderno (Chrome, Edge, Safari o Firefox).
   No necesita instalación ni servidor; solo debe estar junto a las carpetas `imagenes/` y `audio/`.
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
- Ilustraciones: todas las escenas, retratos y la portada están en `imagenes/` (WebP), generadas con
  Blueprint Studio Asset Generator en estilo de novela gráfica noir (Style "Protocolo Mnemosine — Noir").
- Narración: las escenas, la presentación inicial, los sospechosos (presentaciones, respuestas y
  confesiones), la cinta, el clímax y los finales están grabados con voces de ElevenLabs en `audio/`
  (MP3), una voz por personaje. Lo que no tiene grabación (resultados de cada hallazgo, fichas de
  evidencia y cuatro líneas de Héctor y Elena) usa la voz del navegador, eligiendo la más natural
  disponible en español. Si se cambia un texto del juego, su audio deja de coincidir y se lee con la
  voz del navegador hasta que se vuelva a grabar.
- El sonido ambiente y los efectos se generan con Web Audio API.
- Las tipografías se cargan desde Google Fonts; sin conexión, el juego usa las fuentes del sistema.

## Publicación

Vercel publica automáticamente lo que llega a la rama `main` en https://protocolo-mnemosine.vercel.app
(`vercel.json` hace que la dirección raíz abra el juego). Las demás ramas generan versiones de prueba.
La carpeta `blender/` es material de trabajo y no se publica (`.vercelignore`).
