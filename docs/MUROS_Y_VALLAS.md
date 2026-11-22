# Muros, vallas y verjas

En el pueblo, los tres botones de cuadro, pared y suelo del menú de diseños pasan a ser, de izquierda a derecha: muro, valla y verja. Dentro de casa conservan sus funciones originales.

Arrastra un diseño a uno de estos botones para equipar el martillo virtual. Se pueden usar los 32 diseños del personaje. El martillo no ocupa un hueco ni se convierte en un objeto al desequiparlo.

- Pulsa A para golpear una vez la casilla de delante, como con la pala. No construye automáticamente al caminar.
- Una casilla libre recibe la pieza elegida. Una pieza distinta se sustituye.
- La misma pieza, con el mismo diseño, se retira desde cualquier orientación.
- Las piezas contiguas del mismo tipo y diseño se conectan automáticamente: rectas, esquinas de 90 grados, uniones en T y cruces. Una pieza aislada sigue la orientación del jugador.
- Los árboles, objetos, edificios y terrenos no transitables impiden construir. Colocar encima de un diseño de suelo sustituye ese diseño; retirarlo después deja la casilla libre.
- Editar el diseño utilizado cambia también la apariencia de las piezas que lo referencian.

El límite actual es de 512 piezas por pueblo. Se guardan como referencias en las casillas del mapa, sin ampliar el formato de partida. La geometría usa un búfer compartido de 8 KiB, reservado al mostrar las piezas y liberado con los recursos de diseños. Las texturas de diseños extra se cargan bajo demanda.

Los modelos son geometría sencilla creada para el mod siguiendo el boceto del usuario; las texturas son los diseños del jugador. Los tres iconos del menú y la cabeza del martillo también se generan en el mod. No se han importado modelos de New Horizons. Las esquinas son angulares; no hay curvas redondeadas ni colocación diagonal.

El muro tiene una base más ancha que la parte superior y remates elevados en los extremos libres. Al conectar otra pieza, desaparece el remate de ese extremo.

Probado en DeSmuME con la ROM europea. Queda pendiente comprobar rendimiento y aspecto en una 3DS con Twilight Menu/forwarder, especialmente con muchas piezas visibles a la vez.

Los iconos exteriores reutilizan el círculo y la paleta nativos del botón de diseños. Sus símbolos siguen el boceto del usuario: muro trapezoidal, valla con travesaño recto y verja de barrotes.

## Sombreado y coste de dibujo

Las caras modulan el diseño con intensidades neutras. La barrera usa material opaco y restaura el material de los caminos después de dibujarse. Los cruces y esquinas del muro forman una superficie continua, sin cajas superpuestas; los remates quedan separados del cuerpo y la textura mantiene una proyección coherente sobre la casilla.

Las caras inferiores que no son visibles desde la cámara del pueblo no se dibujan. Una recta conectada tiene cinco caras expuestas; una esquina tiene once y un cruce diecisiete, frente a los treinta del cruce hecho con cajas. Los comandos usan 16 palabras por cara en vez de 18. Hasta ocho variantes comparten el mismo búfer de 8 KiB; esto evita reconstrucciones repetidas al alternar tipos. La reserva del código EU aumenta 1 KiB. El límite sigue siendo de 512 piezas.

Estas mejoras reducen trabajo geométrico; no garantizan una tasa estable con cualquier concentración de objetos. La comparación en emulador y sus límites están en [VALIDACION_MUROS.md](VALIDACION_MUROS.md). Sigue pendiente medir en 3DS.
