# Textos de AC:WW+

Para revisar el ancho de los mensajes de obras públicas, ejecuta
`python tools/check_public_dialogue.py` con los archivos originales extraídos
en `../ADMP-extracted`. Usa los anchos de la fuente original y un límite de
160 píxeles por línea, reservando espacio para la cantidad máxima de bayas.
`--fix` redistribuye los párrafos demasiado anchos sin cambiar las palabras
ni las etiquetas; las opciones de respuesta se comprueban sin dividirlas.

Edita `texts.csv` como CSV UTF-8 con punto y coma. Cambia solo la columna
`text`. Para editar el espaÃ±ol, filtra las rutas que contengan `/SPN/`.
`file` e `id` identifican el diÃ¡logo o el objeto. Los cambios se incorporan
al volver a compilar la ROM y generar el parche BPS.

- `\n` mete un salto de lÃ­nea. Al traducir un menÃº, conserva el nÃºmero y el
  orden de sus opciones: el juego distingue las acciones por su posiciÃ³n.
- `{ff:0:04}palabra{ff:0:00}` muestra una palabra con el color 04 y luego
  vuelve al color normal (00). Por ejemplo, el juego usa 08 para el nombre
  del pueblo. El CSV conserva los cÃ³digos originales para que al traducir no
  se pierdan los colores ni los controles del diÃ¡logo.
- `{7:â€¦}` pide al interlocutor un estilo de animaciÃ³n. El mismo cÃ³digo puede
  verse distinto segÃºn el personaje. Hace falta que el interlocutor tenga
  una animaciÃ³n que responda a ese estilo; el giroide o una ventana sin
  personaje no reaccionan como un vecino.
- `{4:f}` inserta una cantidad y las etiquetas que empiezan por `{2:`
  controlan las respuestas. Conserva todas las etiquetas y su orden.
- Los nombres de objetos admiten 17 caracteres Latin-1 como mÃ¡ximo.
  Para el texto usa caracteres que muestre la fuente original del juego.

El catÃ¡logo incluye los textos que el mod aÃ±ade o cambia (diÃ¡logos, menÃºs y
nombres). No hace falta traducir el resto de diÃ¡logos del juego.

El calendario del tablÃ³n usa `calendar.csv`: CSV UTF-8 con **coma**, columna
`ENG` y lÃ­mites indicados en `max_chars`. Conserva las filas y su orden. Esta
vista usa las fuentes originales, conserva las mayÃºsculas/minÃºsculas y
elimina los acentos; los nombres de los vecinos salen de la ROM. Los textos
de los botones tambiÃ©n deben caber en 36 pÃ­xeles. Sus textos se incorporan al
recompilar. MÃ¡s detalles
en `docs/features/bulletin-calendar.md`.

Municipal visits: edit `ambassador_towns.csv` for stable town IDs/names/seeds
and `ambassador_letters.csv` for welcome/invitation letters (12/64/16 character limits).
Clerk dialogue remains in `texts.csv` (176..186, debug pages 192..216, menu 161). Rebuild to apply.
See `docs/features/municipal-ambassadors.md` for current scope and restrictions.
