# Validación de muros, vallas y verjas

ROM europea: `build/acww_plus_release.nds`, CRC32 `D3CAB529`.

## Pruebas ARM

`tools/test_barriers.py`: 336 referencias válidas; colocación, sustitución y retirada independiente de la orientación; protección de objetos y terreno; límites del mapa y capacidad de 512; las 16 combinaciones de vecinos; geometría de los tres modelos dentro del búfer compartido; base ensanchada y remates elevados del muro según sus conexiones; restauración exacta del modelo nativo tras dibujar y liberación del búfer.

`tools/test_design_uses.py`: los 24 diseños extra de los cuatro perfiles, ropa, gorros, paraguas, pincel, suelo y muebles; texturas y paletas independientes; un golpe y un sonido por uso del pincel.

`tools/test_wardrobe_catalog.py` y `tools/test_home_storage.py`: capacidades, transferencias, peces/insectos/fósiles, borradores de vestuario, Confirmar, descartar y restauración de cámara.

`tools/test_rom_resources.py`: los 393 recursos modificados coinciden byte a byte con los incluidos en NitroFS.

## Prueba en el juego

DeSmuME, intérprete, sobre una copia de partida: renderizado de los tres tipos con conexiones; botones exteriores; arrastrar un diseño al muro equipa el martillo virtual; cerrar inventario permite caminar; un golpe añade exactamente una pieza y el siguiente la retira.

Correcciones: arrastrar de nuevo entre los botones de martillo y pincel cambia en ambos sentidos la herramienta y la acción realizada. Se vuelve a solicitar el equipamiento nativo para reconstruir el modelo y su textura, en lugar de editar un búfer ya cargado.

Vestidor: probada la entrada real de interacción del mueble (`ov004:02212F98`), que antes eludía el selector de modo del inventario. Ahora abre el catálogo de vestuario, permite descartar, confirmar sin cerrar, salir conservando lo confirmado y volver a caminar. `tools/test_storage_tabs.py` comprueba también la nueva ruta de apertura y que los demás menús conserven su comportamiento.

Se usan copias de prueba; no se modifica la partida del usuario. No se afirma validación en consola real ni rendimiento garantizado de una zona muy densa en piezas.

Ajustes visuales: orientación del segmento aislado girada 90 grados respecto a la versión anterior; remates cuadrados de 1800 × 1800 y altura 5600, frente al cuerpo de altura 5000. Catálogo: restaurado el carrito nativo y retirado el rótulo superpuesto. Peces y bichos comparten categoría y recuento con fósiles. Pruebas ARM de estos filtros y de las nuevas zonas táctiles superadas; Confirmar y salir del vestidor probados con el carrito en DeSmuME.

Iconos: comprobada la apertura de diseños y el círculo con paleta nativa en DeSmuME. El recurso final conserva el travesaño recto solicitado. Frutas adicionales en pausa; navegación del taxi, generación y rechazo de plantación probados en ARM, con diálogo nuevo en los cinco idiomas.

Corrección de paleta: los botones usan el banco BG 2, correspondiente al banco 1 del recurso nativo, no el banco BG 1. Verificados en una captura de DeSmuME. El travesaño se dibuja después de los postes para quedar delante. Las pestañas nuevas suben un píxel y se desplazan tres a la derecha, con otro píxel para separar calendario y trastero; sus límites táctiles se prueban en ARM. Vestidor: prueba de regresión que simula la reconstrucción desde las prendas originales al cambiar piel, zapatos y calcetines y exige conservar todo el borrador visible. Límite de construcciones elevado a 512; probados el último hueco y el rechazo de la pieza 513.

Prueba final de guardado: tras salir del vestidor se utilizó el menú nativo Guardar y salir sobre una copia independiente de partida. El juego completó el guardado y mostró el mensaje de despedida; el emulador se cerró mediante unload/deinit. No se escribió en la partida habitual del usuario.

## Sombreado y optimización — 2026-11-22

ROM EU release CRC32 `46D94127`. Las 336 referencias y los 16 tipos de conexión pasan las pruebas ARM; el límite se mantiene en 512. Se comprueban colores de cara neutros, un único prisma (24 vértices) en rectas conectadas, caché sin reconstrucción/flush repetido y restauración del modelo nativo. Los 393 recursos modificados coinciden byte a byte con NitroFS. El parche BPS se reconstruye y compara con la ROM final.

DeSmuME renderizó los tres tipos de barrera. La sesión final de prueba usó una copia de guardado, terminó mediante Guardar y salir y verificó la retirada del actor antes de cerrar el emulador. No se modificó la partida personal del usuario. No se ha medido todavía el aumento de FPS con una zona densa ni se ha comprobado en 3DS.

## Malla continua y caché de variantes — 2026-11-22

Se elimina la transparencia parcial heredada del camino nativo durante el dibujo de barreras y se restaura exactamente después. Las esquinas/cruces del muro usan el contorno de una malla continua; los remates no se superponen con el cuerpo. Las coordenadas de textura del muro se proyectan sobre la casilla, en lugar de repetir el diseño completo en cada subpieza. Valla y verja mantienen sus formas y coordenadas de textura.

Las barreras omiten las caras inferiores que no son visibles desde la cámara del pueblo. Los comandos de vértices se empaquetan de dos en dos sin perder precisión: 16 palabras por cara frente a 18. La caché mantiene hasta ocho variantes en el MISMO búfer de 8 KiB, invalidando rangos sobrescritos. La reserva de código EU crece 1 KiB (0x10000 → 0x10400); el búfer geométrico no crece.

Pruebas ARM: las 336 referencias, las 16 conexiones, límite de 512, remates, ausencia de solapamiento de caras superiores, material opaco/restauración, comandos empaquetados, límites del búfer y alternancia de los tres tipos sin reconstrucción. Pruebas de diseños y 393 recursos NitroFS correctas.

Comparación DeSmuME software/interpreter con la misma copia de partida, tres muestras de 180 fotogramas por escenario. Son tiempos del host por fotograma libretro, NO FPS medidos en DS/3DS:

| Escenario | Anterior (ms) | Nueva (ms) |
|---|---:|---:|
| empty | 3.530 | 3.332 |
| walls9 | 3.569 | 3.386 |
| walls80 | 4.239 | 3.813 |
| mixed80 | 4.190 | 4.128 |

La escena con 80 muros mejora en esta ejecución; la mezcla de 80 barreras no demuestra una mejora clara al descontar la variación de la escena vacía. No se da por solucionado todo descenso de FPS en hardware. Ambas sesiones finales completaron Guardar y salir y cerraron el núcleo normalmente, usando copias de prueba; la partida personal no se modificó.

## Caras exteriores del muro — 2026-11-22

La captura del usuario permitió identificar un fallo de winding: los polígonos del muro tenían normales hacia dentro, mientras que el camino nativo obj_myD usa winding exterior y material que descarta la cara posterior. Se invertía visualmente la superficie visible: se veía el fondo en lugar del frente y la tapa quedaba descartada. Se invierte el orden de los cuatro vértices solo para muros, manteniendo las coordenadas y el orden de valla/verja.

La regresión calcula el producto vectorial de cada cara en las 16 conexiones y verifica normales exteriores, incluida la tapa hacia +Y como la geometría nativa. Las pruebas de capacidad, malla, caché, material y 393 recursos pasan. DeSmuME muestra las cuatro esquinas en una misma escena; la sesión termina con Guardar y salir y cierre normal, usando una copia de prueba. Esto corrige la geometría; no constituye una nueva medición de FPS.
