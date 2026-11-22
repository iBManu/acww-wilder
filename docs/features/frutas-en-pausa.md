# Frutas adicionales en pausa

Las frutas adicionales están desactivadas temporalmente: no se seleccionan en el taxi, no se generan árboles de estas especies y se rechaza plantarlas. Las referencias antiguas a fruta del pueblo adicional se resuelven a una fruta original al generar objetos. Se conservan los identificadores, datos y reconocimiento de objetos que ya hubiera en una partida, para evitar perderlos.

El taxi conserva la pregunta de fruta favorita. Ofrece elección aleatoria, manzana, naranja, pera, melocotón y cereza, repartidas en dos páginas; no ofrece cocos ni frutas del mod. El diálogo enlaza la lluvia con el taxi flotando mar adentro y pregunta qué fruta comerías cada día si acabases en una isla desierta.

Los cinco idiomas europeos incluyen el nuevo diálogo. Se puede editar en `translations/texts.csv`, entradas 52 y 53 de `sequence3_.bmg`, manteniendo las etiquetas de control.

Validación: `tools/test_taxi_fruits.py` comprueba las cinco elecciones originales, aleatorio, volver, generación nativa sin árboles extra y normalización de los identificadores generados. `tools/test_rom_resources.py` verifica los recursos dentro de la ROM.
