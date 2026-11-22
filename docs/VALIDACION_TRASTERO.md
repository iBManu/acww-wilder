# Validación del trastero y vestidor — 22/11/2026

ROM EU ADMP: CRC32 24ACB1B3, 64 MiB.

DeSmuME: vestidor con catálogo nativo, prueba de prendas y colores, cambio de categoría sin perder el borrador, cancelar, confirmar sin cerrar y salir conservando el conjunto confirmado. Comprobado que el juego permite volver a caminar después de cerrar: el vestidor regresa primero a bolsillos para que el padre nativo del inventario complete su cierre. No hay instrucciones indefinidas en esta prueba final.

Calendario: abierto y cerrado desde inventario fuera de casa, reapertura de bolsillos y movimiento posterior. Se reubicó el overlay del calendario para no sobrescribir los iconos del padre y se reservó su memoria en el propio overlay. Pruebas ARM: meses 2000–2099, fiestas nativas, cumpleaños de residentes presentes, cinco idiomas, chincheta intacta y selección de eventos simultáneos.

Pruebas ARM: trastero de 100 a 2000 entradas por residente según ampliación, importación antigua, objetos apilados, rechazo atómico con bolsillos/trastero llenos, peces, insectos y fósiles identificados, ropa desde bolsillos o trastero y devolución del conjunto anterior. El catálogo original de Nook conserva su compra normal. Los 392 recursos modificados coinciden con la ROM. Los cuatro iconos suministrados conservan todos sus píxeles y transparencia RGB555.

Ayuntamiento: ambas empleadas vuelven desde Otros trámites al menú cívico nativo (mensaje 52). Donaciones y mudanza conservan sus entradas. La opción Volver ya no intenta abrir embajadores desactivados. Diálogos de presentación de obras y trámites diferenciados entre Sol y Estrella en español e inglés, con controles nativos de gesto, pausa y color; editables en translations/texts.csv.

Vista del vestidor: estudio virtual de fondo neutro con cámara cercana de cuerpo entero. Se oculta el dibujo de la habitación, muebles y objetos durante la preview. Se restaura el estado completo de la cámara, el color de fondo y la orientación al cerrar, sin modificar la casa guardada. Prueba ARM adicional: recuperación exacta de las matrices y modo de cámara, fondo y orientación.

La partida real no se ha vuelto a modificar en esta revisión. Pendiente de comprobación física en 3DS con Twilight Menu/NDS Forwarder; utilizar guardado ampliado a 512 KiB.
