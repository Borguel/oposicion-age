# Bases de datos: Access 365. Principales funciones y utilidades. Tablas. Consultas. Formularios. Informes. Relaciones.

- Oposición: **AUXILIAR** · bloque: `bloque_02` (Actividad Administrativa y Ofimática) · tema: `tema_10`
- Publicado: sí · fichas: 4

## Ficha `sub_div_001` — Epígrafe 1
<!-- hash:2adfa3cd0161 · fuente: - · ingesta: - -->

Epígrafe 1 — Bases de datos: Access 365. Principales funciones y utilidades

1. Concepto de base de datos relacional

Una base de datos relacional es un conjunto de datos organizados formalmente en tablas que se relacionan entre sí mediante campos comunes. El modelo relacional fue propuesto por Edgar F. Codd en 1970 y se basa en la teoría de conjuntos y la lógica de predicados. En Access 365, cada tabla representa una entidad del mundo real (por ejemplo, Clientes, Productos, Pedidos) y cada fila de la tabla es un registro o tupla, mientras que cada columna es un campo o atributo. La clave principal de cada tabla identifica de forma única cada registro, y las claves externas establecen vínculos entre tablas. Este modelo evita la redundancia de datos y garantiza la integridad de la información mediante reglas como la integridad referencial. Access 365 implementa este modelo mediante el motor de base de datos Jet/ACE (Access Connectivity Engine), que permite almacenar hasta 2 GB de datos por archivo.

Matiz: No confundir una base de datos relacional con una base de datos plana (como una hoja de Excel). En una base de datos relacional, los datos se normalizan en varias tablas para evitar duplicidades, mientras que en una hoja de cálculo toda la información suele estar en una única tabla, lo que genera redundancia y dificulta la actualización.

Recuerda: El modelo relacional se basa en tablas, relaciones y reglas de integridad. Access 365 es un sistema de gestión de bases de datos relacionales (SGBDR) de escritorio.

2. Especificaciones técnicas de Access

Access 365, como parte de la suite Microsoft 365, tiene límites técnicos concretos que es necesario conocer para el examen. El tamaño máximo de un archivo de base de datos (.accdb) es de 2 gigabytes (GB), aunque se puede ampliar mediante la vinculación a tablas externas o el uso de archivos de datos compartidos. El número máximo de objetos en una base de datos (tablas, consultas, formularios, informes, macros y módulos) es de 32.768. El número máximo de campos en una tabla es de 255, y el número máximo de índices por tabla es de 32. El número máximo de caracteres en un campo de texto corto es de 255, mientras que en un campo de texto largo (Memo) puede almacenar hasta 65.535 caracteres si se usa la propiedad "Solo anexar". El número máximo de usuarios simultáneos en un entorno compartido es de 255, aunque el rendimiento se degrada con muchos usuarios. El número máximo de tablas abiertas simultáneamente es de 2.048. El número máximo de niveles de anidamiento en consultas es de 50. Estas especificaciones son importantes para diseñar bases de datos eficientes y evitar errores de capacidad.

Matiz: El límite de 2 GB se refiere al archivo .accdb completo, no solo a los datos. Si se usan objetos vinculados o archivos de datos externos, el tamaño de la base de datos principal puede ser menor, pero los datos externos no cuentan para ese límite.

Recuerda: Los límites clave son: 2 GB de tamaño, 255 campos por tabla, 32.768 objetos totales, 255 usuarios simultáneos.

3. Pantalla de bienvenida y creación de una base de datos

Al abrir Access 365, se muestra la pantalla de bienvenida (Backstage View) que ofrece varias opciones. En la parte izquierda aparece la lista de "Nuevo", "Abrir", "Guardar", "Imprimir", "Cerrar base de datos", "Información" y "Cuenta". En la sección "Nuevo", se puede elegir entre "Base de datos en blanco" (crea un archivo .accdb vacío) o plantillas predefinidas como "Contactos", "Proyectos", "Tareas", etc. También se puede buscar plantillas en línea. Al seleccionar "Base de datos en blanco", se debe especificar un nombre de archivo y una ubicación de almacenamiento. Access 365 permite guardar en OneDrive, SharePoint o en el disco local. Una vez creada, se abre automáticamente una tabla vacía en vista Hoja de datos, lista para introducir datos. También se puede crear una base de datos desde cero usando la opción "Base de datos en blanco" y luego diseñar tablas en vista Diseño. La pantalla de bienvenida también muestra las bases de datos recientes en la parte derecha, con la opción de anclarlas para acceso rápido.

Matiz: No confundir "Base de datos en blanco" con "Proyecto de Access". Un proyecto de Access (.adp) se usa para conectarse a SQL Server, pero está en desuso desde Access 2013. En Access 365, solo se usan archivos .accdb.

Recuerda: La pantalla de bienvenida es la vista Backstage. Para crear una base de datos, se usa "Nuevo" y luego "Base de datos en blanco" o una plantilla.

4. Compactar y reparar la base de datos

Compactar y reparar es una herramienta de Access 365 que optimiza el archivo de base de datos y corrige posibles corrupciones. Con el uso continuado, los archivos .accdb pueden fragmentarse y aumentar de tamaño innecesariamente debido a la eliminación de registros u objetos. La compactación reorganiza el archivo, libera espacio no utilizado y reindexa las tablas. La reparación corrige errores en la estructura de la base de datos, como tablas dañadas o índices corruptos. Se puede acceder a esta herramienta desde la cinta de opciones: Ficha "Archivo" -> "Información" -> "Compactar y reparar base de datos". También se puede configurar para que se ejecute automáticamente al cerrar la base de datos: "Archivo" -> "Opciones" -> "Configuración de cliente" -> "Compactar al cerrar". Es recomendable realizar esta operación periódicamente, especialmente después de eliminar grandes cantidades de datos. Si la base de datos está compartida en red, solo un usuario debe compactarla a la vez.

Matiz: Compactar y reparar no es lo mismo que hacer una copia de seguridad. La compactación modifica el archivo original, mientras que una copia de seguridad crea un duplicado. Siempre se debe hacer una copia de seguridad antes de compactar.

Recuerda: Compactar y reparar libera espacio y corrige errores. Se puede activar la compactación automática al cerrar desde Opciones.

5. Contraseña de la base de datos

Access 365 permite establecer una contraseña para proteger el acceso a la base de datos. Esta contraseña se aplica a nivel de archivo y se solicita al abrir la base de datos. Para establecerla, se debe abrir la base de datos en modo exclusivo (Archivo -> Abrir -> Examinar -> seleccionar el archivo -> flecha desplegable junto a "Abrir" -> "Abrir en exclusiva"). Luego, en la ficha "Archivo" -> "Información" -> "Cifrar con contraseña". Se introduce la contraseña (distingue entre mayúsculas y minúsculas) y se confirma. Una vez cifrada, la base de datos se codifica con el algoritmo de cifrado de Access, lo que impide su lectura sin la contraseña. Para eliminar la contraseña, se repite el proceso y se deja el campo de contraseña en blanco. Es importante recordar que si se pierde la contraseña, no hay forma de recuperar los datos, ya que Access no ofrece un método de recuperación. La contraseña no protege contra la eliminación del archivo, solo contra su apertura.

Matiz: La contraseña de base de datos es diferente de la seguridad a nivel de usuario (que ya no está disponible en Access 365). La contraseña cifra todo el archivo, pero no controla permisos individuales.

Recuerda: Para establecer contraseña, abrir en exclusiva, luego "Archivo" -> "Información" -> "Cifrar con contraseña". Sin contraseña, no hay recuperación posible.

6. Formatos de archivo

Access 365 utiliza principalmente el formato .accdb, introducido en Access 2007. Este formato reemplaza al antiguo .mdb de versiones anteriores (Access 2003 y anteriores). El formato .accdb permite características como campos de datos adjuntos, campos multivalor, tipos de datos mejorados (como Texto largo y Número grande), y la integración con SharePoint. También existe el formato .accde, que es un archivo compilado (solo ejecutable, sin acceso al diseño de formularios, informes o módulos VBA). El formato .accdt es una plantilla de base de datos. Para compatibilidad con versiones anteriores, Access 365 puede abrir archivos .mdb (Access 2000 y 2002-2003) y guardar en formato .mdb, pero con limitaciones. También se puede exportar a formatos como .xlsx (Excel), .txt (texto), .pdf, .csv, .xml, .html, entre otros. El formato .accdb no es compatible con Access 2003 o anteriores sin convertirlo.

Matiz: El formato .accdb no admite la replicación de bases de datos ni la seguridad a nivel de usuario (que sí existían en .mdb). Tampoco permite la creación de archivos .mde (equivalentes a .accde en versiones antiguas).

## Ficha `sub_div_002` — Epígrafe 1
<!-- hash:7b7e6c4bcc82 · fuente: - · ingesta: - -->

Recuerda: El formato nativo de Access 365 es .accdb. Los archivos .accde son versiones compiladas sin acceso al diseño.

7. Dividir la base de datos: front-end y back-end

Dividir una base de datos consiste en separarla en dos archivos: el front-end (interfaz) y el back-end (datos). El front-end contiene los objetos de interfaz (formularios, informes, consultas, macros, módulos) y está vinculado a las tablas del back-end. El back-end contiene únicamente las tablas y las relaciones. Esta técnica se utiliza en entornos multiusuario para mejorar el rendimiento y la seguridad. Cada usuario tiene su propia copia del front-end en su equipo, mientras que el back-end se almacena en una ubicación de red compartida. Para dividir una base de datos, se usa la herramienta "Dividir base de datos" en la ficha "Herramientas de base de datos" -> "Mover datos" -> "Base de datos de Access". Access crea un nuevo archivo .accdb para el back-end y vincula las tablas del front-end original. Las tablas vinculadas aparecen con un icono de flecha en el panel de navegación. El front-end puede modificarse sin afectar a los datos, y el back-end puede actualizarse sin redistribuir el front-end.

Matiz: No confundir dividir con vincular tablas externas. Dividir es un proceso automático que crea un back-end a partir de las tablas existentes, mientras que vincular tablas externas conecta a tablas ya existentes en otro archivo.

Recuerda: Front-end = objetos de interfaz; back-end = tablas de datos. Se usa para entornos multiusuario.

8. Herramientas de base de datos

La ficha "Herramientas de base de datos" en la cinta de opciones de Access 365 agrupa varias utilidades avanzadas. Incluye las siguientes secciones: "Macro" (para crear y ejecutar macros), "Relaciones" (para abrir la ventana de relaciones), "Analizar" (con herramientas como "Analizar rendimiento" y "Analizar tabla"), "Mover datos" (con "Base de datos de Access" para dividir, "SharePoint" para migrar, y "SQL Server" para convertir a SQL Server), "Complementos" (para administrar complementos), y "Visual Basic" (para abrir el editor de VBA). La herramienta "Analizar rendimiento" examina la base de datos y sugiere mejoras como añadir índices o cambiar tipos de datos. "Analizar tabla" ayuda a normalizar tablas dividiéndolas en varias tablas relacionadas. También está "Documentador de base de datos", que genera un informe detallado de todos los objetos de la base de datos. Estas herramientas son esenciales para mantener y optimizar la base de datos.

Matiz: La herramienta "Analizar tabla" no es lo mismo que "Analizar rendimiento". La primera se centra en la normalización, la segunda en la eficiencia de consultas y objetos.

Recuerda: La ficha "Herramientas de base de datos" incluye analizadores, relaciones, mover datos y macros.

9. Fichas de la cinta de opciones

La cinta de opciones de Access 365 está organizada en fichas (tabs) que agrupan comandos relacionados. Las fichas principales son: "Inicio" (con portapapeles, ordenar y filtrar, registros, buscar), "Crear" (para crear tablas, consultas, formularios, informes, macros y módulos), "Datos externos" (para importar, exportar y vincular datos), "Herramientas de base de datos" (relaciones, analizar, mover datos, Visual Basic), y "Diseño" (que aparece contextualmente al seleccionar un objeto como una tabla, consulta, formulario o informe). También hay fichas contextuales como "Formato" para formularios e informes, y "Diseño de consulta" para consultas. La ficha "Archivo" (Backstage) no está en la cinta, sino que es un menú separado. La cinta se puede personalizar: se pueden añadir o quitar fichas, crear fichas personalizadas, y agrupar comandos. También se puede minimizar la cinta haciendo clic derecho y seleccionando "Minimizar la cinta de opciones".

Matiz: Las fichas contextuales solo aparecen cuando se selecciona un objeto de un tipo específico. Por ejemplo, al seleccionar una tabla en vista Diseño, aparece la ficha "Diseño" con herramientas de tabla.

Recuerda: Las fichas principales son Inicio, Crear, Datos externos, Herramientas de base de datos. Las fichas contextuales aparecen según el objeto activo.

10. Atajos de teclado

Access 365 ofrece numerosos atajos de teclado para agilizar el trabajo. Algunos de los más importantes para el examen son: Ctrl+U (crear una nueva base de datos en blanco), Ctrl+A (abrir una base de datos existente), Ctrl+G (guardar el objeto actual; dentro del editor de VBA, Ctrl+G abre la ventana Inmediato), Ctrl+P (imprimir), Ctrl+Z (deshacer), Ctrl+Y (rehacer), Ctrl+C (copiar), Ctrl+X (cortar), Ctrl+V (pegar), Ctrl+E (seleccionar todo), F11 (mostrar/ocultar el panel de navegación), F6 (cambiar entre el panel de navegación y el área de trabajo), F7 (revisar ortografía), Shift+F7 (abrir el diccionario de sinónimos), Ctrl+F2 (abrir el Generador), Ctrl+Enter (insertar un salto de línea en un campo de texto), Ctrl+; (insertar la fecha actual), Ctrl+: (insertar la hora actual), Ctrl+’ (copiar el valor del mismo campo del registro anterior). En vista Diseño de consultas, F4 abre la hoja de propiedades. En vista Hoja de datos, Ctrl+Signo más (+) añade un nuevo registro.

Matiz: No confundir Ctrl+; (fecha) con Ctrl+: (hora). Ambos insertan valores actuales, pero en campos de tipo fecha/hora.

Recuerda: F11 para panel de navegación, F6 para cambiar entre paneles, Ctrl+; para fecha, Ctrl+: para hora.

11. Personalización del entorno

Access 365 permite personalizar el entorno de trabajo a través de "Archivo" -> "Opciones". En el cuadro de diálogo "Opciones de Access", hay varias categorías: "Generales" (para configurar la interfaz de usuario, como el tema de Office, el color de fondo, y si se muestra la barra de estado), "Base de datos actual" (para configurar opciones específicas de la base de datos abierta, como el nombre de la aplicación, el icono, el formato de visualización de objetos, y la configuración de navegación), "Hoja de datos" (para definir la apariencia de las hojas de datos, como colores de cuadrícula, fuente y efectos de celda), "Diseño de objetos" (para configurar la cuadrícula y las reglas en los diseñadores de formularios e informes), "Revisión" (para opciones de ortografía y autocorrección), "Idioma" (para configurar el idioma de edición y visualización), "Configuración de cliente" (para opciones como compactar al cerrar, la carpeta predeterminada para bases de datos, y el nivel de zoom), "Personalizar cinta de opciones" (para añadir o quitar fichas y grupos), y "Barra de herramientas de acceso rápido" (para añadir comandos de uso frecuente). También se puede personalizar el panel de navegación: se pueden crear grupos personalizados, filtrar por tipo de objeto, y ordenar los objetos.

Matiz: La personalización de la cinta de opciones y la barra de herramientas de acceso rápido se aplica a nivel de aplicación, no a nivel de base de datos. La configuración de "Base de datos actual" solo afecta a la base de datos abierta.

Recuerda: Las opciones de personalización

## Ficha `sub_div_003` — Epígrafe 2
<!-- hash:248508d535cc · fuente: - · ingesta: - -->

Epígrafe 2 — Tablas

1. Crear una tabla en vista Diseño

La vista Diseño es el método más preciso para crear una tabla en Access 365, ya que permite definir la estructura completa antes de introducir datos. Para acceder a ella, se hace clic en la ficha "Crear" y luego en "Diseño de tabla". Se abre una ventana dividida en dos paneles: en la parte superior, una cuadrícula con tres columnas: "Nombre del campo", "Tipo de datos" y "Descripción" (opcional). En la parte inferior, la hoja de propiedades del campo seleccionado, donde se configuran propiedades como tamaño del campo, formato, máscara de entrada, valor predeterminado, regla de validación, texto de validación, requerido, indexado, etc. Cada fila de la cuadrícula define un campo de la tabla. Una vez definidos todos los campos, se debe establecer la clave principal (ver punto 5) y guardar la tabla con un nombre significativo (sin espacios ni caracteres especiales, aunque Access permite espacios, es recomendable evitarlos). La vista Diseño es esencial para crear tablas normalizadas y con tipos de datos adecuados.

Matiz: No confundir "Vista Diseño" con "Vista Hoja de datos". La vista Diseño se usa para definir la estructura; la vista Hoja de datos se usa para introducir y visualizar datos.

Recuerda: Para crear una tabla en vista Diseño: ficha "Crear" -> "Diseño de tabla". Se definen nombre, tipo de datos y propiedades de cada campo.

2. Reglas para nombrar campos

Los nombres de campo en Access 365 deben seguir ciertas reglas para evitar errores. Un nombre de campo puede tener hasta 64 caracteres (incluyendo espacios). Puede incluir letras, números, espacios y caracteres especiales, excepto el punto (.), el signo de exclamación (!), el corchete ([ ]) y el acento grave (`). No puede comenzar con un espacio en blanco. Aunque Access permite espacios en los nombres, es una mala práctica porque obliga a encerrar el nombre entre corchetes en expresiones y consultas SQL. Se recomienda usar nombres descriptivos pero concisos, sin espacios, usando mayúsculas iniciales o guiones bajos (por ejemplo, "NombreCliente" o "nombre_cliente"). No se pueden usar palabras reservadas de Access o SQL como "Name", "Date", "Value", "Count", "Sum", etc., ya que pueden causar conflictos. Tampoco se debe usar el mismo nombre para dos campos en la misma tabla. Es importante que los nombres sean únicos dentro de la tabla.

Matiz: Las reglas para nombrar campos son menos restrictivas que para nombrar objetos de base de datos (tablas, consultas, etc.), pero es mejor aplicar las mismas buenas prácticas.

Recuerda: Máximo 64 caracteres, evitar espacios y palabras reservadas, no usar puntos, corchetes ni signos de exclamación.

3. Tipos de datos

Access 365 ofrece varios tipos de datos para los campos de una tabla. Los principales son:
- Texto corto: Almacena hasta 255 caracteres alfanuméricos. Es el tipo más común para nombres, direcciones, etc.
- Texto largo (Memo): Almacena hasta 65.535 caracteres. Ideal para descripciones largas o notas. Tiene una propiedad "Solo anexar" que permite añadir texto al final sin modificar el existente.
- Número: Almacena valores numéricos. Se puede especificar el tamaño (Byte, Entero, Entero largo, Simple, Doble, Decimal, etc.). Cada tamaño tiene un rango de valores diferente.
- Fecha y hora: Almacena fechas y horas. Permite formatos como Fecha general, Fecha larga, Fecha corta, Hora, etc.
- Moneda: Almacena valores monetarios con precisión de hasta 4 decimales. Evita errores de redondeo.
- Autonumeración: Genera un número único automáticamente para cada registro. Puede ser secuencial (incremento de 1) o aleatorio. Se usa a menudo como clave principal.
- Sí/No: Almacena valores booleanos (Verdadero/Falso, Sí/No, Activado/Desactivado). Se muestra como una casilla de verificación.
- Objeto OLE: Almacena objetos como imágenes, documentos, etc. Está en desuso; se recomienda usar el tipo "Datos adjuntos".
- Datos adjuntos: Permite adjuntar archivos (imágenes, documentos, etc.) a un registro. Almacena los archivos comprimidos dentro de la base de datos.
- Hipervínculo: Almacena direcciones web, rutas de archivo o direcciones de correo electrónico.
- Asistente para búsquedas: No es un tipo de datos en sí, sino un asistente que crea un campo que muestra una lista desplegable con valores de otra tabla o de una lista fija.

Matiz: El tipo "Texto largo" (Memo) no se puede indexar completamente. Solo se puede indexar con la opción "Sin duplicados" o "Con duplicados" si se usa un índice de texto completo, pero no es recomendable.

Recuerda: Los tipos principales son Texto corto, Texto largo, Número, Fecha y hora, Moneda, Autonumeración, Sí/No, Datos adjuntos, Hipervínculo.

4. Propiedades de campo

Cada tipo de datos tiene propiedades específicas que se configuran en la parte inferior de la vista Diseño. Las propiedades más comunes son:
- Tamaño del campo: Para texto corto, define el número máximo de caracteres (1 a 255). Para número, define el tipo numérico (Byte, Entero, etc.).
- Formato: Define cómo se muestran los datos (por ejemplo, "dd/mm/aaaa" para fechas, "#.##0,00" para números).
- Máscara de entrada: Define un patrón para la introducción de datos (por ejemplo, "00/00/0000" para fechas, "000-00-0000" para números de teléfono).
- Valor predeterminado: Valor que se asigna automáticamente a un campo cuando se crea un nuevo registro.
- Regla de validación: Expresión que debe cumplir el valor introducido (por ejemplo, ">0" para números positivos).
- Texto de validación: Mensaje que se muestra si no se cumple la regla de validación.
- Requerido: Si se establece en "Sí", el campo no puede estar vacío.
- Indexado: Permite crear un índice para acelerar las búsquedas y ordenaciones. Puede ser "Sí (con duplicados)" o "Sí (sin duplicados)".
- Etiqueta inteligente: Permite asociar una etiqueta inteligente al campo.
- Solo anexar: Para campos de texto largo, permite añadir texto al final sin modificar el existente.

Matiz: La propiedad "Indexado" no es lo mismo que "Clave principal". Un índice acelera las búsquedas, pero no identifica de forma única un registro a menos que se configure como "Sin duplicados".

Recuerda: Las propiedades de campo se configuran en la vista Diseño, en el panel inferior. Las más importantes son Tamaño, Formato, Máscara de entrada, Valor predeterminado, Regla de validación, Requerido e Indexado.

5. Clave principal y clave externa

La clave principal (primary key) es un campo o conjunto de campos que identifica de forma única cada registro en una tabla. Debe ser única y no nula. Access 365 la marca con un icono de llave en la vista Diseño. Se puede establecer haciendo clic derecho sobre el campo y seleccionando "Clave principal", o usando el botón "Clave principal" en la ficha "Diseño". El tipo de datos más común para la clave principal es Autonumeración, pero también puede ser Texto corto (por ejemplo, un DNI) o Número. Una tabla puede tener una clave principal compuesta por varios campos (clave principal compuesta). La clave externa (foreign key) es un campo en una tabla que se relaciona con la clave principal de otra tabla. Por ejemplo, en una tabla "Pedidos", el campo "IdCliente" es una clave externa que se relaciona con la clave principal "IdCliente" de la tabla "Clientes". Las claves externas se utilizan para establecer relaciones entre tablas y garantizar la integridad referencial.

Matiz: No confundir clave principal con índice único. Un índice único también evita duplicados, pero no es necesario que sea la clave principal. La clave principal es un concepto lógico de diseño, mientras que el índice es una estructura física.

Recuerda: La clave principal identifica de forma única cada registro. La clave externa vincula una tabla con la clave principal de otra tabla.

6. Vista Hoja de datos

## Ficha `sub_div_004` — Epígrafe 2
<!-- hash:7cfc1bbf35e9 · fuente: - · ingesta: - -->

La vista Hoja de datos es la vista predeterminada de una tabla en Access 365. Muestra los datos en formato de filas y columnas, similar a una hoja de cálculo de Excel. Cada fila es un registro y cada columna es un campo. En la parte inferior hay una barra de navegación que permite desplazarse entre registros, ir al primer registro, al último, al registro anterior o siguiente, y crear un nuevo registro. También muestra el número de registro actual y el total de registros. Se puede ordenar los datos por un campo haciendo clic en la flecha desplegable del encabezado de columna y seleccionando "Ordenar de A a Z" o "Ordenar de Z a A". También se pueden aplicar filtros (ver punto 7). Se puede modificar el ancho de las columnas arrastrando los bordes de los encabezados. La vista Hoja de datos permite introducir, editar y eliminar registros directamente. También se pueden agregar nuevos campos haciendo clic en "Haga clic para agregar" al final de la última columna.

Matiz: En la vista Hoja de datos, no se puede cambiar el tipo de datos de un campo ni modificar sus propiedades. Para eso, hay que cambiar a la vista Diseño.

Recuerda: La vista Hoja de datos es para ver, introducir y editar datos. La barra de navegación permite moverse entre registros.

7. Filtros

Los filtros en Access 365 permiten mostrar solo los registros que cumplen ciertas condiciones, sin modificar la tabla subyacente. Se aplican desde la vista Hoja de datos. Hay varios tipos de filtros:
- Filtro por selección: Selecciona un valor en un campo y hace clic en "Selección" en la ficha "Inicio" -> "Ordenar y filtrar". Aparecen opciones como "Igual a", "No igual a", "Contiene", "No contiene", etc.
- Filtro por formulario: Muestra un formulario en blanco donde se pueden introducir criterios en varios campos. Es útil para filtros complejos.
- Filtro avanzado: Permite usar expresiones y operadores lógicos (Y, O, NO) para definir criterios más complejos. Se accede desde "Avanzado" en la ficha "Inicio".
- Filtro común: Al hacer clic en la flecha desplegable del encabezado de columna, se muestra una lista de todos los valores únicos del campo. Se pueden marcar o desmarcar casillas para incluir o excluir valores.
Los filtros se pueden guardar como consultas si se desea reutilizarlos. Para eliminar un filtro, se hace clic en "Alternar filtro" en la ficha "Inicio".

Matiz: Los filtros son temporales y se pierden al cerrar la tabla, a menos que se guarden como consulta. No modifican los datos, solo la vista.

Recuerda: Los filtros se aplican en la vista Hoja de datos. Tipos: por selección, por formulario, avanzado y común. Se eliminan con "Alternar filtro".
