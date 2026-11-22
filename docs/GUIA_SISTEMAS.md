# Animal Crossing: Wilder World — Guía de sistemas

Esta guía describe **Animal Crossing: Wilder World**, actualmente compatible con la versión europea de Wild World (ADMP). La versión USA no está soportada.

Los ejemplos fueron grabados por Manu. Consulta la [galería completa](SHOWCASE.md) y la [procedencia de los medios](images/showcase/SOURCES.md). Algunas imágenes técnicas anteriores se conservan como referencia.

## Antes de jugar: guardado ampliado

El trastero utiliza un guardado de **512 KiB**. Conserva una copia y convierte tu partida existente con `python tools/expand_home_save.py original.sav ampliada.sav`; también admite `.dsv`. El conversor conserva los datos anteriores y no sobrescribe el destino. Cierra el emulador antes de sustituir su archivo. En TWiLight Menu++ o NDS Forwarder usa el nombre de la ROM y la carpeta de guardados correspondiente, con memoria de respaldo de 512 KiB. No abras el guardado ampliado con una versión antigua del mod. Las partidas nuevas ya usan el formato ampliado.

## Fruta, conchas y bolsas de bayas

La fruta original y las nueve especies de conchas se apilan hasta **9**. El icono muestra la cantidad. Arrastra objetos compatibles para unirlos; las recogidas compatibles también aprovechan las pilas. Los excedentes no se pierden.

| Acción | Resultado |
|---|---|
| Comer fruta | Consume una unidad |
| Plantar fruta | Planta una unidad y conserva el resto |
| Separar una | Necesita un bolsillo libre |
| Soltar | Deja la pila completa |
| Vender | Cobra el precio unitario multiplicado por la cantidad |
| Enterrar una concha | Usa una unidad |

Las conchas no tienen opción de comer. Esto no convierte cualquier objeto de playa en apilable.

![Pila de fruta y sus acciones](images/showcase/fruit-stack-menu.png)

Las **bolsas de bayas** se combinan al recogerlas si el total corresponde a una bolsa nativa: centenas de 100 a 900 o miles enteros hasta 99.000. Por ejemplo, 100 + 100 produce 200; 900 + 1.000 necesita otra casilla. El dinero no pasa automáticamente al monedero. Este sistema funciona también con bolsillos llenos si existe una bolsa compatible. La captura anterior muestra las acciones de una pila de fruta.

## Museo: identificar y donar varias cosas

Al pedir identificar fósiles o donar, se abre una bandeja de selección. Arrastra los objetos o márcalos con **Y** y pulsa **Confirmar/Start**. Con un fósil se conserva la presentación individual; con varios se utiliza una respuesta conjunta y se devuelven identificados.

En una donación múltiple solo se aceptan las piezas válidas que falten. Los duplicados de la misma selección y los objetos ya donados vuelven a tus bolsillos. Cancelar no entrega los objetos. La bandeja reutiliza la interfaz nativa de Nook; no representa una visita a la tienda.

Identificar varios fósiles


![Bandeja de fósiles](images/showcase/bulk-fossil-assessment.png)

Donación múltiple


![Bandeja de donaciones](images/showcase/museum-bulk-donation.png)


## Los 32 diseños

Hay cuatro páginas de ocho diseños. Usa las flechas táctiles o **L/R**, también al crear diseños en la tienda de ropa. No es necesario copiar un diseño extra a una casilla inicial para utilizarlo: se puede llevar, aplicar a paraguas, pintar caminos o usar en decoración.

Los ocho originales pertenecen al residente; los **24 adicionales son compartidos por el pueblo**. No son 32 diseños independientes para cada uno de los cuatro personajes. El cambio de un diseño compartido afecta a sus usos. Las funciones ampliadas están pensadas para juego offline.

![Diseños y herramientas exteriores](images/showcase/custom-design-pages.png)

La transparencia del editor se selecciona pasando del último color con L/R. En el suelo deja ver el terreno; en ropa se comporta como el negro nativo.

## Pincel para caminos

Fuera de casa, arrastra un diseño al botón de pintar suelo para equipar el pincel. **A** ejecuta un golpe y pinta la casilla a la que apuntas, delante del personaje, como la pala. No pinta automáticamente mientras andas. Usa el sonido de tapar con la pala.

Si esa casilla ya tiene el mismo diseño, el golpe lo borra. Otro diseño lo sustituye. El pincel es una herramienta virtual: desequiparlo no añade un objeto a los bolsillos. Cambiar entre pincel y martillo cambia la herramienta activa.

![Camino pintado durante una prueba del pincel](images/showcase/custom-design-brush.gif)

## Muros, vallas y verjas

Los tres botones superiores que dentro de casa sirven para decoración se convierten, **solo en exteriores**, en muro, valla y verja. Arrastra el diseño que quieras al tipo correspondiente para equipar el martillo.

- **A** coloca un segmento en la casilla de delante; cada golpe es manual.
- Si ya hay el mismo tipo con el mismo diseño, lo elimina aunque golpees desde otra orientación.
- Otro tipo o diseño sustituye el existente. La dirección del jugador determina la orientación inicial.
- Los vecinos compatibles se conectan automáticamente: rectas, esquinas de 90 grados, uniones en T y cruces. No son curvas suaves de geometría libre.
- Los segmentos tienen colisión. El muro tiene base ancha y remates bajos en los extremos libres.

![Los tres tipos de barrera colocados](images/showcase/custom-design-hammer.gif)

El límite es de **512 segmentos por pueblo**, sumando los tres tipos. El 513 se rechaza sin borrar lo existente; al alcanzar el límite puedes retirar o sustituir segmentos. No se permiten posiciones protegidas. Colocar sobre un diseño de suelo lo sustituye: retirar la barrera no recupera aquel diseño.

El límite acota los datos y el trabajo de actualización/renderizado en DS; no reserva un modelo completo por cada segmento. Los tramos rectos usan un único prisma y se reutilizan varias geometrías compatibles en el mismo búfer; el sombreado por caras resalta el volumen sin teñir el diseño. Una zona muy densa aún necesita pruebas de rendimiento en consola. [Detalles técnicos](MUROS_Y_VALLAS.md).

## Pestañas superiores del inventario

Abre el inventario: las pestañas son los iconos de la fila superior de la pantalla inferior. Los dos nuevos son el trastero (caja, primero a la izquierda) y el calendario (segundo). La caja solo aparece dentro de casa, incluido el ático.

![Pestañas superiores: trastero y calendario](images/showcase/inventory-tabs.png)

## Trastero de casa

El trastero es un almacén de objetos separado de los bolsillos, que crece con las ampliaciones de la casa y sustituye al espacio de almacenamiento de los armarios.

La pestaña aparece **solo en casa**, incluido el ático, a la izquierda del calendario. El menú de objetos permite enviarlos al trastero cuando estás en casa. Abrirlo muestra el catálogo nativo, con filtros, cantidades y previsualización 3D para los objetos que tienen modelo compatible.

Selecciona un objeto y pulsa el **carrito original** para sacarlo. No cuesta bayas ni llega por carta. Hace falta espacio en los bolsillos; una pila se traslada con su cantidad. Se muestran el total frente a la capacidad y la cantidad de la categoría elegida. Peces, insectos y fósiles se agrupan en **Fósiles**.

![Catálogo y previsualización del trastero](images/showcase/home-storage-catalogue.png)

![Enviar un objeto al trastero](images/showcase/send-to-home-storage.png)

| Progresión de la casa | Capacidad por residente |
|---|---:|
| Inicial | 100 |
| Siguiente ampliación | 200 |
| Siguiente ampliación | 400 |
| Siguiente ampliación | 800 |
| Siguiente ampliación | 1.200 |
| Siguiente ampliación | 1.600 |
| Máximo | 2.000 |

Cada residente tiene su propio almacén. Se importan los 90 objetos del antiguo sistema. Las capacidades cuentan entradas: una pila ocupa una entrada. [Guardado y funcionamiento](TRASTERO_Y_VESTIDOR.md).

## Vestidor

El vestidor permite preparar un conjunto completo de ropa y accesorios, verlo en el personaje y aplicarlo de una sola vez. Sustituye el antiguo menú de almacenamiento de los armarios; los objetos se guardan ahora en el trastero.

Abre un armario en casa para entrar en el catálogo del vestidor. Muestra ropa, sombreros, accesorios y las opciones de piel, zapatos y calcetines; la ropa procede de bolsillos y trastero.

Prueba prendas y cambia de categoría: **el conjunto provisional se mantiene**, incluso al cambiar el tono de piel. «Sin llevar» retira el sombrero o accesorio. El **carrito** confirma todo el conjunto y realiza los intercambios de prendas con sus orígenes. Si falta espacio, no se aplica parcialmente. Puedes seguir probando después de confirmar.

Salir descarta únicamente los cambios posteriores a la última confirmación. El personaje se ve de cuerpo entero en un estudio vacío, girando para mostrar el conjunto; al salir se restauran la cámara y la decoración de casa.

![Vestidor y vista de cuerpo entero](images/showcase/wardrobe-studio.png)

## Decoración del ático

El ático admite muebles y las acciones de colocación, giro y desplazamiento donde haya espacio. También permite paredes, suelos y diseños propios. El área de colocación abarca el suelo útil de 6 × 5 casillas; las casillas libres ya no se limitan a la antigua franja en cruz. Las camas nativas, las paredes y los accesos siguen protegidos. Los armarios colocados en el ático abren el mismo vestidor que los de otras habitaciones.

Muebles en el ático


![Mueble colocado en el ático](images/showcase/attic-decoration.png)

Suelo del ático


![Suelo aplicado en el ático](images/showcase/attic-flooring.png)


En el teléfono, **Ajustes del ático** permite quitar pared o suelo. Necesitas un bolsillo libre: se devuelve el objeto y se restaura la superficie original. El mapeado se ajusta al ático; los diseños personalizados se repiten como baldosas, no como una imagen estirada única. [Mapeado del suelo](features/attic-floor-mapping.md).

## Obras públicas: puentes

Pide una obra en el ayuntamiento. Tras el fundido, apareces en la plaza con la empleada. Llévala a la zona del río y háblale para proponer el sitio. Mientras buscas ubicación se bloquean la entrada a edificios y el guardado. Puedes cancelar para volver al mostrador.

La previsualización oculta personajes y obstáculos eliminables para mostrar el resultado. Rechazarla no construye ni elimina nada permanentemente. Al aceptar aparece la zona de obra con su giroide. Contribuye mediante la interfaz nativa de pago de deuda: puedes aportar cantidades exactas poco a poco hasta **40.000 bayas**. Una obra completamente financiada se construye al día siguiente.

Previsualización del sistema


![Previsualización de una obra](images/showcase/bridge-preview.png)

Pago por cantidades


![Teclado de aportaciones](images/showcase/public-works-funding.png)


Solicitar una obra


![Obras en el ayuntamiento](images/showcase/town-hall-public-works.png)

Buscar sitio con la asistenta


![Seguimiento de la asistenta](images/showcase/public-works-assistant.png)

Proponer ubicación


![Diálogo de ubicación](images/showcase/public-works-site-dialogue.png)


El giroide permite cancelar una obra pendiente según su estado, con las condiciones de devolución del sistema. La opción del ayuntamiento es **demoler una obra pública**, no solo un puente. La demolición es gratuita, se realiza al día siguiente y debe dejar al menos dos puentes en el pueblo.

![Puente con marcador nativo en el mapa](images/guide/bridge-map.png)

[Detalles y límites de las obras](features/PUBLIC_WORKS.md).

## Calendario mensual

Es una vista de consulta de cumpleaños y fechas señaladas del mes. La pestaña de calendario está en la fila de iconos de arriba del inventario, junto al trastero.

Ábrelo desde el botón del tablón o su pestaña del inventario. La semana empieza el **lunes**. L/R o los botones cambian de mes; Hoy vuelve a la fecha actual. Selecciona un día con la cruceta o la pantalla táctil. **A** o tocar la línea de eventos recorre todos los eventos de esa fecha, con indicador de posición.

![Calendario con varios eventos en una fecha](images/showcase/monthly-calendar.png)

Se marcan cumpleaños de residentes y fechas festivas. **Solo informa:** señalar Navidad o Halloween no añade actividades nuevas ni activa un evento del juego. Los textos usan los cinco idiomas europeos; algunos caracteres se simplifican por límites del dibujado. [Detalles](features/bulletin-calendar.md).

## Taxi y elección de fruta

La introducción pregunta por la fruta después de la elección de chico/chica. El conductor comenta la lluvia y la posibilidad de acabar flotando en el mar, y pregunta qué fruta comerías a diario en una isla desierta. Puedes elegir cualquiera al azar o una de las **cinco frutas originales**, sin coco. Las frutas nuevas no aparecen en la selección actual.

## Mejoras heredadas del mod base

Los muebles colocados en exterior se muestran en 3D y tienen colisión. Hay un presupuesto de aproximadamente veinte modelos diferentes visibles: con muchos muebles, algunos vuelven temporalmente a hoja. Los que caen de árboles conservan la hoja nativa.

![Muebles en exterior](images/outdoor_furniture.png)

El teléfono también permite cambiar piel, zapatos y calcetines. R cambia a la siguiente herramienta; L la guarda o recupera. Con caña o red puedes agitar un árbol con A; una captura de insecto cercana tiene prioridad con la red. Los seis vecinos mono pueden mudarse y Nookington's ya no necesita la compra de un visitante. Las ventas especiales no requieren varios residentes humanos, tras completar el trabajo inicial.

![Cambios de aspecto desde el teléfono](images/change_my_look_options.png)

## Funciones previstas — Work in progress

**Ordenanzas municipales:** un nuevo servicio del ayuntamiento para modificar comportamientos generales del pueblo, como los horarios de apertura de las tiendas o impedir que los vecinos se muden. Es una función prevista; todavía no está implementada.

## Sistemas pausados

| Sistema | Estado actual |
|---|---|
| Embajadores y pueblos offline | Totalmente desactivados; sin pestaña de pueblos ni atajo debug activo |
| Frutas nuevas | Desactivadas en generación, plantación y taxi; se conserva compatibilidad con datos anteriores |
| Construir camping | Desactivado como nueva obra; se conservan los campings de partidas anteriores |
| Camping anterior | Su lógica de visitante permanece para partidas que ya lo tenían; no es una obra disponible para empezar ahora |
| Sentarse y activar lámparas en exterior | Excluidos de las compilaciones release |

La documentación técnica histórica puede describir esos experimentos. Esta tabla es la referencia para saber qué está disponible ahora.

## Diálogos, colores y traducciones

Los textos añadidos se editan en `translations/texts.csv` y en los CSV específicos de trastero, vestidor y calendario. El compilador genera los recursos de cada idioma. Hay que recompilar: no se leen CSV directamente desde la consola.

Los diálogos nativos usan códigos de control para colores, pausas, voces y gestos. Conserva los códigos existentes y los identificadores; una animación también puede depender del código del actor, no únicamente del texto. Evita sustituir un diálogo por texto plano eliminando sus etiquetas. [Carpeta de traducciones](../translations).

## Alcance de las capturas y pruebas

Esta guía no equivale a una validación completa en hardware. Se reutilizaron capturas existentes y no se abrió ni modificó la partida personal para crearla. Quedan pendientes capturas dedicadas de la bandeja del museo, las bolsas de bayas, la elección del taxi y las pilas de fruta nativa; se documenta su funcionamiento sin presentar otra pantalla como prueba. El sistema de releases verifica compilación y reconstrucción del parche, no todos los recorridos jugables.
