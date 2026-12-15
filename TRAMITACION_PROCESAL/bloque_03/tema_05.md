# Correo electrónico: Outlook 365. Conceptos elementales y funcionamiento. El entorno de trabajo. Enviar, recibir, responder y reenviar mensajes. Creación de mensajes. Reglas de mensaje. Libreta de direcciones.

- Oposición: **TRAMITACION_PROCESAL** · bloque: `bloque_03` (Ofimática) · tema: `tema_05`
- Publicado: sí · fichas: 8

## Ficha `sub_div_001` — Epígrafe 1
<!-- hash:65f8454b5c24 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_001 · ingesta: 2026-12-13T22:55:08.034973 -->

Epígrafe 1 — Correo electrónico: Outlook 365. Conceptos elementales y funcionamiento. El entorno de trabajo

Qué es el correo electrónico
El correo electrónico, también conocido como e-mail (electronic mail), es un servicio de red que permite a los usuarios enviar y recibir mensajes mediante sistemas de comunicación electrónica. Se basa en el modelo de almacenamiento y reenvío (store-and-forward), donde los mensajes se almacenan en servidores hasta que el destinatario los solicita. El estándar fundamental que define el formato de los mensajes es el RFC 5322 (anteriormente RFC 2822 y RFC 822), que especifica la estructura de encabezados y cuerpo. En el ámbito de la Administración General del Estado, el correo electrónico es una herramienta esencial para la comunicación interna y externa, regulada por normativas como el Esquema Nacional de Seguridad (ENS) y la Ley 39/2015 de Procedimiento Administrativo Común, que reconoce el valor de las comunicaciones electrónicas. Outlook 365, como parte de Microsoft 365, es el cliente de correo electrónico más extendido en las administraciones públicas, integrado con Exchange Online para el intercambio de mensajes en la nube.

Matiz: No debe confundirse el correo electrónico con los sistemas de mensajería instantánea (como Microsoft Teams o WhatsApp), ya que el correo electrónico es asíncrono y no requiere que ambos usuarios estén conectados simultáneamente, mientras que la mensajería instantánea es síncrona.

Recuerda: El correo electrónico se basa en el modelo store-and-forward, donde los mensajes se almacenan en servidores intermedios hasta su entrega final.

Formato de las direcciones de correo electrónico
Una dirección de correo electrónico sigue el formato estándar definido en el RFC 5321: usuario@dominio. La parte local (usuario) identifica al destinatario dentro del dominio, y puede contener letras, números y algunos caracteres especiales como punto (.), guion (-) y guion bajo (_), aunque no puede comenzar ni terminar con un punto. El dominio identifica el servidor de correo, y puede ser un nombre de dominio de nivel superior (TLD) como .es, .com, .gob.es, o un subdominio. En el contexto de la Administración, las direcciones suelen tener el formato nombre.apellido@correo.gob.es o similar, siguiendo las directrices del Ministerio de Política Territorial y Función Pública. La longitud máxima de una dirección es de 254 caracteres según el RFC 5321, aunque la parte local no debe exceder los 64 caracteres.

Matiz: No confundir el formato de dirección de correo electrónico con el de una URL (Uniform Resource Locator). Una URL utiliza el protocolo http:// o https://, mientras que una dirección de correo usa el esquema mailto: en los enlaces, pero no en la dirección misma.

Recuerda: El formato es usuario@dominio, donde el dominio puede incluir subdominios separados por puntos, como usuario@subdominio.dominio.es.

Web-mail y programa gestor de correo
El correo electrónico puede gestionarse mediante dos tipos de aplicaciones: el web-mail (correo web) y los programas gestores de correo (clientes de correo de escritorio). El web-mail es una aplicación web que permite acceder al correo a través de un navegador, como Outlook Web App (OWA) en Microsoft 365, accesible desde cualquier dispositivo con conexión a Internet. No requiere instalación y almacena los mensajes en el servidor. Por otro lado, un programa gestor de correo es una aplicación instalada localmente, como Outlook 365 (versión de escritorio), que descarga o sincroniza los mensajes con el servidor. Outlook 365 ofrece funcionalidades avanzadas como reglas de mensaje, calendario integrado, tareas y gestión de contactos, que no siempre están disponibles en el web-mail. En la Administración, se recomienda el uso del cliente de escritorio para tareas intensivas, mientras que el web-mail es útil para accesos remotos o desde equipos no corporativos.

Matiz: No confundir el web-mail con el cliente de correo ligero (como Windows Mail o Thunderbird). El web-mail es una aplicación web, mientras que un cliente ligero es una aplicación de escritorio con funcionalidades reducidas.

Recuerda: Outlook Web App (OWA) es el web-mail de Microsoft 365, accesible desde cualquier navegador, mientras que Outlook 365 es el cliente de escritorio.

Funcionamiento básico: los protocolos de correo
El funcionamiento del correo electrónico se basa en tres protocolos principales: SMTP (Simple Mail Transfer Protocol), POP3 (Post Office Protocol version 3) e IMAP (Internet Message Access Protocol). SMTP, definido en el RFC 5321, se utiliza para el envío de mensajes desde el cliente al servidor y entre servidores. Opera en el puerto 25 (por defecto), aunque se recomienda el puerto 587 con STARTTLS para envíos desde clientes. POP3, definido en el RFC 1939, permite descargar los mensajes del servidor al cliente, eliminándolos del servidor por defecto (aunque puede configurarse para mantener copias). Opera en el puerto 110 (sin cifrar) o 995 (POP3S con SSL/TLS). IMAP, definido en el RFC 3501, mantiene los mensajes en el servidor y permite su gestión desde múltiples dispositivos, sincronizando carpetas y estados (leído, respondido, etc.). Opera en el puerto 143 (sin cifrar) o 993 (IMAPS con SSL/TLS). En Outlook 365 con Exchange Online, se utiliza el protocolo MAPI/HTTP, que es más eficiente y seguro, aunque también es compatible con IMAP y POP3 para cuentas de terceros.

Matiz: No confundir SMTP (envío) con POP3/IMAP (recepción). SMTP solo se usa para enviar, mientras que POP3 e IMAP se usan para recibir. Además, POP3 descarga y elimina del servidor, mientras que IMAP mantiene los mensajes en el servidor.

Recuerda: SMTP (puerto 25/587) para envío, POP3 (puerto 110/995) para descarga, IMAP (puerto 143/993) para sincronización. En Exchange Online se usa MAPI/HTTP.

Microsoft Exchange y el protocolo MAPI/HTTP
Microsoft Exchange es un servidor de correo electrónico y colaboración desarrollado por Microsoft, que forma parte de Microsoft 365 (Exchange Online) o puede instalarse de forma local (Exchange Server). Exchange utiliza el protocolo MAPI (Messaging Application Programming Interface) para la comunicación entre el cliente Outlook y el servidor. Desde Exchange Server 2013 y Exchange Online, se utiliza MAPI/HTTP, que reemplaza al antiguo RPC (Remote Procedure Call) sobre HTTP. MAPI/HTTP permite una conexión más estable, segura y eficiente, utilizando el puerto 443 (HTTPS) y autenticación moderna (OAuth 2.0). Este protocolo soporta funcionalidades avanzadas como el acceso al calendario, contactos, tareas, reglas del lado del servidor y la sincronización en tiempo real. En Outlook 365, cuando se configura una cuenta de Exchange, se usa automáticamente MAPI/HTTP, sin necesidad de configurar puertos adicionales.

Matiz: No confundir MAPI/HTTP con IMAP o POP3. MAPI/HTTP es un protocolo propietario de Microsoft que ofrece funcionalidades de colaboración (calendario, tareas, etc.) que no están disponibles en IMAP o POP3.

Recuerda: MAPI/HTTP es el protocolo de Exchange que usa el puerto 443 (HTTPS) y autenticación moderna, reemplazando al antiguo RPC.

Partes de un correo electrónico
Un correo electrónico se compone de dos partes principales: el encabezado (header) y el cuerpo (body). El encabezado incluye campos como: De (From), Para (To), CC (Carbon Copy, copia carbón), CCO (Blind Carbon Copy, copia carbón oculta), Asunto (Subject), Fecha (Date), y Message-ID (identificador único del mensaje). También pueden aparecer campos como Reply-To (dirección de respuesta), Return-Path (dirección de devolución), y Received (trazabilidad del servidor). El cuerpo puede ser texto plano (plain text) o HTML (HyperText Markup Language), permitiendo formato enriquecido (negritas, cursivas, tablas, imágenes incrustadas). Además, los mensajes pueden incluir archivos adjuntos (attachments), que se codifican en base64 o quoted-printable según el estándar MIME (Multipurpose Internet Mail Extensions, RFC 2045-2049). En Outlook 365, el cuerpo se edita con el editor de Word, ofreciendo opciones de formato avanzado.

Matiz: No confundir el campo CC (Copia Carbón) con CCO (Copia Carbón Oculta). En CC, todos los destinatarios ven la dirección del otro; en CCO, los destinatarios no ven las direcciones ocultas.

Recuerda: Un correo tiene encabezado (De, Para, Asunto, etc.) y cuerpo (texto plano o HTML), además de adjuntos MIME.

## Ficha `sub_div_002` — Epígrafe 1
<!-- hash:ce699064bc54 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_002 · ingesta: 2026-12-13T22:55:08.034973 -->

Tipos de cuenta en Outlook 365
Outlook 365 permite configurar varios tipos de cuenta, cada uno con características específicas. Los principales son:
- Cuenta de Exchange (Microsoft 365): Utiliza el protocolo MAPI/HTTP, ofreciendo sincronización completa de correo, calendario, contactos, tareas y reglas del lado del servidor. Es la cuenta corporativa típica en la Administración.
- Cuenta IMAP: Permite acceder a servidores de terceros (como Gmail, Yahoo) manteniendo los mensajes en el servidor. No sincroniza calendario ni tareas.
- Cuenta POP3: Descarga los mensajes al equipo local, eliminándolos del servidor (por defecto). No sincroniza carpetas ni estados.
- Cuenta de Outlook.com (Hotmail): Similar a Exchange, pero para cuentas personales de Microsoft.
- Cuenta de iCloud: Para usuarios de Apple, usando IMAP y CalDAV.
- Cuenta de Google Workspace: Configurable como IMAP o mediante conector especial.
En la Administración, la cuenta de Exchange es la estándar, ya que permite la integración con el directorio activo (Azure AD) y las políticas de seguridad corporativas.

Matiz: No confundir una cuenta de Exchange con una cuenta IMAP. La cuenta de Exchange sincroniza calendario y tareas, mientras que IMAP solo sincroniza correo.

Recuerda: En Outlook 365, la cuenta de Exchange (MAPI/HTTP) es la corporativa, mientras que IMAP y POP3 son para cuentas de terceros.

El entorno de trabajo de Outlook 365
El entorno de trabajo de Outlook 365 se compone de una ventana principal con varios elementos: la cinta de opciones (Ribbon), la barra de título, la barra de estado, el panel de navegación (Navigation Pane), el panel de lectura (Reading Pane) y el panel de tareas (To-Do Bar). La cinta de opciones está organizada en pestañas (Inicio, Enviar/Recibir, Carpeta, Vista, etc.), cada una con grupos de comandos. El panel de navegación, a la izquierda, muestra los módulos (Correo, Calendario, Contactos, Tareas, Notas, Carpetas, y Accesos directos). La barra de estado, en la parte inferior, muestra información como el número de mensajes no leídos, la conexión al servidor y el estado de sincronización. Outlook 365 también incluye la Bandeja de entrada prioritaria (Focused Inbox) y el calendario integrado. La interfaz se personaliza mediante la opción Archivo > Opciones, donde se ajustan configuraciones de correo, calendario, idioma y accesibilidad.

Matiz: No confundir el panel de navegación con el panel de lectura. El panel de navegación muestra las carpetas y módulos, mientras que el panel de lectura muestra el contenido del mensaje seleccionado.

Recuerda: El entorno de Outlook 365 incluye cinta de opciones, panel de navegación, panel de lectura y barra de estado, con módulos como Correo, Calendario y Contactos.

Las carpetas del buzón
El buzón de Outlook 365 se organiza en carpetas predeterminadas y carpetas personalizadas. Las carpetas predeterminadas son: Bandeja de entrada (Inbox), Bandeja de salida (Outbox), Elementos enviados (Sent Items), Elementos eliminados (Deleted Items), Correo no deseado (Junk Email), Borradores (Drafts), y Archivo (Archive, si está habilitado). También pueden aparecer carpetas como RSS Feeds, Conversaciones de Skype, o Carpetas de búsqueda (Search Folders), que son carpetas virtuales que muestran resultados de búsqueda guardados. El usuario puede crear carpetas personalizadas para organizar los mensajes, anidándolas jerárquicamente. En cuentas de Exchange, las carpetas se sincronizan con el servidor, por lo que están disponibles desde cualquier dispositivo. La carpeta Elementos recuperables (Recoverable Items) es una carpeta oculta que almacena elementos eliminados de forma temporal, accesible mediante la herramienta Recuperar elementos eliminados.

Matiz: No confundir la carpeta Elementos eliminados con la papelera de reciclaje de Windows. Los elementos eliminados de Outlook se almacenan en la carpeta Elementos eliminados, y se pueden recuperar hasta que se vacíe la carpeta o se purguen.

Recuerda: Las carpetas predeterminadas son Bandeja de entrada, Bandeja de salida, Elementos enviados, Elementos eliminados, Correo no deseado y Borradores.

Autoarchivar y herramientas de buzón
Autoarchivar (AutoArchive) es una función de Outlook que mueve automáticamente los elementos antiguos (correos, tareas, citas) a una carpeta de archivo, liberando espacio en el buzón principal. Se configura desde Archivo > Opciones > Avanzadas > Configuración de Autoarchivar, donde se define la frecuencia (por defecto cada 14 días), la antigüedad de los elementos a archivar (por defecto 6 meses), y la ubicación del archivo (archivo .pst o carpeta de Exchange). También se puede configurar por carpeta mediante Propiedades de carpeta > Autoarchivar. Las herramientas de buzón incluyen: Limpiar buzón (desde Archivo > Información > Herramientas de limpieza), que permite vaciar la carpeta Elementos eliminados, archivar elementos antiguos, y ver el tamaño del buzón. Otra herramienta es la Bandeja de entrada de limpieza (Mailbox Cleanup), que ayuda a eliminar mensajes grandes o antiguos. En Exchange Online, el administrador puede establecer cuotas de buzón (por ejemplo, 50 GB para usuarios estándar), y al superar el límite, se activa el archivado automático o se bloquea el envío.

Matiz: No confundir Autoarchivar con Archivo manual. Autoarchivar es automático y se configura por tiempo, mientras que el archivo manual se hace arrastrando elementos a la carpeta Archivo o usando la opción Archivo > Información > Herramientas de limpieza.

Recuerda: Autoarchivar mueve elementos antiguos a un archivo .pst o carpeta de Exchange, configurable desde Opciones > Avanzadas.

Las pestañas de la cinta en el módulo Correo
En el módulo Correo de Outlook 365, la cinta de opciones muestra varias pestañas contextuales y fijas. Las principales son:
- Inicio: Contiene grupos como Nuevo (Nuevo correo, Nuevos elementos), Responder (Responder, Responder a todos, Reenviar), Eliminar (Eliminar, Archivar), Responder con reunión, Movimientos (Mover, Reglas), Etiquetas (Categorizar, Marcar como no leído), Buscar (Búsqueda), y Favoritos.
- Enviar/Recibir: Grupos como Enviar y recibir (Enviar/Recibir todas las carpetas, Enviar todo), Preferencias (Trabajar sin conexión, Mostrar estado de conexión), y Servidor (Descargar encabezados, Liberar espacio).
- Carpeta: Grupos como Nuevo (Nueva carpeta, Nueva carpeta de búsqueda), Acciones (Mover carpeta, Copiar carpeta, Eliminar carpeta), Propiedades (Propiedades de carpeta, Tamaño de carpeta), y Limpiar (Limpiar carpeta, Vaciar carpeta).
- Vista: Grupos como Vista actual (Cambiar vista, Restablecer vista), Organizar (Conversaciones, Panel de lectura, Panel de tareas), Diseño (Panel de navegación, Barra de tareas), y Ventana (Nueva ventana, Abrir en ventana nueva).
- Pestañas contextuales: Aparecen al seleccionar un mensaje, como Mensaje (con opciones de formato, adjuntos, firmas) o Insertar (para tablas, imágenes, vínculos).
Además, la pestaña Archivo ofrece opciones de configuración, impresión y administración de cuentas.

Matiz: No confundir la pestaña Inicio con la pestaña Mensaje. La pestaña Inicio es fija y contiene comandos generales, mientras que Mensaje es contextual y aparece al redacto al seleccionar un mensaje en la bandeja de entrada, ofreciendo opciones específicas para la redacción o gestión del elemento seleccionado.

Recuerda: La pestaña Inicio es la principal para gestionar correos, mientras que Enviar/Recibir controla la sincronización y Carpeta administra las carpetas del buzón.

La bandeja de entrada prioritaria
La bandeja de entrada prioritaria (Focused Inbox) es una funcionalidad de Outlook 365 que separa automáticamente los mensajes en dos pestañas: Prioritaria (Focused) y Otros (Other). Los mensajes considerados importantes por el sistema (basados en el historial de interacciones, remitentes frecuentes y reglas de aprendizaje automático) se muestran en la pestaña Prioritaria, mientras que los mensajes de menor relevancia (boletines, notificaciones automáticas, correos de remitentes desconocidos) se envían a la pestaña Otros. El usuario puede entrenar el sistema moviendo manualmente mensajes de una pestaña a otra, lo que ajusta el modelo de aprendizaje. Esta función se activa desde Vista > Mostrar bandeja de entrada prioritaria. En cuentas de Exchange, la bandeja de entrada prioritaria se sincroniza con el servidor, por lo que la configuración se aplica en todos los dispositivos. Es importante destacar que esta función no elimina mensajes, solo los clasifica, y se puede desactivar en cualquier momento.

Matiz: No confundir la bandeja de entrada prioritaria con las reglas de mensaje. Las reglas son acciones definidas por el usuario (mover, eliminar, reenviar), mientras que la bandeja prioritaria es una clasificación automática basada en aprendizaje automático.

Recuerda: La bandeja de entrada prioritaria tiene dos pestañas: Prioritaria y Otros, y se entrena moviendo mensajes manualmente.

## Ficha `sub_div_003` — Epígrafe 1
<!-- hash:4a0a883dada6 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_003 · ingesta: 2026-12-13T22:55:08.034973 -->

El panel de lectura
El panel de lectura (Reading Pane) es una ventana que muestra el contenido del mensaje seleccionado sin necesidad de abrirlo en una ventana independiente. Se puede configurar desde Vista > Panel de lectura, con tres opciones: Derecha (aparece a la derecha del panel de navegación), Abajo (debajo de la lista de mensajes) y Desactivado (oculto). El panel de lectura permite previsualizar el cuerpo del mensaje, los adjuntos (con opción de abrirlos o guardarlos), y las opciones de respuesta rápida (Responder, Reenviar, Eliminar). También muestra información del encabezado (remitente, destinatarios, fecha). En Outlook 365, el panel de lectura incluye la funcionalidad de Respuestas sugeridas (Suggested Replies) para mensajes breves, y la vista previa de imágenes y vínculos. Es posible marcar mensajes como leídos o no leídos desde el panel, y usar la tecla de espacio para desplazarse. La configuración del panel de lectura se ajusta en Archivo > Opciones > Correo > Panel de lectura.

Matiz: No confundir el panel de lectura con la vista previa de mensajes en la lista. El panel de lectura muestra el contenido completo del mensaje, mientras que la vista previa en la lista solo muestra las primeras líneas.

Recuerda: El panel de lectura se configura en tres posiciones: Derecha, Abajo o Desactivado, y permite previsualizar y gestionar mensajes sin abrirlos.

El calendario de Outlook
El calendario de Outlook 365 es un módulo integrado que permite gestionar citas, reuniones, eventos y recordatorios. Se accede desde el panel de navegación o mediante el acceso directo Ctrl+2. Las vistas principales son: Día, Semana laboral, Semana, Mes y Vista de programación (Schedule View). Las citas son eventos personales que no requieren invitados, mientras que las reuniones incluyen invitados y requieren confirmación. Los eventos pueden ser de un día completo o de varios días. El calendario se sincroniza con Exchange Online, permitiendo compartir calendarios con otros usuarios (con permisos de lectura, escritura o delegación). Las funcionalidades incluyen: crear citas recurrentes, establecer recordatorios (por defecto 15 minutos antes), añadir ubicación y descripción, y usar la función de Sugerencias de reunión (Meeting Suggestions) para encontrar horarios comunes. También se integra con Microsoft Teams para reuniones virtuales. La configuración del calendario se ajusta desde Archivo > Opciones > Calendario, donde se definen horas laborables, zona horaria y días festivos.

Matiz: No confundir una cita con una reunión. Una cita es personal y no tiene invitados, mientras que una reunión incluye invitados y requiere respuesta.

Recuerda: El calendario de Outlook tiene vistas Día, Semana, Mes y Programación, y permite crear citas, reuniones y eventos recurrentes.

Vistas y formato condicional
Las vistas en Outlook 365 permiten cambiar la forma en que se muestran los elementos (correos, contactos, tareas) en el panel de listas. En el módulo Correo, las vistas predefinidas incluyen: Compacto (Compact), Simple (Single), Vista previa (Preview), y Lista (List). Se pueden personalizar desde Vista > Vista actual > Cambiar vista, o creando vistas nuevas desde Vista > Vista actual > Administrar vistas. El formato condicional (Conditional Formatting) es una herramienta que aplica formato automático (color de fuente, estilo, tamaño) a los mensajes que cumplen ciertas condiciones, como remitente, destinatario, asunto o categoría. Se configura desde Vista > Vista actual > Configuración de vista > Formato condicional. Por ejemplo, se puede configurar que los mensajes del jefe aparezcan en rojo y negrita, o que los mensajes con alta prioridad tengan fondo amarillo. El formato condicional se aplica solo a la vista actual y se puede desactivar temporalmente.

Matiz: No confundir el formato condicional con las reglas de mensaje. El formato condicional solo cambia la apariencia visual en la lista, mientras que las reglas realizan acciones como mover, eliminar o reenviar mensajes.

Recuerda: Las vistas personalizan la presentación de los elementos, y el formato condicional aplica colores y estilos automáticos según condiciones definidas por el usuario.

## Ficha `sub_div_004` — Epígrafe 2
<!-- hash:fefc671a7d80 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_004 · ingesta: 2026-12-13T22:55:08.034973 -->

Epígrafe 2 — Enviar, recibir, responder y reenviar mensajes. Creación de mensajes

Recibir mensajes
La recepción de mensajes en Outlook 365 se realiza automáticamente mediante la sincronización con el servidor de correo. En cuentas de Exchange, los mensajes llegan en tiempo real gracias al protocolo MAPI/HTTP, que mantiene una conexión persistente. En cuentas IMAP o POP3, la recepción se produce al enviar/recibir manualmente (F9) o según la programación definida en Enviar/Recibir > Grupos de envío/recepción. Los mensajes nuevos aparecen en la Bandeja de entrada, y se muestran en negrita si no han sido leídos. Outlook 365 ofrece notificaciones visuales (icono en la barra de tareas) y sonoras (configurables en Archivo > Opciones > Correo > Llegada de mensajes). También se puede configurar la descarga de encabezados únicamente (en cuentas IMAP) para ahorrar ancho de banda. La recepción puede verse afectada por reglas de mensaje que muevan automáticamente los correos a otras carpetas, o por el filtro de correo no deseado.

Matiz: No confundir la recepción automática en Exchange (tiempo real) con la recepción programada en IMAP/POP3 (cada cierto tiempo).

Recuerda: Los mensajes nuevos se muestran en negrita en la Bandeja de entrada, y se pueden configurar notificaciones visuales y sonoras.

Crear y enviar un mensaje nuevo
Para crear un mensaje nuevo en Outlook 365, se utiliza el botón Nuevo correo (Ctrl+N) en la pestaña Inicio, o desde Archivo > Nuevo > Mensaje de correo. Se abre una ventana de redacción con los campos: Para (destinatario principal), CC (copia carbón), CCO (copia carbón oculta, accesible desde Opciones > CCO), y Asunto. El cuerpo del mensaje se escribe en el área de edición, que por defecto usa formato HTML. Se pueden aplicar formato de texto (negrita, cursiva, subrayado, color, tamaño) usando la cinta de opciones de la pestaña Mensaje. También se pueden insertar tablas, imágenes, vínculos, símbolos y firmas. Antes de enviar, se puede usar el corrector ortográfico (F7) y la comprobación automática de errores. El botón Enviar (Ctrl+Enter) envía el mensaje al servidor SMTP, que lo entrega al destinatario. En cuentas de Exchange, el mensaje se guarda automáticamente en la carpeta Elementos enviados.

Matiz: No confundir el campo CC con CCO. En CC, todos los destinatarios ven la dirección del otro; en CCO, los destinatarios no ven las direcciones ocultas, pero el remitente sí las ve.

Recuerda: Para crear un mensaje nuevo se usa Ctrl+N, y para enviarlo Ctrl+Enter. El mensaje se guarda en Elementos enviados automáticamente.

Adjuntar archivos a un mensaje
Los archivos adjuntos se añaden a un mensaje desde la pestaña Mensaje > grupo Incluir > Adjuntar archivo, o arrastrando archivos desde el Explorador de Windows al cuerpo del mensaje. Outlook 365 permite adjuntar archivos locales, archivos de OneDrive (compartiendo un vínculo en lugar del archivo físico), o archivos de SharePoint. Al adjuntar un archivo de OneDrive, se puede elegir entre Enviar como vínculo (comparte un enlace con permisos) o Enviar como copia (adjunta el archivo físico). El tamaño máximo de los adjuntos depende de la configuración del servidor; en Exchange Online, el límite por defecto es de 25 MB por mensaje, aunque se puede aumentar hasta 150 MB con configuración administrativa. Para archivos grandes, se recomienda usar OneDrive o SharePoint. Los adjuntos se muestran en la línea de asunto o en el cuerpo del mensaje, y se pueden comprimir en un archivo ZIP antes de adjuntar para reducir el tamaño.

Matiz: No confundir adjuntar un archivo local con adjuntar un vínculo de OneDrive. El archivo local se envía como copia, mientras que el vínculo de OneDrive permite colaboración en tiempo real.

Recuerda: El límite de tamaño de adjuntos en Exchange Online es de 25 MB por defecto, y se pueden adjuntar archivos de OneDrive como vínculos.

Prioridad, firma, plantillas y herramientas de redacción
En la redacción de un mensaje, se pueden configurar varias opciones:
- Prioridad: Se establece desde Mensaje > Etiquetas > Prioridad alta o Prioridad baja. Los mensajes con prioridad alta muestran un icono de exclamación rojo, y los de baja una flecha azul hacia abajo. No afecta la entrega, solo la notificación visual.
- Firma: Se crea desde Archivo > Opciones > Correo > Firmas. Puede incluir texto, imágenes, logotipos, vínculos y tarjetas de presentación (vCard). Se puede asignar una firma predeterminada para nuevos mensajes y para respuestas/reenvíos.
- Plantillas: Son mensajes predefinidos que se guardan como archivos .oft (Outlook Template). Se crean redactando un mensaje y guardándolo como plantilla (Archivo > Guardar como > Plantilla de Outlook). Para usarlas, se selecciona Nuevos elementos > Más elementos > Elegir formulario > Plantillas de usuario.
- Herramientas de redacción: Incluyen el corrector ortográfico (F7), el diccionario de sinónimos (Thesaurus), el contador de palabras, y la opción de comprobación automática al enviar (Archivo > Opciones > Correo > Ortografía y autocorrección).

Matiz: No confundir la prioridad del mensaje con la importancia. En Outlook, prioridad y importancia son sinónimos, y solo afectan a la visualización, no a la entrega.

Recuerda: Las firmas se configuran en Opciones > Correo > Firmas, y las plantillas se guardan como archivos .oft.

Opciones de entrega: seguimiento, votación y más opciones
Las opciones de entrega se configuran desde la ventana de redacción, en Mensaje > grupo Opciones > Más opciones (o desde la pestaña Opciones si está visible). Las principales son:
- Solicitar confirmación de lectura: Notifica al remitente cuando el destinatario abre el mensaje. No es obligatorio que el destinatario la envíe (puede rechazarla).
- Solicitar confirmación de entrega: Notifica cuando el mensaje llega al servidor del destinatario. Solo funciona en Exchange.
- Opciones de votación: Permite añadir botones de votación (Aprobar/Rechazar, Sí/No, o personalizados) para encuestas rápidas. Las respuestas se reciben como mensajes de correo.
- Respuestas automáticas: Se configuran desde Archivo > Información > Respuestas automáticas (fuera de la oficina), y envían respuestas predefinidas a los remitentes.
- Opciones de entrega adicionales: Incluyen No entregar antes (retrasar la entrega hasta una fecha/hora), Caducidad (el mensaje se elimina después de una fecha), y Categorías (asignar colores para clasificar).

Matiz: No confundir confirmación de lectura con confirmación de entrega. La confirmación de lectura indica que el destinatario abrió el mensaje, mientras que la de entrega indica que llegó al servidor.

Recuerda: Las opciones de votación permiten encuestas rápidas, y las confirmaciones de lectura y entrega se solicitan desde Más opciones.

Enviar el mensaje
El envío del mensaje se realiza pulsando el botón Enviar (Ctrl+Enter). El mensaje se mueve a la Bandeja de salida (Outbox) y luego se envía al servidor SMTP. En cuentas de Exchange, el envío es inmediato si hay conexión; si no, el mensaje permanece en la Bandeja de salida hasta que se restablezca la conexión. Se puede configurar el envío diferido desde Opciones de entrega > No entregar antes. También se puede cancelar el envío si el mensaje aún está en la Bandeja de salida (abriendo el mensaje y cerrando sin guardar). Una vez enviado, el mensaje se copia en Elementos enviados. Outlook 365 permite guardar una copia en una carpeta diferente mediante reglas o configurando Opciones de correo > Guardar mensajes enviados en una carpeta específica. El envío puede fallar por problemas de conexión, buzón lleno, o dirección incorrecta, generando un mensaje de error en la Bandeja de entrada.

Matiz: No confundir la Bandeja de salida con Elementos enviados. La Bandeja de salida contiene mensajes pendientes de enviar, mientras que Elementos enviados contiene los ya enviados.

Recuerda: El envío se realiza con Ctrl+Enter, y los mensajes pendientes están en la Bandeja de salida.

## Ficha `sub_div_005` — Epígrafe 2
<!-- hash:8e9c2ecd5ad6 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_005 · ingesta: 2026-12-13T22:55:08.034973 -->

La ficha Inicio: grupos y comandos destacados
La ficha Inicio en el módulo Correo de Outlook 365 contiene los siguientes grupos y comandos destacados:
- Nuevo: Nuevo correo (Ctrl+N), Nuevos elementos (cita, reunión, contacto, tarea), Nuevo correo con sonido.
- Responder: Responder (Ctrl+R), Responder a todos (Ctrl+Mayús+R), Reenviar (Ctrl+F), Responder con reunión.
- Eliminar: Eliminar (Supr), Archivar (Backspace), Limpiar (elimina mensajes del remitente), Ignorar (mueve el mensaje y sus respuestas a Elementos eliminados).
- Responder con reunión: Crea una reunión con el remitente del mensaje seleccionado.
- Movimientos: Mover (a otra carpeta), Reglas (crear regla a partir del mensaje), Acciones (marcar como no leído, marcar como leído, categorizar).
- Etiquetas: Categorizar (asignar categoría de color), Marcar como no leído (Ctrl+U), Marcar como leído (Ctrl+Q), Marcar como completado.
- Buscar: Cuadro de búsqueda (Ctrl+E), Búsqueda actual (muestra herramientas de búsqueda), Cerrar búsqueda.
- Favoritos: Acceso rápido a carpetas favoritas (se añaden desde el panel de navegación).

Matiz: No confundir el comando Archivar (Backspace) con Eliminar (Supr). Archivar mueve el mensaje a la carpeta Archivo, mientras que Eliminar lo mueve a Elementos eliminados.

Recuerda: Los comandos clave son Responder (Ctrl+R), Reenviar (Ctrl+F), Eliminar (Supr) y Archivar (Backspace).

Responder a un mensaje
Para responder a un mensaje, se selecciona el mensajey se pulsa Responder (Ctrl+R) para responder solo al remitente, o Responder a todos (Ctrl+Mayús+R) para responder al remitente y a todos los destinatarios de los campos Para y CC. Se abre una ventana de redacción con el asunto precedido por "RE:" (del latín "Res", asunto) y el cuerpo del mensaje original incluido (citado) por defecto, aunque se puede configurar para no incluir el original desde Archivo > Opciones > Correo > Al responder mensajes. La respuesta se envía al remitente original, y se añade automáticamente al hilo de conversación. En Outlook 365, se puede responder desde el panel de lectura sin abrir una ventana completa, usando el botón Responder en la parte superior del panel. También se puede cambiar el formato de la respuesta (HTML, texto plano o texto enriquecido) desde la pestaña Mensaje. Las respuestas se guardan en la carpeta Elementos enviados.

Matiz: No confundir Responder con Responder a todos. Responder solo envía al remitente, mientras que Responder a todos envía al remitente y a todos los destinatarios visibles (Para y CC), pero no a los de CCO.

Recuerda: Responder se usa con Ctrl+R, y Responder a todos con Ctrl+Mayús+R. El asunto se precede con "RE:".

Reenviar un mensaje
Reenviar un mensaje (Ctrl+F) permite enviar una copia del mensaje original a uno o varios destinatarios nuevos. Se abre una ventana de redacción con el asunto precedido por "RV:" (Reenviado) o "FW:" (Forward) y el cuerpo del mensaje original incluido. Se pueden añadir nuevos destinatarios en los campos Para, CC o CCO, y se puede modificar el cuerpo del mensaje original o añadir comentarios. El mensaje reenviado incluye todos los adjuntos originales, a menos que se eliminen manualmente. Outlook 365 permite reenviar como archivo adjunto (desde el menú contextual o la pestaña Mensaje > Reenviar como adjunto), lo que envía el mensaje original como un archivo .msg incrustado. También se puede reenviar un mensaje desde el panel de lectura. Los mensajes reenviados se guardan en Elementos enviados.

Matiz: No confundir Reenviar con Responder. Reenviar envía una copia a nuevos destinatarios, mientras que Responder envía al remitente original. Además, Reenviar añade "RV:" o "FW:" al asunto, mientras que Responder añade "RE:".

Recuerda: Reenviar se usa con Ctrl+F, y se puede reenviar como adjunto desde el menú contextual.

Menú contextual de un correo electrónico
El menú contextual de un correo electrónico se abre al hacer clic derecho sobre un mensaje en la lista de la Bandeja de entrada. Las opciones principales incluyen:
- Abrir: Abre el mensaje en una ventana independiente.
- Responder, Responder a todos, Reenviar: Acciones de respuesta y reenvío.
- Eliminar: Mueve a Elementos eliminados.
- Archivar: Mueve a la carpeta Archivo.
- Marcar como leído / Marcar como no leído: Cambia el estado de lectura.
- Categorizar: Asigna una categoría de color.
- Marcar como completado: Marca el mensaje como tarea completada.
- Mover: Mueve a otra carpeta o a una carpeta de regla.
- Reglas: Crear regla a partir del mensaje (por remitente, asunto, etc.).
- Ignorar: Mueve el mensaje y sus respuestas a Elementos eliminados.
- Encontrar mensajes relacionados: Busca mensajes del mismo remitente o conversación.
- Propiedades: Muestra las propiedades del mensaje (tamaño, fecha, etc.).
- Imprimir: Imprime el mensaje.
- Asignar tarea: Crea una tarea a partir del mensaje.

Matiz: No confundir la opción Ignorar con Eliminar. Ignorar elimina el mensaje y todas las respuestas futuras del mismo hilo, mientras que Eliminar solo elimina el mensaje seleccionado.

Recuerda: El menú contextual ofrece acceso rápido a Responder, Reenviar, Eliminar, Archivar, Categorizar y Reglas.

Respuestas automáticas y respuestas sugeridas
Las respuestas automáticas (fuera de la oficina) se configuran desde Archivo > Información > Respuestas automáticas. Permiten enviar un mensaje predefinido a los remitentes durante un período específico (por ejemplo, vacaciones). Se puede configurar un mensaje diferente para remitentes internos (dentro de la organización) y externos (fuera de la organización). También se puede establecer una fecha de inicio y fin, y la opción de enviar respuestas solo una vez a cada remitente. Las respuestas sugeridas (Suggested Replies) son una funcionalidad de inteligencia artificial en Outlook 365 que sugiere respuestas breves (como "Sí", "Gracias", "Lo revisaré") para mensajes que requieren una respuesta rápida. Aparecen en la parte superior del panel de lectura al seleccionar un mensaje. Se pueden aceptar con un clic, y la respuesta se envía automáticamente. Esta función se activa desde Archivo > Opciones > Correo > Respuestas sugeridas.

Matiz: No confundir las respuestas automáticas con las reglas de mensaje. Las respuestas automáticas envían una respuesta predefinida, mientras que las reglas realizan acciones como mover o eliminar mensajes.

Recuerda: Las respuestas automáticas se configuran en Archivo > Información, y las respuestas sugeridas son sugerencias de IA para respuestas rápidas.

Grupos de envío y recepción
Los grupos de envío y recepción (Send/Receive Groups) se configuran desde Enviar/Recibir > Grupos de envío/recepción > Definir grupos de envío/recepción. Permiten agrupar cuentas de correo y carpetas para sincronizarlas de forma independiente. Por defecto, existe el grupo "Todas las cuentas" que sincroniza todas las cuentas configuradas. Se pueden crear grupos personalizados para sincronizar solo ciertas cuentas o carpetas, y establecer la frecuencia de sincronización (por ejemplo, cada 5 minutos). También se puede configurar la sincronización al iniciar Outlook, al salir, o manualmente. En cuentas IMAP, se puede elegir descargar solo encabezados o mensajes completos. Los grupos de envío y recepción son especialmente útiles para usuarios con múltiples cuentas de correo, ya que permiten priorizar la sincronización de cuentas importantes.

Matiz: No confundir los grupos de envío y recepción con las reglas de mensaje. Los grupos controlan la sincronización, mientras que las reglas gestionan los mensajes ya recibidos.

Recuerda: Los grupos de envío y recepción se definen desde Enviar/Recibir, y permiten sincronizar cuentas y carpetas de forma independiente.

Búsqueda en Outlook
La búsqueda en Outlook 365 se realiza desde el cuadro de búsqueda en la parte superior de la lista de mensajes (Ctrl+E). Permite buscar por palabras clave en el asunto, cuerpo, remitente, destinatarios, adjuntos, etc. Los resultados se muestran en una vista de búsqueda, con herramientas adicionales en la pestaña Buscar (que aparece al activar la búsqueda). Las opciones de búsqueda incluyen:
- Búsqueda instantánea: Muestra resultados mientras se escribe.
- Filtros de búsqueda: Por remitente (De), destinatario (Para), asunto, fecha (Hoy, Esta semana, Este mes), categoría, importancia, adjuntos, etc.
- Búsqueda avanzada: Desde la pestaña Buscar > Herramientas de búsqueda > Búsqueda avanzada, permite combinar múltiples criterios (por ejemplo, mensajes de un remitente específico con adjuntos y de una fecha concreta).
- Carpetas de búsqueda: Son carpetas virtuales que guardan los resultados de una búsqueda para acceso rápido (por ejemplo, "Mensajes sin leer" o "Mensajes grandes").
La búsqueda indexa los mensajes locales y del servidor (en Exchange Online) para obtener resultados rápidos.

Matiz: No confundir la búsqueda instantánea con la búsqueda avanzada. La búsqueda instantánea es rápida y simple, mientras que la avanzada permite combinar múltiples criterios.

Recuerda: La búsqueda se activa con Ctrl+E, y se pueden usar filtros por remitente, fecha, categoría, etc.

## Ficha `sub_div_006` — Epígrafe 2
<!-- hash:560a77110c1b · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_006 · ingesta: 2026-12-13T22:55:08.034973 -->

Conversaciones
La vista de conversaciones (Conversation View) agrupa los mensajes relacionados (original, respuestas y reenvíos) en un solo hilo, facilitando el seguimiento de discusiones. Se activa desde Vista > Mostrar como conversaciones. Al activarla, los mensajes se agrupan por asunto, y se muestra el número de mensajes en el hilo. Se puede expandir o contraer el hilo para ver los mensajes individuales. Las conversaciones se ordenan por el mensaje más reciente. Outlook 365 permite ignorar una conversación (Ignorar), lo que mueve todos los mensajes actuales y futuros del hilo a Elementos eliminados. También se puede limpiar la conversación (Limpiar), que elimina los mensajes redundantes (por ejemplo, respuestas que ya no aportan información). La vista de conversaciones se puede desactivar para ver los mensajes de forma individual.

Matiz: No confundir la vista de conversaciones con las carpetas de búsqueda. Las conversaciones agrupan mensajes relacionados por asunto, mientras que las carpetas de búsqueda muestran resultados de una búsqueda guardada.

Recuerda: La vista de conversaciones se activa desde Vista > Mostrar como conversaciones, y permite ignorar o limpiar hilos completos.

Recuperar un mensaje enviado
La función Recuperar un mensaje enviado (Recall) permite eliminar o reemplazar un mensaje que ya ha sido enviado, siempre que el destinatario no lo haya abierto aún. Solo funciona en cuentas de Exchange (Exchange Online o Exchange Server) y dentro de la misma organización. Para recuperar un mensaje, se abre el mensaje en Elementos enviados, se selecciona Mensaje > Acciones > Recuperar este mensaje. Se puede elegir entre Eliminar copias no leídas del mensaje o Eliminar copias no leídas y reemplazar con un nuevo mensaje. Si el destinatario ya ha abierto el mensaje, la recuperación falla y se recibe un informe de error. También se puede recuperar un mensaje desde el menú contextual del mensaje en Elementos enviados. La recuperación no es posible si el destinatario tiene una cuenta de correo externa (Gmail, Yahoo, etc.).

Matiz: No confundir Recuperar un mensaje con Deshacer envío (Undo Send). Deshacer envío es una función que retrasa el envío unos segundos para permitir cancelarlo, mientras que Recuperar actúa sobre mensajes ya enviados.

Recuerda: La recuperación de mensajes solo funciona en Exchange y dentro de la misma organización, y requiere que el destinatario no haya abierto el mensaje.

Filtro de correo no deseado (spam)
El filtro de correo no deseado (Junk Email Filter) en Outlook 365 clasifica automáticamente los mensajes sospechosos como correo no deseado y los mueve a la carpeta Correo no deseado (Junk Email). Se configura desde Inicio > Eliminar > Correo no deseado > Opciones de correo no deseado. Las opciones incluyen:
- Sin filtro automático: No se filtra nada.
- Bajo: Solo los mensajes más obvios se mueven a Correo no deseado.
- Alto: Se filtran más mensajes, pero puede haber falsos positivos.
- Listas seguras: Se pueden añadir remitentes o dominios a la Lista de remitentes seguros (Safe Senders) para que nunca se filtren.
- Lista de destinatarios seguros: Para direcciones de correo propias.
- Lista de remitentes bloqueados: Para bloquear remitentes específicos.
- Notificaciones: Se puede configurar para que los mensajes de remitentes seguros no se filtren.
El filtro también incluye la opción de Bloquear remitente desde el menú contextual de un mensaje. En Exchange Online, el administrador puede configurar políticas antispam adicionales (como EOP, Exchange Online Protection).

Matiz: No confundir el filtro de correo no deseado con las reglas de mensaje. El filtro es automático y basado en análisis de contenido, mientras que las reglas son acciones definidas por el usuario.

Recuerda: El filtro de correo no deseado se configura desde Inicio > Correo no deseado > Opciones, y permite listas seguras y bloqueadas.

## Ficha `sub_div_007` — Epígrafe 3
<!-- hash:8d3c9550e4ad · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_007 · ingesta: 2026-12-13T22:55:08.034973 -->

Epígrafe 3 — Reglas de mensaje. Libreta de direcciones

Reglas de mensaje: concepto y utilidad
Las reglas de mensaje (Rules) en Outlook 365 son automatizaciones que permiten gestionar los mensajes de correo electrónico de forma automática, basándose en condiciones definidas por el usuario. Se utilizan para organizar la bandeja de entrada, priorizar mensajes, mover correos a carpetas específicas, reenviar mensajes, eliminar spam, o enviar respuestas automáticas (aunque estas últimas se configuran mejor con Respuestas automáticas). Las reglas se aplican tanto a mensajes entrantes como salientes, y se ejecutan en el servidor (para cuentas de Exchange) o en el cliente (para cuentas IMAP/POP3). Las reglas del lado del servidor se ejecutan incluso si Outlook está cerrado, mientras que las reglas del cliente solo se ejecutan cuando Outlook está abierto. En Exchange Online, las reglas se almacenan en el buzón del servidor.

Matiz: No confundir las reglas de mensaje con el filtro de correo no deseado. Las reglas son personalizables por el usuario, mientras que el filtro antispam es automático y basado en análisis de contenido.

Recuerda: Las reglas de mensaje automatizan acciones como mover, eliminar, reenviar o responder a mensajes según condiciones definidas.

Categorías de reglas
Las reglas de mensaje se clasifican en dos categorías principales: reglas de organización (Organize Rules) y reglas de notificación (Notification Rules). Dentro de Outlook, las reglas se dividen en:
- Reglas de mensajes entrantes: Se aplican cuando llega un mensaje a la Bandeja de entrada. Ejemplos: mover mensajes de un remitente a una carpeta, reenviar mensajes con ciertas palabras en el asunto, eliminar mensajes de un dominio.
- Reglas de mensajes salientes: Se aplican cuando se envía un mensaje. Ejemplos: copiar mensajes enviados a una carpeta, solicitar confirmación de lectura para ciertos destinatarios.
- Reglas de alerta: Muestran una notificación en pantalla cuando se recibe un mensaje que cumple condiciones específicas.
- Reglas de servidor: Se ejecutan en el servidor Exchange y funcionan incluso si Outlook está cerrado. Son más limitadas que las reglas del cliente.
- Reglas del cliente: Se ejecutan en el equipo local y solo funcionan cuando Outlook está abierto. Pueden realizar acciones más complejas (como reproducir un sonido).

Matiz: No confundir las reglas del servidor con las del cliente. Las reglas del servidor se ejecutan siempre, mientras que las del cliente solo cuando Outlook está abierto.

Recuerda: Las reglas pueden ser entrantes, salientes, de alerta, de servidor o de cliente, según su ámbito y ejecución.

Los tres componentes de una regla
Toda regla de mensaje en Outlook se compone de tres elementos esenciales:
1. Condiciones (Conditions): Son los criterios que deben cumplirse para que la regla se ejecute. Ejemplos: el remitente es una persona específica, el asunto contiene ciertas palabras, el mensaje tiene adjuntos, la importancia es alta, el mensaje fue enviado a un grupo de distribución. Se pueden combinar múltiples condiciones con operadores lógicos (Y, O).
2. Acciones (Actions): Son las operaciones que se realizan cuando se cumplen las condiciones. Ejemplos: mover el mensaje a una carpeta, copiarlo a una carpeta, eliminarlo, reenviarlo a un destinatario, marcarlo como leído, asignar una categoría, mostrar una alerta.
3. Excepciones (Exceptions): Son condiciones que, si se cumplen, evitan que la regla se ejecute aunque se cumplan las condiciones principales. Ejemplos: excepto si el remitente está en la lista de remitentes seguros, excepto si el mensaje tiene una categoría específica, excepto si el mensaje fue enviado solo a mí.

Matiz: No confundir las excepciones con condiciones negativas. Las excepciones son condiciones que anulan la regla, mientras que las condiciones negativas (como "el remitente no es...") se pueden incluir en las condiciones mismas.

Recuerda: Toda regla tiene condiciones (qué debe cumplirse), acciones (qué hacer) y excepciones (cuándo no aplicar la regla).

Crear una regla con el asistente
Para crear una regla en Outlook 365, se utiliza el Asistente para reglas (Rules Wizard), accesible desde Inicio > Movimientos > Reglas > Administrar reglas y alertas. El proceso guiado consta de varios pasos:
1. Seleccionar una plantilla: Se puede partir de una plantilla predefinida (por ejemplo, "Mover mensajes de alguien a una carpeta") o crear una regla en blanco.
2. Elegir condiciones: Se seleccionan una o varias condiciones de una lista (remitente, asunto, destinatario, etc.). Se pueden añadir condiciones adicionales con el botón "Más condiciones".
3. Elegir acciones: Se seleccionan las acciones a realizar (mover, copiar, eliminar, reenviar, etc.). Se pueden añadir múltiples acciones.
4. Añadir excepciones: Opcionalmente, se añaden excepciones para evitar la regla en ciertos casos.
5. Nombrar la regla: Se asigna un nombre descriptivo y se elige si se aplica a mensajes existentes en la Bandeja de entrada.
6. Finalizar: Se revisa el resumen de la regla y se activa.
También se puede crear una regla rápidamente desde un mensaje seleccionado: menú contextual > Reglas > Crear regla, que abre un asistente simplificado con condiciones predefinidas (remitente, asunto, destinatario).

Matiz: No confundir el Asistente para reglas con la creación de reglas desde el menú contextual. El asistente completo ofrece más opciones, mientras que el contextual es más rápido y limitado.

Recuerda: El Asistente para reglas se abre desde Inicio > Reglas > Administrar reglas y alertas, y guía paso a paso en la creación.

Administrar reglas: orden, activar, modificar
La administración de reglas se realiza desde Inicio > Movimientos > Reglas > Administrar reglas y alertas, en la pestaña Reglas de correo electrónico. Las opciones incluyen:
- Orden de las reglas: Las reglas se ejecutan en el orden en que aparecen en la lista. Se pueden mover hacia arriba o abajo usando los botones Subir y Bajar. Si dos reglas entran en conflicto, la primera en la lista tiene prioridad.
- Activar/Desactivar: Cada regla tiene una casilla de verificación. Desmarcarla desactiva la regla sin eliminarla.
- Modificar: Seleccionar una regla y hacer clic en Cambiar regla para modificar condiciones, acciones o excepciones.
- Eliminar: Seleccionar una regla y hacer clic en Eliminar.
- Copiar: Duplicar una regla para crear una variante.
- Ejecutar reglas ahora: Permite aplicar reglas a mensajes ya existentes en una carpeta específica.
- Opciones de regla: Se puede configurar si la regla se aplica a mensajes entrantes, salientes, o ambos, y si se ejecuta en el servidor o en el cliente.

Matiz: No confundir el orden de las reglas con la prioridad de las condiciones. El orden determina qué regla se ejecuta primero, y si una regla mueve un mensaje, las reglas posteriores no se aplicarán a ese mensaje.

Recuerda: Las reglas se ordenan de arriba abajo, y se pueden activar, desactivar, modificar o eliminar desde Administrar reglas y alertas.

Configuración de la cuenta y delegado de acceso
La configuración de la cuenta en Outlook 365 se gestiona desde Archivo > Información > Configuración de la cuenta > Configuración de la cuenta. Aquí se pueden añadir, eliminar o modificar cuentas de correo, cambiar la configuración del servidor (nombres de servidor, puertos, métodos de autenticación), y configurar la sincronización. Para cuentas de Exchange, la configuración es automática mediante Autodiscover. El delegado de acceso (Delegate Access) permite a otro usuario (delegado) gestionar el buzón de correo, calendario, contactos y tareas del propietario. Se configura desde Archivo > Información > Configuración de la cuenta > Delegar acceso. Se pueden asignar permisos específicos (por ejemplo, solo calendario, o correo completo) y definir si el delegado puede ver elementos privados. El delegado puede enviar mensajes en nombre del propietario (con la indicación "en nombre de") o como el propietario (si tiene permisos de envío como). Esta función es común en la Administración para secretarios o asistentes.

Matiz: No confundir el delegado de acceso con el permiso de compartir carpetas. El delegado tiene permisos más amplios y puede enviar mensajes en nombre del propietario, mientras que compartir carpetas solo permite ver o editar elementos.

Recuerda: El delegado de acceso se configura desde Archivo > Información > Configuración de la cuenta > Delegar acceso, y permite gestionar el buzón de otro usuario.

## Ficha `sub_div_008` — Epígrafe 3
<!-- hash:61e7b8e26475 · fuente: Copia de Temario AGE/bloque_06/tema_07/sub_div_008 · ingesta: 2026-12-13T22:55:08.034973 -->

La libreta de direcciones
La libreta de direcciones (Address Book) en Outlook 365 es un directorio que almacena direcciones de correo electrónico y otra información de contacto. Se accede desde Inicio > Buscar > Libreta de direcciones (Ctrl+Mayús+B). Contiene varias listas de direcciones:
- Lista global de direcciones (GAL): Es el directorio de toda la organización, gestionado por Exchange Online o Active Directory. Incluye usuarios, grupos de distribución y recursos (salas, equipos).
- Libreta de direcciones de Outlook: Contiene los contactos personales del usuario, almacenados en la carpeta Contactos.
- Libretas de direcciones adicionales: Como la libreta de direcciones de terceros (por ejemplo, LDAP) o libretas de direcciones de Internet.
La libreta de direcciones se utiliza al escribir un mensaje (campo Para, CC, CCO) para buscar destinatarios. También permite ver propiedades de los contactos (cargo, teléfono, departamento). Se puede configurar el orden de las listas desde Archivo > Opciones > Contactos > Libretas de direcciones.

Matiz: No confundir la libreta de direcciones con la carpeta Contactos. La libreta de direcciones es un directorio que incluye la GAL y los contactos personales, mientras que la carpeta Contactos es solo una parte de ella.

Recuerda: La libreta de direcciones se abre con Ctrl+Mayús+B, e incluye la GAL (organización) y los contactos personales.

Contactos: crear, editar e importar/exportar
Los contactos en Outlook 365 se gestionan desde el módulo Contactos (Ctrl+3). Para crear un contacto nuevo, se usa Inicio > Nuevo contacto (Ctrl+N). Se abre un formulario con campos como Nombre completo, Cargo, Empresa, Dirección de correo, Teléfono, Dirección postal, Notas, y foto. Se pueden añadir múltiples direcciones de correo y teléfonos. Para editar un contacto, se abre y se modifican los campos. La importación y exportación de contactos se realiza desde Archivo > Abrir y exportar > Importar/Exportar. Se puede importar desde archivos CSV (valores separados por comas), archivos PST (Outlook Data File), vCard (archivos .vcf), o desde otras aplicaciones (como Excel). La exportación permite guardar contactos en formato CSV, PST o vCard. También se pueden sincronizar contactos con dispositivos móviles mediante Exchange ActiveSync. En la Administración, es común importar listados de empleados desde archivos CSV generados por recursos humanos.

Matiz: No confundir un contacto con un grupo de contactos. Un contacto es una persona individual, mientras que un grupo de contactos es una lista de múltiples contactos.

Recuerda: Los contactos se crean con Ctrl+N en el módulo Contactos, y se importan/exportan desde Archivo > Abrir y exportar > Importar/Exportar.

Grupos de contactos (listas de distribución)
Los grupos de contactos (anteriormente llamados listas de distribución) permiten agrupar varios contactos en una sola entidad para enviar correos a todos ellos simultáneamente. Se crean desde el módulo Contactos > Inicio > Nuevo grupo de contactos (Ctrl+Mayús+L). Se asigna un nombre al grupo y se añaden miembros desde la libreta de direcciones, contactos existentes, o introduciendo direcciones manualmente. Los grupos pueden incluir tanto contactos individuales como otros grupos de contactos (anidamiento). Al enviar un correo al grupo, cada miembro recibe el mensaje individualmente. Los grupos de contactos se almacenan en la carpeta Contactos y se sincronizan con Exchange. En la Administración, se usan para enviar comunicados a departamentos, equipos de proyecto o listas de correo internas. También se pueden crear grupos de distribución en Exchange Online (desde el Centro de administración de Exchange) que aparecen en la GAL.

Matiz: No confundir un grupo de contactos de Outlook con un grupo de distribución de Exchange. El grupo de contactos es personal y solo visible para el usuario, mientras que el grupo de distribución es corporativo y visible en la GAL.

Recuerda: Los grupos de contactos se crean con Ctrl+Mayús+L en el módulo Contactos, y permiten enviar correos a múltiples destinatarios a la vez.

Vistas en el módulo Contactos
El módulo Contactos de Outlook 365 ofrece varias vistas predefinidas para visualizar los contactos, accesibles desde Vista > Vista actual. Las vistas principales son:
- Tarjetas de visita (Business Cards): Muestra los contactos como tarjetas visuales con nombre, cargo, empresa y foto.
- Tarjetas (Cards): Similar a tarjetas de visita, pero más compacto.
- Lista de direcciones (Address Cards): Muestra los contactos en formato de lista con detalles básicos.
- Lista (List): Vista de tabla con columnas personalizables (nombre, correo, teléfono, empresa).
- Teléfono (Phone): Muestra los contactos ordenados por número de teléfono.
- Categoría (By Category): Agrupa los contactos por categoría de color.
- Empresa (By Company): Agrupa por empresa.
- Ubicación (By Location): Agrupa por ubicación geográfica.
- Seguimiento (Follow Up): Muestra contactos con tareas pendientes.
Se pueden personalizar las vistas añadiendo o eliminando columnas, y crear vistas nuevas desde Vista > Vista actual > Administrar vistas. También se puede aplicar formato condicional a los contactos (por ejemplo, resaltar en rojo los contactos de una empresa específica).

Matiz: No confundir la vista Tarjetas de visita con la vista Lista. Tarjetas de visita es visual y muestra fotos, mientras que Lista es tabular y más adecuada para ordenar por columnas.

Recuerda: Las vistas en Contactos incluyen Tarjetas de visita, Lista, Teléfono, Categoría y Empresa, entre otras.

Combinación de correspondencia desde Outlook
La combinación de correspondencia (Mail Merge) desde Outlook permite enviar correos personalizados a una lista de destinatarios utilizando datos de contactos de Outlook o de una fuente externa (Excel, Access). Se inicia desde Contactos > Inicio > Combinar correspondencia. El asistente guía en los pasos:
1. Seleccionar los contactos de origen (pueden ser todos los contactos, una carpeta específica, o una selección manual).
2. Elegir el tipo de documento: Puede ser una carta, un mensaje de correo electrónico, etiquetas o sobres.
3. Seleccionar el documento de plantilla: Se puede usar una plantilla de Word existente o crear una nueva.
4. Insertar campos de combinación: En Word, se insertan campos como Nombre, Apellido, Empresa, etc., desde la pestaña Correspondencia.
5. Vista previa y finalización: Se previsualizan los resultados y se completa la combinación, enviando los correos directamente desde Outlook.
Esta función es útil en la Administración para enviar notificaciones masivas personalizadas, como citaciones o comunicados oficiales.

Matiz: No confundir la combinación de correspondencia con el envío masivo de correos desde un grupo de contactos. La combinación permite personalizar cada mensaje con datos del destinatario, mientras que el grupo de contactos envía el mismo mensaje a todos.

Recuerda: La combinación de correspondencia se inicia desde Contactos > Combinar correspondencia, y permite enviar correos personalizados usando Word como editor.

Métodos abreviados de teclado habituales en Outlook
Outlook 365 cuenta con numerosos métodos abreviados de teclado para agilizar las tareas. Los más habituales en el contexto de la oposición son:
- Ctrl+N: Nuevo correo (en Correo), Nuevo contacto (en Contactos), Nueva cita (en Calendario).
- Ctrl+Mayús+M: Nuevo mensaje de correo (alternativa).
- Ctrl+R: Responder al remitente.
- Ctrl+Mayús+R: Responder a todos.
- Ctrl+F: Reenviar un mensaje.
- Ctrl+Enter: Enviar el mensaje redactado.
- Ctrl+E: Ir al cuadro de búsqueda.
- Ctrl+Mayús+B: Abrir la libreta de direcciones.
- Ctrl+Mayús+L: Nuevo grupo de contactos.
- Ctrl+U: Marcar mensaje como no leído.
- Ctrl+Q: Marcar mensaje como leído.
- Supr: Eliminar mensaje (mover a Elementos eliminados).
- Backspace: Archivar mensaje.
- Ctrl+Mayús+V: Mover mensaje a otra carpeta.
- Ctrl+1: Ir al módulo Correo.
- Ctrl+2: Ir al módulo Calendario.
- Ctrl+3: Ir al módulo Contactos.
- Ctrl+4: Ir al módulo Tareas.
- F9: Enviar y recibir todas las cuentas.
- F7: Corrector ortográfico.
- Ctrl+Z: Deshacer la última acción.
- Ctrl+Y: Ir a una carpeta (abre el cuadro de diálogo Ir a carpeta).

Matiz: No confundir Ctrl+R (Responder) con Ctrl+F (Reenviar). Ctrl+R responde al remitente, mientras que Ctrl+F reenvía el mensaje a nuevos destinatarios.

Recuerda: Los métodos abreviados más importantes son Ctrl+N (nuevo), Ctrl+R (responder), Ctrl+F (reenviar), Ctrl+Enter (enviar) y Ctrl+E (buscar).
