# Trastero y vestidor

El trastero se abre desde su pestaña del inventario únicamente dentro de casa, incluido el ático. La opción de enviar objetos al trastero también requiere estar en casa. Su capacidad crece con las ampliaciones: 100, 200, 400, 800, 1200, 1600 y 2000 objetos por residente. Los cuatro residentes tienen almacenes separados. Se importan los 90 objetos del antiguo almacén.

## Guardado ampliado

Esta ROM utiliza un guardado de **512 KiB**. Conserva una copia de tu guardado anterior antes de cambiar de ROM. La conversión no modifica el archivo original y se niega a sobrescribir un archivo existente:

```
python tools/expand_home_save.py partida.sav partida_ampliada.sav
python tools/expand_home_save.py partida.dsv partida_ampliada.dsv
```

En Twilight Menu/NDS Forwarder, utiliza el archivo `.sav` ampliado con el mismo nombre base que la ROM, en la carpeta de guardados que utilice tu cargador. En DeSmuME utiliza el `.dsv` ampliado con el nombre base de la ROM, o importa el `.sav` como memoria de respaldo. Cierra el emulador antes de sustituir su copia del guardado. Las partidas nuevas ya usan el formato ampliado. No vuelvas a utilizar un guardado ampliado con una ROM antigua.

## Controles

- Trastero: utiliza el catálogo nativo de Tom Nook. Elige una categoría en los iconos, desplázate por la lista y selecciona un objeto para ver su preview 3D. Pulsa la cesta «Sacar» para trasladarlo a un bolsillo libre. Arriba se muestra el total guardado frente a la capacidad; abajo, la cantidad de la categoría. No se cobran bayas ni se envían cartas. Las categorías son muebles, paredes, suelos, ropa, paraguas, sombreros/accesorios, otros, giroides y fósiles. «Otros» incluye herramientas, frutas, plantas, peces e insectos. Los objetos repetidos y las pilas conservan cada entrada exacta. Salir devuelve al inventario.
- Vestidor: abre un armario en casa. Utiliza el mismo catálogo, con ropa, zapatos, sombreros, accesorios, piel y calcetines. La ropa disponible procede tanto del trastero como de tus bolsillos. Selecciona las prendas o colores y cambia de categoría para completar el conjunto: lo probado se mantiene entre pestañas. «Sin llevar» quita el sombrero o accesorio. El botón nativo del carrito aplica todo el conjunto sin cerrar el menú; las prendas anteriores pasan al trastero y las seleccionadas se retiran de su origen. Si falta espacio, no se realiza ningún intercambio. «Quit» descarta los cambios pendientes desde la última confirmación; lo ya confirmado se conserva. La vista utiliza un estudio virtual de fondo neutro, sin muebles, suelo ni paredes de casa, y una cámara cercana de cuerpo entero. El personaje gira lentamente para ver el conjunto. Al salir reaparece toda la decoración, se restaura la cámara original y vuelves a bolsillos. La casa guardada no se modifica.
- Los textos nuevos del trastero se editan en `translations/storage.csv` y `translations/wardrobe.csv`, con columnas para los cinco idiomas europeos. Hay que recompilar después.

Los iconos de las pestañas conservan los dibujos y colores originales suministrados, a 24 × 16 píxeles (conversión nativa a RGB555). El programa de embajadores y su pestaña de pueblos siguen desactivados.

El trastero aparece a la izquierda del calendario y se oculta fuera de casa. Peces, insectos y fósiles identificados pueden enviarse al trastero; se listan juntos en «Fósiles».

El botón de acción del trastero y el vestidor conserva el icono original del carrito: saca el objeto seleccionado o confirma el conjunto, respectivamente. Las dos pestañas nuevas están ajustadas a la fila nativa, con un píxel de separación entre ellas. Las zonas táctiles siguen estas posiciones.

Cambiar piel, zapatos o calcetines reconstruye la vista aplicando otra vez las tres prendas del borrador. Conserva ropa, gorro y accesorio hasta confirmar o salir; no intercambia objetos durante la prueba.
