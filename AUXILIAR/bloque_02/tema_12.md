# Internet. Funcionalidades básicas de los navegadores web. Asistentes de inteligencia artificial en el puesto de trabajo. Uso responsable y riesgos.

- Oposición: **AUXILIAR** · bloque: `bloque_02` (Actividad Administrativa y Ofimática) · tema: `tema_12`
- Publicado: sí · fichas: 12

## Ficha `sub_div_001` — Epígrafe 1
<!-- hash:cdefe70f2f2f · fuente: - · ingesta: - -->

Epígrafe 1 — La Red Internet: origen, evolución y estado actual

Concepto de Internet

Internet es una red global de redes de computadoras interconectadas que utilizan el conjunto de protocolos TCP/IP para comunicarse entre sí. Se trata de una infraestructura de telecomunicaciones descentralizada que permite el intercambio de datos, voz y vídeo entre millones de dispositivos en todo el mundo. A diferencia de una red privada, Internet es de acceso público y no pertenece a ninguna entidad única, sino que está gestionada por múltiples organizaciones, empresas y gobiernos que cooperan bajo estándares abiertos. El término proviene de la contracción del inglés "Interconnected Networks". Desde un punto de vista técnico, Internet es una red de conmutación de paquetes donde la información se divide en datagramas que viajan de forma independiente hasta su destino, donde se reensamblan. Este concepto es fundamental para entender su robustez y escalabilidad.

Matiz: No debe confundirse Internet con la World Wide Web (WWW). Internet es la infraestructura de red subyacente, mientras que la Web es un servicio que funciona sobre ella, basado en HTTP y HTML. La Web es solo uno de los muchos servicios que ofrece Internet, junto con el correo electrónico, la transferencia de archivos (FTP) o la mensajería instantánea.

Recuerda: Internet = red de redes. Web = servicio sobre Internet.

Historia: de ARPANET a la web actual

El origen de Internet se sitúa en la década de 1960, cuando el Departamento de Defensa de Estados Unidos, a través de su agencia ARPA (Advanced Research Projects Agency), desarrolló ARPANET. En 1969 se estableció la primera conexión entre la Universidad de California en Los Ángeles (UCLA) y el Stanford Research Institute (SRI). ARPANET utilizaba la conmutación de paquetes, una innovación clave. En 1972 se introdujo el correo electrónico. En 1974, Vint Cerf y Bob Kahn publicaron el diseño del protocolo TCP/IP, que se convirtió en el estándar en 1983, fecha considerada como el nacimiento de Internet moderno. En 1989, Tim Berners-Lee, trabajando en el CERN, propuso el sistema de hipertexto que daría lugar a la World Wide Web. En 1991 se puso en línea el primer sitio web. En 1993, el navegador Mosaic popularizó la web gráfica. A partir de 1995, Internet se comercializó masivamente, dando paso a la burbuja de las puntocom (1997-2001) y posteriormente a la Web 2.0 (redes sociales, blogs) y la Web 3.0 (semántica, inteligencia artificial). Hoy en día, Internet es una infraestructura crítica global.

Matiz: ARPANET no se "apagó" cuando nació Internet. ARPANET fue desmantelada en 1990, pero su tecnología y principios evolucionaron en la Internet que conocemos. El primer mensaje enviado por ARPANET fue "LOGIN", pero solo llegaron las dos primeras letras ("LO") antes de que el sistema colapsara.

Recuerda: 1969 (ARPANET), 1983 (TCP/IP obligatorio), 1991 (primera web).

Estado actual: usuarios y jerarquía de operadores

En la actualidad, Internet cuenta con más de 5.500 millones de usuarios (aproximadamente el 68% de la población mundial, según datos de 2024). La jerarquía de operadores se organiza en tres niveles principales. En el nivel 1 (Tier 1) se encuentran los grandes operadores de red troncal (backbone), como Level 3, CenturyLink o Deutsche Telekom, que no pagan por tránsito a nadie y se interconectan mediante acuerdos de peering. En el nivel 2 (Tier 2) están los ISP nacionales o regionales que pagan tránsito a los Tier 1 pero también tienen acuerdos de peering con otros operadores. En el nivel 3 (Tier 3) se sitúan los ISP locales que compran tránsito exclusivamente a operadores de nivel superior. Además, existen los IXP (Internet Exchange Points), puntos de intercambio de tráfico donde los operadores se conectan directamente para reducir costes y latencia. España cuenta con ESpanix, el principal IXP nacional, con sede en Madrid.

Matiz: No todos los ISP son iguales. Un ISP de nivel 1 no necesita comprar tránsito a nadie, mientras que uno de nivel 3 depende completamente de operadores superiores. Los grandes proveedores de contenido (Google, Netflix) también se conectan directamente a los IXP para mejorar la velocidad.

Recuerda: Tier 1 (sin coste de tránsito), Tier 2 (pagan tránsito pero tienen peering), Tier 3 (solo pagan tránsito).

El W3C y la accesibilidad web

El World Wide Web Consortium (W3C) es una comunidad internacional fundada por Tim Berners-Lee en 1994, cuyo objetivo es desarrollar estándares web abiertos para garantizar el crecimiento a largo plazo de la Web. El W3C no es un organismo de estandarización oficial, sino un consorcio donde empresas, universidades y organizaciones colaboran para crear recomendaciones técnicas. Sus estándares más conocidos son HTML, CSS, XML, SVG y WCAG (Pautas de Accesibilidad al Contenido Web). La accesibilidad web (WCAG) busca que los sitios web sean utilizables por personas con discapacidades (visuales, auditivas, motoras o cognitivas). Las WCAG se organizan en cuatro principios: Perceptible, Operable, Comprensible y Robusto (POUR). Existen tres niveles de conformidad: A (mínimo), AA (intermedio, el más exigido legalmente) y AAA (máximo). En España, el Real Decreto 1112/2018 transpone la Directiva Europea de Accesibilidad, obligando a las administraciones públicas a cumplir con el nivel AA.

Matiz: El W3C no "obliga" a nadie a cumplir sus estándares, pero sus recomendaciones son adoptadas globalmente. La accesibilidad no solo beneficia a personas con discapacidad, sino que mejora la usabilidad general (por ejemplo, textos con buen contraste benefician a todos).

Recuerda: W3C = estándares web. WCAG = accesibilidad (niveles A, AA, AAA).

Surface Web, Deep Web y Dark Web

La Surface Web (Web Superficial) es la parte de la Web indexada por los motores de búsqueda tradicionales (Google, Bing). Representa aproximadamente el 4-10% del total de la información disponible en Internet. La Deep Web (Web Profunda) es todo el contenido no indexado por los buscadores convencionales, como bases de datos académicas, intranets corporativas, correo electrónico privado, o páginas protegidas por contraseña. Constituye la mayor parte de la Web (90-96%). La Dark Web (Web Oscura) es un subconjunto de la Deep Web que requiere software específico para acceder, como Tor (The Onion Router), I2P o Freenet. En la Dark Web, las direcciones terminan en .onion y el tráfico se enruta a través de múltiples nodos cifrados para garantizar el anonimato. Aunque se asocia con actividades ilegales (mercados negros, ciberdelincuencia), también tiene usos legítimos (periodistas en regímenes opresivos, denunciantes, activistas).

Matiz: La Deep Web no es ilegal per se. Acceder a tu correo electrónico o a una base de datos académica es Deep Web. La Dark Web sí puede albergar contenido ilegal, pero no toda la Dark Web es ilegal. Tor fue desarrollado originalmente por la Marina de EE.UU. para comunicaciones seguras.

Recuerda: Surface Web (indexada), Deep Web (no indexada, legal), Dark Web (no indexada, requiere software especial, anónima).

El protocolo TCP/IP

TCP/IP (Transmission Control Protocol / Internet Protocol) es el conjunto de protocolos fundamentales de Internet. Fue desarrollado por Vint Cerf y Bob Kahn en la década de 1970 y adoptado como estándar militar en 1983. Se organiza en cuatro capas: Capa de Aplicación (HTTP, FTP, SMTP), Capa de Transporte (TCP, UDP), Capa de Internet (IP, ICMP) y Capa de Acceso a Red (Ethernet, WiFi). El protocolo IP se encarga del direccionamiento y enrutamiento de los paquetes, asignando a cada dispositivo una dirección IP única. TCP proporciona una conexión fiable y orientada a la conexión, asegurando que los paquetes lleguen en orden y sin errores, mediante el uso de acuses de recibo y retransmisiones. UDP (User Datagram Protocol), en cambio, es no orientado a conexión y no garantiza la entrega, siendo más rápido y usado para streaming o videollamadas. La versión actual de IP es IPv4 (32 bits, 4.300 millones de direcciones) y su sucesor IPv6 (128 bits, 340 sextillones de direcciones).

Matiz: TCP y UDP son protocolos de la capa de transporte, pero no son intercambiables. TCP es fiable pero más lento; UDP es rápido pero no fiable. Las aplicaciones eligen uno u otro según sus necesidades (ej: web usa TCP, VoIP usa UDP).

Recuerda: TCP/IP = 4 capas. TCP = fiable, orientado a conexión. UDP = rápido, no fiable.

Direcciones IP: IPv4 e IPv6

## Ficha `sub_div_002` — Epígrafe 1
<!-- hash:894ee9cca349 · fuente: - · ingesta: - -->

Una dirección IP es un identificador numérico único que se asigna a cada dispositivo conectado a una red IP. IPv4 utiliza direcciones de 32 bits, representadas como cuatro números decimales separados por puntos (ej: 192.168.1.1). Teóricamente permite 2^32 direcciones (aproximadamente 4.294.967.296), pero muchas están reservadas (redes privadas, multidifusión, etc.). Debido al agotamiento de direcciones IPv4 (el último bloque se asignó en 2011), se desarrolló IPv6, con direcciones de 128 bits, representadas como ocho grupos de cuatro dígitos hexadecimales separados por dos puntos (ej: 2001:0db8:85a3:0000:0000:8a2e:0370:7334). IPv6 ofrece 2^128 direcciones (340 sextillones), además de mejoras en seguridad (IPsec integrado), autoconfiguración (SLAAC) y eliminación de NAT. La transición a IPv6 es gradual y coexiste con IPv4 mediante técnicas como doble pila (dual stack) o túneles. En España, los principales ISP ya ofrecen IPv6 a sus clientes.

Matiz: IPv4 y IPv6 no son compatibles entre sí. Un dispositivo con solo IPv4 no puede comunicarse directamente con uno con solo IPv6 sin un mecanismo de traducción. Las direcciones IPv4 privadas (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) no son enrutables en Internet.

Recuerda: IPv4 = 32 bits, 4 octetos. IPv6 = 128 bits, 8 grupos hexadecimales. IPv6 elimina la necesidad de NAT.

El sistema DNS y los dominios

El Sistema de Nombres de Dominio (DNS, Domain Name System) es un sistema jerárquico y descentralizado que traduce nombres de dominio legibles por humanos (ej: www.ejemplo.es) en direcciones IP numéricas (ej: 93.184.216.34). Funciona como la "agenda telefónica" de Internet. La jerarquía comienza en la raíz (root), gestionada por 13 servidores raíz (operados por organizaciones como ICANN, Verisign, etc.). Debajo están los dominios de primer nivel (TLD), que pueden ser genéricos (gTLD: .com, .org, .net) o de código de país (ccTLD: .es, .fr, .uk). Luego vienen los dominios de segundo nivel (ej: ejemplo.es) y subdominios (ej: www.ejemplo.es). El proceso de resolución DNS implica que el cliente consulta a un servidor DNS recursivo (normalmente del ISP), que a su vez consulta a los servidores raíz, TLD y autoritativos hasta obtener la IP. Las consultas se almacenan en caché para acelerar el proceso. En España, el dominio .es está gestionado por Red.es.

Matiz: El DNS no solo traduce nombres a IP, sino que también puede hacer lo contrario (resolución inversa). Los servidores DNS raíz no almacenan todos los dominios, solo saben dónde están los servidores de los TLD. Un fallo en el DNS puede dejar inaccesible toda Internet aunque las redes funcionen.

Recuerda: DNS = traduce nombres a IP. Jerarquía: raíz -> TLD -> dominio -> subdominio.

La URL y los protocolos HTTP/HTTPS

Una URL (Uniform Resource Locator) es una cadena de caracteres que identifica de manera única un recurso en Internet. Su estructura general es: esquema://dominio:puerto/ruta?query#fragmento. Por ejemplo, en https://www.ejemplo.es:443/pagina.html?id=1#seccion, el esquema es https, el dominio es www.ejemplo.es, el puerto es 443 (por defecto), la ruta es /pagina.html, la query es id=1 y el fragmento es seccion. HTTP (Hypertext Transfer Protocol) es el protocolo de aplicación utilizado para la transferencia de páginas web. Funciona sobre TCP, normalmente en el puerto 80. Es un protocolo sin estado (stateless), lo que significa que cada petición es independiente. HTTPS (HTTP Secure) es la versión segura, que utiliza TLS (Transport Layer Security) para cifrar la comunicación, operando en el puerto 443. HTTPS garantiza confidencialidad (cifrado), integridad (no alteración) y autenticación (mediante certificados digitales emitidos por autoridades de certificación). Hoy en día, HTTPS es obligatorio para sitios que manejan datos sensibles y Google lo penaliza en el ranking de búsqueda.

Matiz: HTTP y HTTPS no son protocolos diferentes; HTTPS es HTTP sobre TLS. El puerto no es obligatorio en la URL si se usa el puerto por defecto (80 para HTTP, 443 para HTTPS). El fragmento (#) no se envía al servidor, solo lo procesa el navegador.

Recuerda: URL = localizador de recursos. HTTP = puerto 80, sin cifrar. HTTPS = puerto 443, cifrado con TLS.

Lenguajes de la web: HTML, CSS, XML y JavaScript

HTML (HyperText Markup Language) es el lenguaje de marcado estándar para crear páginas web. Define la estructura y el contenido mediante etiquetas (tags) como <h1>, <p>, <a>, <img>. La versión actual es HTML5, que introduce elementos semánticos (<header>, <nav>, <article>) y soporte nativo para audio y vídeo. CSS (Cascading Style Sheets) es un lenguaje de hojas de estilo que controla la presentación visual de los documentos HTML (colores, fuentes, diseño). La versión actual es CSS3, que permite animaciones, transiciones y diseño responsive mediante Flexbox y Grid. XML (eXtensible Markup Language) es un lenguaje de marcado genérico diseñado para almacenar y transportar datos, no para presentarlos. Es extensible, lo que significa que el usuario define sus propias etiquetas. Se usa en RSS, SOAP, y configuración de aplicaciones. JavaScript es un lenguaje de programación interpretado que se ejecuta en el navegador del cliente. Permite crear interactividad (menús desplegables, validación de formularios, animaciones). No debe confundirse con Java. JavaScript es esencial para el desarrollo web moderno, junto con frameworks como React, Angular o Vue.js.

Matiz: HTML define la estructura, CSS el estilo, JavaScript el comportamiento. XML no es un sustituto de HTML; tienen propósitos diferentes. JavaScript no tiene relación con Java, más allá de un nombre similar por razones de marketing.

Recuerda: HTML (estructura), CSS (diseño), JavaScript (interactividad), XML (datos).

Protocolos adicionales

Además de HTTP/HTTPS, existen otros protocolos importantes en Internet. FTP (File Transfer Protocol) se usa para transferir archivos entre equipos, en los puertos 20 (datos) y 21 (control). Su versión segura es FTPS o SFTP (sobre SSH). SMTP (Simple Mail Transfer Protocol) es el protocolo estándar para el envío de correo electrónico, usando el puerto 25 (o 587 para envío autenticado). POP3 (Post Office Protocol v3) y IMAP (Internet Message Access Protocol) se usan para la recepción de correo, en los puertos 110 y 143 respectivamente (sus versiones seguras en 995 y 993). SSH (Secure Shell) permite acceso remoto seguro a sistemas, en el puerto 22. Telnet es su predecesor no seguro (puerto 23). DHCP (Dynamic Host Configuration Protocol) asigna automáticamente direcciones IP a los dispositivos de una red (puertos 67/68). SNMP (Simple Network Management Protocol) se usa para la gestión y monitorización de dispositivos de red (puertos 161/162). DNS, aunque ya tratado, también es un protocolo que opera en el puerto 53.

Matiz: FTP envía las credenciales en texto plano, por loplano, por lo que no es seguro. SFTP (SSH File Transfer Protocol) no es lo mismo que FTPS; SFTP utiliza el protocolo SSH, mientras que FTPS añade una capa TLS sobre FTP. IMAP mantiene los correos en el servidor, permitiendo acceso desde múltiples dispositivos, mientras que POP3 los descarga y elimina del servidor por defecto.

Matiz: No debe confundirse el puerto de envío de correo (SMTP, puerto 25 o 587) con el de recepción (POP3/IMAP, puertos 110/143). Muchos ISP bloquean el puerto 25 para evitar spam, obligando a usar el puerto 587 con autenticación.

Recuerda: FTP (transferencia de archivos, puertos 20/21), SMTP (envío de correo, puerto 25), POP3 (recepción, puerto 110), IMAP (recepción, puerto 143), SSH (acceso remoto seguro, puerto 22), DHCP (asignación IP, puertos 67/68).

## Ficha `sub_div_003` — Epígrafe 2
<!-- hash:0fc3af0b881d · fuente: - · ingesta: - -->

Epígrafe 2 — Conceptos elementales sobre protocolos y servicios en Internet

Hardware de red: elementos físicos

El hardware de red comprende todos los dispositivos físicos necesarios para la interconexión de equipos y la transmisión de datos. El router es el dispositivo que interconecta redes diferentes, generalmente la red local con Internet, y realiza funciones de enrutamiento y NAT (Network Address Translation). El switch (conmutador) conecta dispositivos dentro de una misma red local, utilizando direcciones MAC para reenviar tramas de datos de forma eficiente. El hub (concentrador) es un dispositivo más simple que replica todas las señales recibidas a todos los puertos, siendo menos eficiente que el switch y prácticamente obsoleto. El módem (modulador-demodulador) convierte señales digitales en analógicas para su transmisión por líneas telefónicas (DSL) o por cable (fibra óptica, cable coaxial). El punto de acceso (Access Point, AP) permite la conexión inalámbrica de dispositivos a una red cableada. Las tarjetas de red (NIC, Network Interface Card) son los adaptadores que permiten a un equipo conectarse a la red, ya sea Ethernet (cable RJ-45) o WiFi. Los cables más comunes son el par trenzado (categorías 5e, 6, 6a, 7) y la fibra óptica (monomodo y multimodo). Los repetidores y amplificadores WiFi extienden el alcance de la señal inalámbrica.

Matiz: Un router no es lo mismo que un switch. El router opera en la capa 3 (IP) y conecta redes diferentes; el switch opera en la capa 2 (MAC) y conecta dispositivos dentro de la misma red. Muchos routers domésticos integran switch, punto de acceso y módem en un solo dispositivo.

Recuerda: Router (capa 3, conecta redes), Switch (capa 2, conecta dispositivos en LAN), Módem (convierte señal digital/analógica).

El ISP: proveedor de servicios de Internet

Un ISP (Internet Service Provider) es una empresa u organización que ofrece servicios de acceso a Internet a particulares, empresas y otras entidades. Los ISP proporcionan la conexión física (mediante fibra óptica, ADSL, cable, satélite, etc.) y los servicios asociados (direcciones IP, DNS, correo electrónico, alojamiento web). En España, los principales ISP son Movistar, Orange, Vodafone, MásMóvil (Yoigo, Pepephone) y Digi. Los ISP se clasifican según su nivel en la jerarquía de Internet (Tier 1, 2 o 3). Además del acceso a Internet, muchos ISP ofrecen servicios de valor añadido como telefonía fija, televisión por IP (IPTV) y almacenamiento en la nube. La relación entre el usuario y el ISP se regula mediante un contrato de servicio que especifica la velocidad contratada (generalmente en términos de "hasta" cierta velocidad), el límite de datos (si existe) y las condiciones de uso. En España, la CNMC (Comisión Nacional de los Mercados y la Competencia) regula el sector y vela por la competencia y los derechos de los usuarios.

Matiz: La velocidad que anuncia el ISP suele ser la velocidad de bajada (download). La velocidad de subida (upload) suele ser menor, especialmente en conexiones asimétricas como ADSL. La velocidad real puede verse afectada por la congestión de la red, la distancia a la central o la calidad del cableado.

Recuerda: ISP = proveedor de acceso a Internet. Velocidad de bajada y subida pueden ser diferentes.

Conexiones fijas a Internet

Las conexiones fijas a Internet son aquellas que requieren una instalación física y proporcionan acceso desde una ubicación determinada. Los principales tipos son: ADSL (Asymmetric Digital Subscriber Line), que utiliza el par de cobre de la línea telefónica, con velocidades de hasta 20 Mbps (descarga) y 1 Mbps (subida), siendo muy sensible a la distancia de la central. La fibra óptica hasta el hogar (FTTH, Fiber To The Home) es la tecnología predominante en España, con velocidades simétricas de hasta 1 Gbps o más (10 Gbps en despliegues recientes), utilizando cables de fibra óptica que llegan directamente a la vivienda. El cable (HFC, Hybrid Fiber Coaxial) utiliza una combinación de fibra óptica y cable coaxial, ofreciendo velocidades de hasta 1 Gbps (compartidas con otros usuarios en el mismo nodo). El satélite (como Starlink o Hispasat) proporciona acceso en zonas rurales o aisladas, con latencias altas (600 ms o más en geoestacionario, 20-40 ms en órbita baja) y velocidades variables. La conexión por línea eléctrica (PLC, Power Line Communication) utiliza el cableado eléctrico del hogar, pero es menos común y tiene limitaciones de velocidad y estabilidad.

Matiz: La fibra óptica es simétrica (misma velocidad de subida y bajada), mientras que ADSL y cable suelen ser asimétricos. La velocidad de la fibra no se degrada con la distancia, a diferencia del ADSL. El satélite geoestacionario tiene alta latencia, no apto para juegos online o videollamadas.

Recuerda: Fibra (simétrica, alta velocidad), ADSL (asimétrica, limitado por distancia), Cable (compartido, asimétrico), Satélite (alta latencia, cobertura global).

Conexiones móviles a Internet

Las conexiones móviles a Internet utilizan redes de telefonía celular para proporcionar acceso desde cualquier lugar dentro del área de cobertura. Las generaciones principales son: 2G (GPRS/EDGE), con velocidades de hasta 384 Kbps, prácticamente obsoleta para datos. 3G (UMTS/HSPA+), con velocidades de hasta 42 Mbps, aún utilizada en zonas sin cobertura 4G. 4G (LTE/LTE-Advanced), con velocidades teóricas de hasta 300 Mbps (LTE) o 1 Gbps (LTE-A), es la tecnología más extendida actualmente. 5G, la quinta generación, ofrece velocidades de hasta 10 Gbps, latencias inferiores a 1 ms y capacidad para conectar un gran número de dispositivos IoT. Se divide en tres bandas: baja (cobertura amplia, velocidad moderada), media (equilibrio) y alta (ondas milimétricas, alta velocidad pero corto alcance). Además, existen las conexiones por satélite móvil (como Iridium o Globalstar) para zonas sin cobertura terrestre. Las conexiones móviles utilizan tarjetas SIM (Subscriber Identity Module) para identificar al usuario en la red. La tecnología de agregación de portadoras (Carrier Aggregation) permite combinar varias bandas para aumentar la velocidad.

Matiz: 5G no es solo más velocidad; también ofrece menor latencia (crítico para vehículos autónomos o cirugía remota) y mayor densidad de dispositivos. No todas las frecuencias 5G son iguales; las ondas milimétricas (mmWave) tienen muy poco alcance y penetran mal los edificios.

Recuerda: 4G (LTE, hasta 300 Mbps), 5G (hasta 10 Gbps, latencia <1 ms). Las generaciones anteriores (2G, 3G) están en desuso.

Clasificación de redes

Las redes de computadoras se clasifican según su alcance geográfico y tamaño. PAN (Personal Area Network) cubre un área muy reducida, típicamente el entorno de una persona (unos metros), usando tecnologías como Bluetooth o USB. LAN (Local Area Network) abarca un área limitada como una oficina, un edificio o un campus universitario, con alta velocidad y baja latencia, generalmente usando Ethernet o WiFi. CAN (Campus Area Network) interconecta varias LAN dentro de un campus (universidad, empresa grande). MAN (Metropolitan Area Network) cubre una ciudad o área metropolitana, con velocidades intermedias, a menudo utilizando fibra óptica. WAN (Wide Area Network) se extiende sobre grandes distancias geográficas (países, continentes), como Internet mismo, con velocidades variables y mayor latencia. También existen clasificaciones por topología (estrella, bus, anillo, malla), por medio de transmisión (cableada, inalámbrica) o por relación funcional (cliente-servidor, peer-to-peer). Las redes privadas virtuales (VPN) crean un túnel cifrado sobre una red pública, permitiendo acceso remoto seguro.

Matiz: Una WAN no es necesariamente pública; una empresa puede tener su propia WAN privada (por ejemplo, mediante líneas alquiladas). Internet es la WAN pública por excelencia. La clasificación por tamaño es orientativa; no hay límites estrictos entre PAN, LAN, MAN y WAN.

Recuerda: PAN (personal), LAN (local), MAN (metropolitana), WAN (amplia). Internet es una WAN global.

Internet, Intranet y Extranet

Internet es la red pública global que interconecta redes de todo el mundo, accesible por cualquier persona con conexión. Una Intranet es una red privada que utiliza tecnologías de Internet (TCP/IP, HTTP, navegadores) pero está restringida al ámbito interno de una organización (empresa, administración pública). Solo los empleados o miembros autorizados pueden acceder, generalmente mediante autenticación. La Intranet se usa para compartir documentos, aplicaciones internas, comunicaciones y recursos corporativos. Una Extranet es una extensión de la Intranet que permite el acceso controlado a usuarios externos autorizados, como proveedores, clientes o socios comerciales. Se utiliza para colaboración interempresarial, gestión de pedidos o acceso a bases de datos compartidas. La diferencia clave es el nivel de acceso: Internet es pública, Intranet es privada interna, Extranet es privada con acceso externo limitado. Todas ellas pueden usar las mismas tecnologías subyacentes (web, correo, FTP), pero difieren en el control de acceso y el ámbito de uso.

## Ficha `sub_div_004` — Epígrafe 2
<!-- hash:95fc6e0c54a4 · fuente: - · ingesta: - -->

Matiz: Una Intranet no es lo mismo que una página web interna. La Intranet puede incluir múltiples servicios (correo, bases de datos, aplicaciones), no solo una web. Una Extranet no es una red separada, sino un acceso controlado a recursos de la Intranet desde fuera.

Recuerda: Internet (pública), Intranet (privada interna), Extranet (privada con acceso externo autorizado).

Herramientas de diagnóstico: ipconfig, ping y tracert

Estas herramientas de línea de comandos permiten diagnosticar problemas de conectividad en redes TCP/IP. ipconfig (en Windows) o ifconfig (en Linux/macOS) muestra la configuración de red del equipo: dirección IP, máscara de subred, puerta de enlace predeterminada, servidores DNS, dirección MAC, etc. El comando ipconfig /release libera la dirección IP actual, e ipconfig /renew solicita una nueva al servidor DHCP. ping envía paquetes ICMP Echo Request a una dirección IP o nombre de dominio y espera una respuesta (Echo Reply). Mide el tiempo de ida y vuelta (RTT, Round Trip Time) y la pérdida de paquetes. Sirve para verificar si un host remoto es accesible y la latencia de la conexión. tracert (en Windows) o traceroute (en Linux/macOS) muestra la ruta que siguen los paquetes hasta un destino, listando cada salto (router intermedio) con su dirección IP y el tiempo de respuesta. Permite identificar dónde se produce un fallo o un aumento de latencia. Otras herramientas útiles son nslookup (consulta DNS), netstat (estadísticas de conexiones) y pathping (combina ping y tracert con análisis de pérdida de paquetes por salto).

Matiz: ping no siempre funciona si el host destino bloquea las respuestas ICMP (por seguridad). tracert puede no mostrar todos los saltos si algún router no responde a ICMP. ipconfig solo muestra la configuración local, no la de otros dispositivos.

Recuerda: ipconfig (configuración local), ping (conectividad y latencia), tracert (ruta de paquetes).

Principales servicios de Internet

Internet ofrece una amplia gama de servicios más allá de la Web. El correo electrónico (e-mail) permite el intercambio de mensajes mediante protocolos SMTP (envío), POP3 e IMAP (recepción). La transferencia de archivos (FTP/SFTP) permite subir y descargar archivos de servidores remotos. La mensajería instantánea (WhatsApp, Telegram, Signal) ofrece comunicación en tiempo real. Las redes sociales (Facebook, Twitter/X, Instagram, LinkedIn) permiten la interacción social y el intercambio de contenido. El streaming de audio y vídeo (YouTube, Netflix, Spotify) distribuye contenido multimedia en tiempo real. La telefonía IP (VoIP, Voice over IP) permite llamadas de voz sobre Internet (Skype, Zoom, WhatsApp). El acceso remoto (SSH, RDP, VNC) permite controlar equipos de forma remota. Los servicios en la nube (cloud computing) ofrecen almacenamiento (Google Drive, Dropbox), procesamiento (AWS, Azure) y software como servicio (SaaS, como Office 365). Los foros y grupos de noticias (Usenet) permiten debates temáticos. Los juegos en línea (MMORPG, e-sports) utilizan Internet para la interacción multijugador.

Matiz: No todos los servicios de Internet son accesibles desde un navegador web. Por ejemplo, FTP requiere un cliente específico, y la mensajería instantánea usa sus propios protocolos. La Web es solo uno de los muchos servicios que ofrece Internet.

Recuerda: Internet ofrece múltiples servicios: correo, FTP, mensajería, streaming, VoIP, cloud, etc. La Web es un servicio más.

Buscadores web

Un buscador web (motor de búsqueda) es un sistema informático que indexa páginas web y permite a los usuarios encontrar información mediante palabras clave. Los principales buscadores son Google (con más del 90% de cuota de mercado global), Bing (Microsoft), Yahoo!, DuckDuckGo (centrado en la privacidad) y Baidu (dominante en China). El funcionamiento de un buscador se basa en tres procesos: rastreo (crawling), donde un programa automatizado (araña o crawler) recorre la web siguiendo enlaces; indexación (indexing), donde el contenido de las páginas se almacena en una base de datos gigante; y recuperación (ranking), donde un algoritmo (como PageRank de Google) ordena los resultados según relevancia y autoridad. Los buscadores utilizan operadores de búsqueda avanzada (comillas para frases exactas, site: para limitar a un dominio, filetype: para tipos de archivo). La optimización para motores de búsqueda (SEO, Search Engine Optimization) son técnicas para mejorar la posición de una página en los resultados. Los buscadores también ofrecen búsqueda de imágenes, vídeos, noticias y mapas.

Matiz: No todos los buscadores indexan toda la web. DuckDuckGo no rastrea ni almacena el historial de búsqueda de los usuarios. Google utiliza más de 200 factores en su algoritmo de ranking. Los buscadores no acceden a la Deep Web.

Recuerda: Buscador = rastrea, indexa y ordena. Google es el más usado. SEO = optimización para buscadores.

Netiqueta

La netiqueta (netiquette, contracción de network etiquette) es el conjunto de normas de comportamiento y buenas prácticas para la comunicación en Internet. No son leyes, sino convenciones sociales para mantener un ambiente respetuoso y eficiente. Algunas reglas básicas incluyen: tratar a los demás con respeto, no escribir en mayúsculas (equivale a gritar), no hacer spam (mensajes no solicitados), citar correctamente las fuentes, no compartir información personal sin permiso, usar un lenguaje claro y conciso, y respetar la privacidad ajena. En foros y listas de correo, se recomienda leer las preguntas frecuentes (FAQ) antes de preguntar. En correos electrónicos, usar un asunto descriptivo, saludar y despedirse, y no reenviar cadenas de mensajes. En redes sociales, evitar el acoso (cyberbullying) y la difusión de información falsa. La netiqueta también incluye normas específicas para cada plataforma (chats, videoconferencias, grupos de trabajo).trabajo). El incumplimiento de la netiqueta puede llevar a ser ignorado, bloqueado o expulsado de comunidades virtuales.

Matiz: La netiqueta no es un conjunto de reglas legales, sino de normas sociales. Su aplicación varía según la plataforma y el contexto cultural. Lo que es aceptable en un foro técnico puede no serlo en una red social informal.

Recuerda: Netiqueta = normas de cortesía en Internet. No escribir en mayúsculas, no hacer spam, respetar la privacidad.

Marco de referencia: Modelo OSI y Modelo TCP/IP

El Modelo OSI (Open Systems Interconnection) es un modelo de referencia conceptual creado por la ISO en 1984, que divide la comunicación en redes en siete capas: Capa 7 (Aplicación), Capa 6 (Presentación), Capa 5 (Sesión), Capa 4 (Transporte), Capa 3 (Red), Capa 2 (Enlace de Datos) y Capa 1 (Física). Cada capa ofrece servicios a la capa superior y utiliza servicios de la capa inferior. El Modelo TCP/IP, también llamado Modelo de Internet, es un modelo práctico con cuatro capas: Capa de Aplicación (combina las capas 5, 6 y 7 del OSI), Capa de Transporte (equivalente a la capa 4), Capa de Internet (equivalente a la capa 3) y Capa de Acceso a Red (combina las capas 1 y 2). Mientras que el modelo OSI es teórico y didáctico, el modelo TCP/IP es el que realmente se implementa en Internet. Las principales diferencias son: OSI tiene 7 capas, TCP/IP tiene 4; OSI separa presentación y sesión, TCP/IP las integra en aplicación; OSI fue diseñado antes que los protocolos, TCP/IP fue diseñado después de los protocolos existentes. Ambos modelos utilizan el concepto de encapsulación, donde cada capa añade su propia cabecera a los datos de la capa superior.

Matiz: El modelo OSI no se implementa directamente en la práctica, pero es fundamental para entender la teoría de redes. El modelo TCP/IP es el que realmente usan los protocolos de Internet. No hay una correspondencia exacta capa por capa entre ambos modelos.

Recuerda: OSI = 7 capas (teórico). TCP/IP = 4 capas (práctico). Encapsulación = cada capa añade su cabecera.

## Ficha `sub_div_005` — Epígrafe 3
<!-- hash:eaf30fc8f95f · fuente: - · ingesta: - -->

Epígrafe 3 — Funcionalidades básicas de los navegadores web

Qué es un navegador web

Un navegador web (o explorador web) es una aplicación informática que permite acceder, visualizar y navegar por páginas web y otros recursos en Internet. Su función principal es interpretar el código HTML, CSS y JavaScript de las páginas web y mostrarlas de forma gráfica e interactiva al usuario. El navegador se comunica con los servidores web mediante el protocolo HTTP/HTTPS, descarga los recursos necesarios (HTML, imágenes, scripts, hojas de estilo) y los renderiza en la ventana del navegador. Además, gestiona funcionalidades como el historial, los marcadores, las descargas, las cookies y la caché. Los navegadores modernos incluyen un motor de renderizado (como Blink en Chrome, Gecko en Firefox, WebKit en Safari), un motor de JavaScript (V8 en Chrome, SpiderMonkey en Firefox) y diversas herramientas de desarrollo. El navegador es la puerta de entrada a la World Wide Web y es el software más utilizado en el mundo.

Matiz: Un navegador no es lo mismo que un motor de búsqueda. El navegador es el programa (Chrome, Firefox), mientras que el motor de búsqueda es un servicio web (Google, Bing). El navegador puede usarse para acceder a cualquier sitio web, no solo a buscadores.

Recuerda: Navegador = software para ver páginas web. Interpreta HTML, CSS y JavaScript.

Principales navegadores web

Los navegadores web más utilizados en la actualidad son Google Chrome (desarrollado por Google, basado en el motor Blink y el intérprete V8, con la mayor cuota de mercado, superior al 65%), Mozilla Firefox (desarrollado por la Fundación Mozilla, basado en el motor Gecko y el intérprete SpiderMonkey, conocido por su enfoque en la privacidad), Microsoft Edge (sucesor de Internet Explorer, basado en Chromium/Blink desde 2020, integrado en Windows 11), Safari (desarrollado por Apple, basado en WebKit, navegador predeterminado en macOS e iOS), y Opera (basado en Chromium, conocido por su bloqueador de anuncios integrado y VPN gratuita). Otros navegadores menos comunes son Brave (centrado en la privacidad y bloqueo de anuncios), Vivaldi (altamente personalizable) y Tor Browser (basado en Firefox, enfocado en el anonimato mediante la red Tor). Cada navegador tiene sus propias características, extensiones y políticas de privacidad. La elección del navegador depende de las preferencias del usuario en cuanto a velocidad, seguridad, privacidad y compatibilidad.

Matiz: Internet Explorer (IE) fue descontinuado por Microsoft en 2022. Su sucesor es Edge, que ya no usa el motor Trident (propietario de IE) sino Chromium. Chrome y Edge comparten el mismo motor (Blink), pero difieren en características y servicios integrados.

Recuerda: Chrome (Blink, V8, mayor cuota), Firefox (Gecko, SpiderMonkey, privacidad), Edge (Chromium, Windows), Safari (WebKit, Apple).

Elementos de una página web

Una página web está compuesta por diversos elementos que se combinan para ofrecer contenido e interactividad. El contenido textual es la base, formateado con etiquetas HTML como párrafos (<p>), encabezados (<h1> a <h6>), listas (<ul>, <ol>) y tablas (<table>). Las imágenes se insertan con la etiqueta <img> y pueden ser en formatos JPEG, PNG, GIF, SVG o WebP. Los hipervínculos (enlaces) se crean con la etiqueta <a> y permiten navegar a otras páginas o recursos. Los formularios (<form>) recogen datos del usuario mediante campos de texto, botones, casillas de verificación y menús desplegables. Los elementos multimedia incluyen audio (<audio>) y vídeo (<video>), con soporte nativo en HTML5. Las hojas de estilo CSS controlan la apariencia visual (colores, fuentes, márgenes, animaciones). Los scripts JavaScript añaden interactividad (menús desplegables, validación de formularios, efectos dinámicos). Los marcos (frames) y los iframes permiten incrustar contenido de otras páginas. Los metadatos (<meta>) proporcionan información sobre la página (descripción, palabras clave, autor). La estructura semántica de HTML5 incluye elementos como <header>, <nav>, <main>, <article>, <section>, <aside> y <footer>.

Matiz: No todos los elementos de una página web son visibles. Los metadatos y los scripts pueden estar ocultos. Los iframes pueden suponer un riesgo de seguridad si se cargan desde fuentes no confiables (clickjacking). El formato WebP ofrece mejor compresión que JPEG y PNG.

Recuerda: Elementos de una página: texto, imágenes, enlaces, formularios, multimedia, CSS, JavaScript, metadatos.

Interfaz del navegador: zonas principales

La interfaz de un navegador web se compone de varias zonas principales. La barra de direcciones (omnibox en Chrome) permite introducir URLs o términos de búsqueda. La barra de pestañas muestra las páginas abiertas, permitiendo cambiar entre ellas, cerrarlas o abrir nuevas. La barra de herramientas contiene botones para navegar (atrás, adelante, recargar, inicio), así como acceso a marcadores, historial, descargas y configuración. El área de visualización (viewport) es la zona donde se muestra el contenido de la página web. La barra de estado (a menudo oculta por defecto) muestra información sobre la carga de la página o la URL de un enlace al pasar el ratón sobre él. El menú de configuración (tres puntos o tres líneas) ofrece opciones como configuración, extensiones, herramientas de desarrollo, ayuda y salir. La barra de marcadores (opcional) permite acceso rápido a sitios favoritos. La barra de búsqueda (a veces integrada en la barra de direcciones) permite buscar en la web sin necesidad de ir a un buscador. La consola de desarrollador (F12) es una herramienta avanzada para inspeccionar el código, depurar y analizar el rendimiento.

Matiz: La barra de direcciones moderna (omnibox) combina la función de introducir URLs y realizar búsquedas. Si se introduce un texto que no es una URL válida, el navegador lo envía al motor de búsqueda predeterminado. La barra de estado clásica ha sido reemplazada por indicaciones emergentes (tooltips).

Recuerda: Interfaz: barra de direcciones, pestañas, barra de herramientas, área de visualización, menú de configuración.

Pestañas: atajos y operaciones

Las pestañas (tabs) permiten tener múltiples páginas web abiertas simultáneamente en una misma ventana del navegador. Las operaciones básicas incluyen: abrir una nueva pestaña (Ctrl+T en Windows/Linux, Cmd+T en Mac), cerrar la pestaña actual (Ctrl+W, Cmd+W), reabrir la última pestaña cerrada (Ctrl+Shift+T, Cmd+Shift+T), moverse entre pestañas (Ctrl+Tab para avanzar, Ctrl+Shift+Tab para retroceder, o Ctrl+1 a Ctrl+8 para ir a una pestaña específica), mover una pestaña a una nueva ventana (arrastrarla fuera de la barra de pestañas), fijar una pestaña (click derecho y "Fijar pestaña", que la reduce a un icono y la mantiene abierta al reiniciar), silenciar una pestaña (click derecho y "Silenciar sitio"), y duplicar una pestaña (click derecho y "Duplicar"). Los navegadores modernos permiten agrupar pestañas (tab groups) para organizarlas por temas, con colores y etiquetas. También es posible guardar un conjunto de pestañas como favoritos o como sesión para restaurarlas más tarde. El uso excesivo de pestañas puede consumir mucha memoria RAM, por lo que algunos navegadores incluyen funciones de suspensión de pestañas inactivas.

Matiz: Ctrl+Tab en la mayoría de navegadores avanza a la siguiente pestaña en el orden de uso, no en el orden de posición. Para avanzar en orden de posición se usa Ctrl+Page Down. La función de agrupar pestañas no está disponible en todos los navegadores (Chrome y Edge la tienen, Firefox requiere extensiones).

Recuerda: Atajos clave: Ctrl+T (nueva pestaña), Ctrl+W (cerrar), Ctrl+Shift+T (reabrir), Ctrl+Tab (siguiente).

Historial de navegación

El historial de navegación es un registro cronológico de todas las páginas web que el usuario ha visitado en el navegador. Almacena la URL, el título de la página, la fecha y hora de la visita, y a veces el número de visitas. Se puede acceder al historial mediante el atajo Ctrl+H (Cmd+H en Mac) o desde el menú del navegador. El historial permite buscar páginas visitadas anteriormente, ordenarlas por fecha o por sitio, y eliminar entradas individuales o todo el historial. También se puede borrar el historial de un período específico (última hora, último día, última semana, todo). Los navegadores permiten la navegación privada (Incógnito en Chrome, Privada en Firefox) que no guarda el historial de la sesión. El historial se almacena en una base de datos local (SQLite en la mayoría de navegadores) y puede ocupar espacio en disco. Además del historial de navegación, los navegadores guardan un historial de descargas y un historial de búsquedas. La sincronización entre dispositivos (con una cuenta de Google, Microsoft o Mozilla) permite compartir el historial entre varios equipos.

Matiz: El historial de navegación no incluye las páginas visitadas en modo incógnito o privado. Tampoco incluye las visitas realizadas mediante redirecciones automáticas o scripts. El historial puede ser utilizado por el navegador para sugerir URLs al escribir en la barra de direcciones.

## Ficha `sub_div_006` — Epígrafe 3
<!-- hash:64318a7e7bae · fuente: - · ingesta: - -->

Recuerda: Historial = registro de páginas visitadas. Ctrl+H para acceder. Se puede borrar total o parcialmente.

Favoritos o marcadores

Los favoritos (bookmarks en inglés) son enlaces guardados a páginas web que el usuario desea recordar o acceder rápidamente. Se organizan en una estructura de carpetas y subcarpetas, y se pueden gestionar desde el administrador de marcadores (Ctrl+Shift+O en Chrome, Ctrl+Shift+B en Firefox). Para añadir una página a favoritos, se usa Ctrl+D (Cmd+D en Mac) o se hace clic en el icono de estrella en la barra de direcciones. Los marcadores se pueden sincronizar entre dispositivos si se inicia sesión con una cuenta. La barra de marcadores (mostrada u oculta con Ctrl+Shift+B) permite acceso directo a los favoritos más usados. También se pueden importar y exportar marcadores desde y hacia otros navegadores, generalmente en formato HTML. Los marcadores pueden tener etiquetas (tags) para facilitar la búsqueda. Algunos navegadores permiten añadir notas o descripciones a los marcadores. Los marcadores dinámicos (live bookmarks) ya no son comunes; eran feeds RSS que se actualizaban automáticamente. La pérdida de marcadores puede evitarse realizando copias de seguridad periódicas.

Matiz: Los favoritos no son lo mismo que el historial. Los favoritos son guardados voluntariamente por el usuario; el historial se guarda automáticamente. Los favoritos pueden organizarse en carpetas; el historial es cronológico. Un marcador puede tener una URL que ya no existe (enlace roto).

Recuerda: Favoritos = enlaces guardados por el usuario. Ctrl+D para añadir. Se organizan en carpetas.

Descargas

La función de descargas del navegador permite guardar archivos desde Internet en el disco local del usuario. Al hacer clic en un enlace de descarga o al iniciar una descarga desde una página web, el navegador muestra el progreso en una barra o en un panel de descargas (Ctrl+J en la mayoría de navegadores). El panel de descargas muestra el nombre del archivo, el tamaño, la velocidad de descarga, el tiempo restante y el origen (URL). Permite pausar, reanudar, cancelar o abrir el archivo una vez completada la descarga. El navegador puede preguntar dónde guardar el archivo o usar una carpeta predeterminada (generalmente "Descargas"). Las descargas pueden ser vulnerables a malware si se descargan archivos ejecutables (.exe, .msi) o documentos con macros desde fuentes no confiables. Los navegadores modernos incluyen un escáner de seguridad integrado que verifica los archivos descargados contra listas de sitios maliciosos conocidos. También es posible gestionar descargas múltiples simultáneamente. La función de descarga puede ser bloqueada por políticas de seguridad del sitio o por extensiones del navegador.

Matiz: No todas las descargas se inician manualmente. Algunas páginas inician descargas automáticas (por ejemplo, actualizaciones de software). Los navegadores suelen bloquear las descargas automáticas múltiples para evitar molestias. La velocidad de descarga puede estar limitada por el servidor o por la conexión del usuario.

Recuerda: Descargas = guardar archivos de Internet. Ctrl+J para ver el panel. Precaución con archivos ejecutables.

Guardar una página web

Guardar una página web permite almacenar una copia local de la página para verla sin conexión a Internet. El navegador ofrece varias opciones al guardar (Ctrl+S o Cmd+S). "Página web completa" guarda el archivo HTML y una carpeta con todos los recursos (imágenes, CSS, JavaScript) necesarios para visualizar la página correctamente. "Página web, sólo HTML" guarda solo el código HTML, sin recursos externos, por lo que las imágenes y estilos pueden no mostrarse. "Archivo web, único" (formato .mht o .mhtml) guarda todo en un solo archivo, incluyendo los recursos codificados en MIME. "Sólo texto" guarda únicamente el texto visible de la página, sin formato ni imágenes. También es posible imprimir la página a PDF (desde el menú de impresión, Ctrl+P) para obtener un documento portátil. Al guardar una página, se debe tener en cuenta que algunos contenidos dinámicos (como vídeos o scripts) pueden no funcionar correctamente sin conexión. Las páginas guardadas pueden abrirse posteriormente en el navegador o en un editor de texto.

Matiz: Guardar una página web no es lo mismo que descargar un archivo. Al guardar una página, se almacena su estructura y contenidosu estructura y contenido, mientras que descargar un archivo es obtener un recurso específico (PDF, imagen, ZIP). El formato MHTML es compatible con la mayoría de navegadores, pero puede no conservar todos los scripts dinámicos.

Recuerda: Guardar página (Ctrl+S) ofrece opciones: completa, solo HTML, archivo único, solo texto. También se puede imprimir a PDF.

Búsqueda en página y en Internet

La búsqueda en página permite localizar texto específico dentro de la página web actual. Se activa con Ctrl+F (Cmd+F en Mac), abriendo una barra de búsqueda donde se introduce el término deseado. El navegador resalta todas las coincidencias y permite navegar entre ellas (Enter para siguiente, Shift+Enter para anterior). También muestra el número total de coincidencias. La búsqueda puede distinguir entre mayúsculas y minúsculas (opción "Coincidir mayúsculas/minúsculas") o buscar palabras completas. La búsqueda en Internet se realiza desde la barra de direcciones (omnibox) o desde la barra de búsqueda del navegador. Al escribir un término que no es una URL, el navegador lo envía al motor de búsqueda predeterminado (configurable en ajustes). También se puede buscar directamente desde el menú contextual: seleccionando texto y haciendo clic derecho, se ofrece la opción "Buscar [texto] en Google" (o el motor predeterminado). Algunos navegadores permiten añadir motores de búsqueda adicionales y asignarles palabras clave (por ejemplo, "w Wikipedia" para buscar en Wikipedia). La búsqueda por voz también está disponible en muchos navegadores.

Matiz: La búsqueda en página (Ctrl+F) solo busca en el contenido visible de la página, no en el código fuente ni en elementos ocultos. La búsqueda en Internet desde la barra de direcciones puede ser personalizada para usar diferentes motores de búsqueda. La búsqueda por voz requiere un micrófono y conexión a Internet.

Recuerda: Ctrl+F = buscar en la página actual. Barra de direcciones = buscar en Internet (motor predeterminado).

Hipervínculos e imágenes

Los hipervínculos (enlaces) son elementos que permiten navegar a otra página web, a una sección dentro de la misma página, o a un recurso (archivo, correo electrónico). Se crean con la etiqueta HTML <a> y el atributo href especifica el destino. Los enlaces pueden ser de texto (subrayados y en color azul por defecto) o de imagen. Al pasar el ratón sobre un enlace, la barra de estado (o un tooltip) muestra la URL de destino. Los enlaces pueden abrirse en la misma pestaña (comportamiento por defecto), en una nueva pestaña (atributo target="_blank") o en una nueva ventana. Los enlaces internos (anclas) permiten saltar a una sección específica de la misma página usando el atributo id. Las imágenes se insertan con la etiqueta <img> y el atributo src especifica la ruta del archivo. Los atributos alt proporcionan texto alternativo para accesibilidad (lectores de pantalla) y cuando la imagen no se carga. Las imágenes pueden ser enlazadas (al hacer clic, se navega a otra página). Los mapas de imagen (image maps) permiten definir zonas cliqueables dentro de una imagen. Los formatos de imagen más comunes en la web son JPEG (fotografías), PNG (transparencias), GIF (animaciones), SVG (gráficos vectoriales escalables) y WebP (compresión moderna).

Matiz: Los enlaces con target="_blank" pueden suponer un riesgo de seguridad (tabnabbing) si no se añade rel="noopener noreferrer". El texto alternativo (alt) es obligatorio para la accesibilidad y debe describir la función de la imagen, no solo su contenido.

Recuerda: Hipervínculo = enlace a otro recurso. Imagen = elemento gráfico. Atributo alt = texto alternativo para accesibilidad.

Caché del navegador

## Ficha `sub_div_007` — Epígrafe 3
<!-- hash:2cc949f0fd8b · fuente: - · ingesta: - -->

La caché del navegador es un almacenamiento temporal en el disco duro del usuario donde se guardan copias de los recursos web descargados (HTML, CSS, JavaScript, imágenes, fuentes) para acelerar la carga de páginas visitadas anteriormente. Cuando el usuario visita una página, el navegador primero comprueba si los recursos están en la caché. Si es así y no han expirado, los carga desde el disco local en lugar de descargarlos de nuevo, reduciendo el tiempo de carga y el consumo de ancho de banda. La caché se gestiona mediante cabeceras HTTP como Cache-Control (define políticas de almacenamiento en caché), Expires (fecha de caducidad), ETag (identificador de versión del recurso) y Last-Modified (fecha de última modificación). El usuario puede vaciar la caché manualmente desde la configuración del navegador (generalmente en "Borrar datos de navegación" o "Borrar caché"). También es posible deshabilitar la caché temporalmente desde las herramientas de desarrollador (F12, pestaña Network, opción "Disable cache"). Una caché demasiado grande puede ocupar espacio en disco, y una caché obsoleta puede mostrar contenido desactualizado. Los navegadores también tienen una caché de DNS que almacena las resoluciones de nombres de dominio.

Matiz: La caché del navegador no es lo mismo que las cookies. La caché almacena recursos web (archivos), mientras que las cookies almacenan datos de sesión y preferencias del usuario. Vaciar la caché puede hacer que las páginas carguen más lentamente la primera vez después de borrarla.

Recuerda: Caché = almacenamiento temporal de recursos web para acelerar la carga. Se puede borrar desde la configuración.

Cookies

Las cookies son pequeños archivos de texto que los sitios web almacenan en el navegador del usuario para recordar información sobre su visita. Se crean mediante la cabecera HTTP Set-Cookie y se envían al servidor en cada petición mediante la cabecera Cookie. Las cookies pueden ser de sesión (se eliminan al cerrar el navegador) o persistentes (tienen una fecha de expiración y se almacenan en disco). Se utilizan para mantener la sesión del usuario (inicio de sesión), recordar preferencias (idioma, tema), realizar seguimiento de la actividad del usuario (cookies de terceros, usadas por redes publicitarias) y almacenar datos de carritos de compra. Las cookies de terceros son aquellas establecidas por un dominio diferente al que se está visitando, y son objeto de regulaciones de privacidad (GDPR en Europa, ePrivacy). Los navegadores permiten gestionar las cookies: bloquear todas, permitir todas, bloquear cookies de terceros, o borrar cookies específicas. También es posible configurar el navegador para que elimine las cookies al cerrar. El Reglamento General de Protección de Datos (GDPR) exige que los sitios web obtengan el consentimiento del usuario antes de instalar cookies no esenciales.

Matiz: Las cookies no son virus ni programas ejecutables; son archivos de texto plano. Sin embargo, pueden ser utilizadas para rastrear la actividad del usuario en múltiples sitios (cookies de terceros). Las cookies de sesión no se almacenan en disco, solo en memoria.

Recuerda: Cookies = archivos de texto para recordar información del usuario. Pueden ser de sesión o persistentes. Las cookies de terceros se usan para publicidad y seguimiento.

Seguridad en el navegador

La seguridad en el navegador es fundamental para proteger al usuario de amenazas como malware, phishing, suplantación de identidad y robo de datos. Los navegadores modernos incorporan múltiples mecanismos de seguridad. El modo de navegación segura (Safe Browsing en Chrome, Protección contra phishing en Firefox) verifica las URLs contra listas de sitios maliciosos conocidos. El bloqueo de ventanas emergentes (pop-ups) evita que sitios no deseados abran nuevas ventanas. El bloqueo de descargas automáticas impide que se descarguen archivos sin consentimiento. La protección contra scripts maliciosos (XSS, Cross-Site Scripting) evita que código JavaScript inyectado robe datos. La política de mismo origen (Same-Origin Policy) impide que un script de un sitio acceda a datos de otro sitio. El modo HTTPS obligatorio (HTTPS-Only Mode) fuerza la conexión cifrada siempre que sea posible. Los certificados SSL/TLS se verifican para asegurar que el sitio es auténtico. El sandboxing aísla cada pestaña en un proceso separado, evitando que un fallo en una pestaña afecte a otras. Las actualizaciones automáticas del navegador corrigen vulnerabilidades de seguridad. El usuario debe mantener el navegador actualizado y evitar instalar extensiones de fuentes no confiables.

Matiz: El candado verde en la barra de direcciones indica una conexión HTTPS válida, pero no garantiza que el sitio sea legítimo (puede ser un sitio de phishing con HTTPS). El modo incógnito no proporciona seguridad adicional contra malware; solo evita que se guarde el historial localmente.

Recuerda: Seguridad: navegación segura, bloqueo de pop-ups, HTTPS, sandboxing, actualizaciones. El candado HTTPS no garantiza que el sitio sea seguro.

Navegación privada e invitado

La navegación privada (modo incógnito en Chrome, navegación privada en Firefox y Safari, InPrivate en Edge) es una funcionalidad que permite navegar sin que el navegador guarde el historial de navegación, las cookies, los datos de formularios ni las contraseñas de la sesión. Sin embargo, las descargas realizadas y los marcadores añadidos sí se conservan. Las cookies de sesión se mantienen solo mientras la ventana privada está abierta y se eliminan al cerrarla. Es importante destacar que la navegación privada no oculta la actividad al ISP, al empleador (si se usa un equipo corporativo) ni a los sitios web visitados (que pueden registrar la dirección IP). El modo invitado (Guest mode) es una variante que permite a otra persona usar el navegador sin acceder a los datos del usuario principal (marcadores, historial, contraseñas guardadas). En el modo invitado, no se guarda ningún dato de navegación y no se puede acceder a la sesión del usuario principal. Ambos modos son útiles para compartir el equipo o para evitar que el historial local quede registrado, pero no proporcionan anonimato real.

Matiz: La navegación privada no es anónima. El ISP, el administrador de la red y los sitios web pueden seguir viendo la actividad. Tampoco protege contra malware ni contra el seguimiento mediante huellas digitales del navegador (browser fingerprinting).

Recuerda: Navegación privada = no guarda historial local. No es anónima. Modo invitado = sesión separada sin acceso a datos del usuario principal.

Extensiones

Las extensiones (también llamadas complementos o add-ons) son pequeños programas de software que añaden funcionalidades adicionales al navegador. Se instalan desde las tiendas oficiales de cada navegador (Chrome Web Store, Firefox Add-ons, Edge Add-ons). Las extensiones pueden realizar diversas tareas: bloquear anuncios (AdBlock, uBlock Origin), gestionar contraseñas (LastPass, Bitwarden), tomar capturas de pantalla, traducir páginas, mejorar la productividad, añadir herramientas de desarrollo, o modificar la apariencia del navegador (temas). Las extensiones tienen permisos específicos que determinan a qué datos pueden acceder (por ejemplo, "leer y modificar todos los sitios web", "acceder a las pestañas", "almacenar datos"). Es importante revisar los permisos solicitados antes de instalar una extensión, ya que una extensión maliciosa puede robar datos o inyectar publicidad. Las extensiones pueden ralentizar el navegador si son demasiadas o están mal optimizadas. Los navegadores permiten gestionar las extensiones: habilitar/deshabilitar, eliminar, y configurar sus opciones. Algunas extensiones pueden tener acceso a las contraseñas guardadas o al historial, por lo que se recomienda instalar solo extensiones de fuentes confiables y mantenerlas actualizadas.

Matiz: Las extensiones no son lo mismo que los plugins (como Flash o Java, que están obsoletos). Las extensiones son específicas del navegador y se ejecutan en un entorno limitado (sandbox). Una extensión puede tener acceso a todo el contenido de las páginas web que visitas.

Recuerda: Extensiones = programas que añaden funciones al navegador. Se instalan desde tiendas oficiales. Revisar permisos antes de instalar.

Códigos de estado HTTP

## Ficha `sub_div_008` — Epígrafe 3
<!-- hash:333f58bad6ce · fuente: - · ingesta: - -->

Los códigos de estado HTTP son números de tres dígitos que el servidor web envía en la respuesta a una petición del navegador, indicando el resultado de la solicitud. Se clasifican en cinco categorías. Códigos 1xx (Informativos): 100 Continue, 101 Switching Protocols. Códigos 2xx (Éxito): 200 OK (petición exitosa), 201 Created (recurso creado), 204 No Content (petición exitosa sin contenido). Códigos 3xx (Redirección): 301 Moved Permanently (la URL ha cambiado permanentemente), 302 Found (redirección temporal), 304 Not Modified (el recurso no ha cambiado, usar caché). Códigos 4xx (Errores del cliente): 400 Bad Request (solicitud mal formada), 401 Unauthorized (requiere autenticación), 403 Forbidden (acceso denegado), 404 Not Found (recurso no encontrado), 405 Method Not Allowed, 408 Request Timeout, 429 Too Many Requests. Códigos 5xx (Errores del servidor): 500 Internal Server Error (error genérico del servidor), 502 Bad Gateway (el servidor actuando como proxy recibió una respuesta inválida), 503 Service Unavailable (servidor temporalmente sobrecargado o en mantenimiento), 504 Gateway Timeout (el proxy no recibió respuesta a tiempo). El código 404 es el más conocido y aparece cuando una página no existe.

Matiz: El código 304 no significa que no haya contenido, sino que el navegador debe usar la versión en caché. El código 403 es diferente de 401: 401 indica que falta autenticación, 403 indica que la autenticación no es suficiente o está prohibido. El código 500 es un error genérico que no da detalles.

Recuerda: 2xx (éxito), 3xx (redirección), 4xx (error del cliente), 5xx (error del servidor). 404 = página no encontrada.

Amenazas habituales en la navegación web

La navegación web conlleva diversas amenazas de seguridad que el usuario debe conocer. El phishing es un intento de obtener información confidencial (contraseñas, datos bancarios) mediante sitios web falsos que suplantan a entidades legítimas. El malware (software malicioso) puede descargarse e instalarse sin conocimiento del usuario a través de descargas engañosas o vulnerabilidades del navegador. El ransomware cifra los archivos del usuario y exige un rescate. El spyware recopila información del usuario sin su consentimiento. El adware muestra publicidad no deseada. Los ataques de ingeniería social manipulan al usuario para que revele información o realice acciones. El cross-site scripting (XSS) inyecta código malicioso en páginas web legítimas. El clickjacking engaña al usuario para que haga clic en elementos invisibles. El drive-by download descarga malware automáticamente al visitar una página comprometida. El man-in-the-middle (MITM) intercepta la comunicación entre el usuario y el servidor. El robo de cookies permite a un atacante suplantar la sesión del usuario. Para protegerse, se recomienda mantener el navegador actualizado, usar extensiones de seguridad, no hacer clic en enlaces sospechosos, verificar la URL antes de introducir datos, y utilizar un antivirus actualizado.

Matiz: El phishing puede ser muy sofisticado, con URLs que imitan perfectamente a las legítimas (por ejemplo, www.go0gle.com en lugar de www.google.com). El ransomware no solo afecta a Windows; también hay variantes para macOS y Linux. Las actualizaciones de seguridad del navegador corrigen vulnerabilidades conocidas.

Recuerda: Amenazas: phishing, malware, ransomware, XSS, clickjacking, MITM. Protección: actualizaciones, precaución, antivirus.

## Ficha `sub_ia_001` — Asistentes de IA: qué son y para qué se usan en el puesto de trabajo
<!-- hash:9ea7281b37a5 · fuente: Contenido original de la plataforma · ingesta: - -->

Asistentes de inteligencia artificial en el puesto de trabajo: concepto y usos

Qué es un asistente de IA

Un asistente de inteligencia artificial (IA) generativa es un programa que recibe una instrucción escrita (el prompt) y genera una respuesta en lenguaje natural: un texto, un resumen, una traducción, una tabla, un esquema o un fragmento de código. Funciona con un modelo de lenguaje de gran tamaño (LLM), entrenado con enormes cantidades de texto, que construye la respuesta prediciendo, palabra a palabra, la continuación más probable. No consulta una "verdad" almacenada: produce un texto verosímil.

Matiz: que la respuesta suene segura y esté bien redactada no significa que sea correcta. El asistente puede equivocarse y presentar el error con total naturalidad.

Recuerda: asistente de IA = herramienta que genera contenido a partir de instrucciones. Su respuesta es un borrador que hay que comprobar, no una fuente oficial.

Dónde los encontramos

Los asistentes están disponibles de varias formas: como aplicaciones o páginas web independientes (ChatGPT, Gemini, Claude y otros), integrados en los buscadores y en los navegadores, y integrados en las herramientas ofimáticas. Un ejemplo es Microsoft Copilot, que puede utilizarse desde Windows 11 y desde las aplicaciones de Microsoft 365 (Word, Excel, Outlook...). Pueden ser versiones públicas (gratuitas, abiertas a cualquier usuario) o versiones corporativas, contratadas por la organización con condiciones específicas de protección de datos.

Matiz: no es lo mismo una versión pública que una corporativa. En una versión pública, lo que se escribe puede ser tratado por el proveedor según sus propias condiciones; una versión corporativa suele ofrecer garantías contractuales y técnicas adicionales. Qué herramienta se puede usar en el trabajo lo decide la organización, no cada empleado.

Recuerda: versión pública ≠ versión corporativa. En el puesto de trabajo, solo las herramientas autorizadas por la organización.

Tareas en las que pueden ayudar

En el trabajo administrativo pueden servir de apoyo, siempre con revisión humana posterior, para: resumir un documento largo, preparar un primer borrador de un escrito o de un correo, reformular un texto con más claridad, traducir, proponer el esquema de un informe, sugerir una fórmula de hoja de cálculo o explicar un error de una macro, y organizar información en tablas o listas.

Matiz: ayudar no es decidir. En una resolución, un informe o una comunicación que lleve la firma de un empleado público, el responsable del contenido sigue siendo la persona, no la herramienta.

Recuerda: apoyo (borradores, resúmenes, traducciones, esquemas) sí; sustituir el criterio y la responsabilidad del empleado público, no.

## Ficha `sub_ia_002` — Uso responsable de los asistentes de IA: reglas básicas de buen uso
<!-- hash:395366289aeb · fuente: Contenido original de la plataforma · ingesta: - -->

Uso responsable de los asistentes de inteligencia artificial

Principios de buen uso

El uso responsable de un asistente de IA en el puesto de trabajo se apoya en pocas reglas, fáciles de recordar: usar solo herramientas autorizadas por la organización; no introducir datos personales, confidenciales o protegidos si la herramienta no está autorizada para tratarlos; comprobar siempre el resultado antes de usarlo; mantener la supervisión humana y la responsabilidad sobre lo que se firma o se envía; y ser transparente cuando proceda sobre el uso de la IA.

Matiz: el deber de confidencialidad de los empleados públicos (que recogen los principios éticos y de conducta del Estatuto Básico del Empleado Público, TREBEP) no desaparece porque la información se escriba en una ventana de chat. Copiar en un asistente no autorizado un expediente, un listado de personas o un documento interno equivale a sacarlo de la organización.

Recuerda: autorizada, sin datos protegidos, verificada, supervisada, responsable.

Cómo pedir bien: el prompt

La calidad de la respuesta depende de la calidad de la instrucción. Una instrucción útil indica el contexto (para qué es y a quién va dirigido), la tarea concreta (resumir, redactar, comparar...), el formato deseado (lista, tabla, longitud máxima), el tono y las restricciones (qué debe evitar). Si el primer resultado no sirve, se puede iterar: pedir ajustes, aclarar o corregir la instrucción.

Matiz: dar más contexto no obliga a dar datos personales. Se puede pedir ayuda con un modelo de escrito usando datos ficticios o marcadores como «[NOMBRE]» y completarlos fuera de la herramienta.

Recuerda: contexto + tarea + formato + tono + restricciones. Y datos ficticios o anonimizados si hay duda.

Verificar el resultado

Antes de usar un contenido generado por IA conviene: contrastar los datos, cifras, fechas y citas con fuentes oficiales (BOE, sedes electrónicas, normativa consolidada); comprobar que las normas citadas existen, están vigentes y dicen lo que el asistente afirma; revisar que no hay sesgos ni expresiones inadecuadas; y adaptar el texto al estilo y a las exigencias formales del documento administrativo.

Matiz: pedir al propio asistente que confirme que su respuesta es correcta no es una verificación válida. La comprobación debe hacerse contra una fuente externa fiable.

Recuerda: la verificación se hace con fuentes oficiales, no con el propio asistente.

## Ficha `sub_ia_003` — Riesgos de los asistentes de IA en el puesto de trabajo
<!-- hash:d1c278f16a9b · fuente: Contenido original de la plataforma · ingesta: - -->

Riesgos del uso de asistentes de inteligencia artificial

Errores y «alucinaciones»

Se llama alucinación a la respuesta que parece correcta pero es falsa o inventada: normas que no existen, sentencias inexistentes, citas atribuidas a autores que no las dijeron, cifras sin base. También son frecuentes la información desactualizada (el modelo se entrena hasta una fecha y puede ignorar cambios posteriores) y la respuesta imprecisa o incompleta ante preguntas ambiguas.

Matiz: las alucinaciones no son un fallo ocasional que "se arregle" con un asistente mejor; son una característica del modo en que funcionan estos modelos, aunque su frecuencia varíe según la herramienta y la tarea.

Recuerda: alucinación = invención verosímil. Se mitiga con verificación humana.

Sesgos

Los modelos aprenden de datos creados por personas y pueden reproducir o amplificar prejuicios (de género, origen, edad, etc.) y desequilibrios de la información con la que se entrenaron. En un entorno administrativo esto es especialmente delicado cuando la herramienta se usa para clasificar, priorizar o valorar a personas.

Matiz: el principio de igualdad y la prohibición de discriminación obligan a la Administración también cuando se apoya en herramientas automatizadas.

Recuerda: sesgo = resultados sistemáticamente desiguales heredados de los datos. Exige revisión humana y trazabilidad.

Privacidad, confidencialidad y seguridad

Los principales riesgos de seguridad son: la fuga de datos (información personal o confidencial pegada en una herramienta no autorizada, que puede quedar almacenada o reutilizarse); la shadow AI o uso no autorizado de herramientas por parte de los empleados fuera del control de la organización; el phishing y el fraude mejorados con IA (correos muy bien redactados, voces o vídeos falsos, los llamados deepfakes); y la inyección de instrucciones (prompt injection), en la que un texto o un documento externo contiene órdenes ocultas que manipulan al asistente.

Matiz: la mayor parte de los incidentes no vienen de ataques sofisticados, sino de usos bienintencionados pero imprudentes, como pegar un documento interno en una herramienta pública para que lo resuma.

Recuerda: fuga de datos, shadow AI, deepfakes/phishing, prompt injection.

Otros riesgos

Hay también riesgos de propiedad intelectual (el contenido generado puede reproducir material protegido, y no siempre está claro quién responde), de dependencia excesiva (perder la costumbre de razonar, redactar o revisar por uno mismo y confiar sin criterio), de falta de transparencia (no saber cómo ha llegado la herramienta a un resultado) y de impacto ambiental (el entrenamiento y el uso de estos modelos consumen energía y agua).

Recuerda: errores, sesgos, seguridad, propiedad intelectual, dependencia, opacidad, impacto ambiental.

## Ficha `sub_ia_004` — Marco normativo de la IA: Reglamento europeo de IA y normativa relacionada
<!-- hash:d6c466a9db3d · fuente: Contenido original de la plataforma · ingesta: - -->

Marco normativo de la inteligencia artificial

El Reglamento (UE) 2024/1689 de Inteligencia Artificial

El Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, establece normas armonizadas sobre inteligencia artificial. Es un reglamento: obligatorio en todos sus elementos y directamente aplicable en los Estados miembros. Se publicó en el Diario Oficial de la Unión Europea el 12 de julio de 2024 y entró en vigor el 1 de agosto de 2024, con una aplicación escalonada cuyo calendario modificó el Reglamento (UE) 2026/1744 (el llamado «Ómnibus digital» sobre IA), publicado en el DOUE el 24 de julio de 2026 y en vigor desde el 27 de julio de 2026 (modifica el art. 113). Calendario vigente:
- 2 de febrero de 2025: prohibiciones (art. 5) y alfabetización en IA (art. 4).
- 2 de agosto de 2025: modelos de IA de uso general (capítulo V), gobernanza y sanciones (salvo el art. 101).
- 2 de agosto de 2026: aplicación general, incluida la transparencia del art. 50 y el art. 101.
- 2 de diciembre de 2026: nuevas prohibiciones del art. 5.1 b bis) y b ter) (contenido íntimo no consentido y material de abuso sexual infantil) y marcado del art. 50.2 para los sistemas generativos comercializados antes del 2 de agosto de 2026 (art. 111.4).
- 2 de agosto de 2027: fin del plazo de adaptación de los modelos de uso general comercializados antes del 2 de agosto de 2025 (art. 111.3) y espacios de pruebas nacionales (art. 57.1).
- 2 de diciembre de 2027: sistemas de alto riesgo del anexo III (art. 6.2), aplazados desde el 2 de agosto de 2026.
- 2 de agosto de 2028: sistemas de alto riesgo del anexo I, es decir, los integrados en productos regulados (art. 6.1), aplazados desde el 2 de agosto de 2027.

Matiz: el aplazamiento afecta a los sistemas de alto riesgo, no a las prohibiciones ni a la alfabetización en IA, que ya se aplican. Las fechas pueden cambiar de nuevo con futuras reformas: ante una duda, hay que consultar el texto consolidado y vigente en EUR-Lex.

Recuerda: Reglamento (UE) 2024/1689, modificado por el Reglamento (UE) 2026/1744. Entrada en vigor: 1-agosto-2024. Prohibiciones y alfabetización: febrero de 2025. Alto riesgo: anexo III en diciembre de 2027 y anexo I en agosto de 2028.

Enfoque basado en el riesgo

El Reglamento clasifica los sistemas de IA según el riesgo que suponen: riesgo inaceptable (prácticas prohibidas, como la manipulación subliminal perjudicial o la puntuación social de personas (social scoring)); alto riesgo (sistemas que afectan a derechos o seguridad, por ejemplo en empleo, educación, acceso a servicios públicos esenciales o administración de justicia, con requisitos de gestión de riesgos, calidad de datos, documentación, transparencia, supervisión humana y ciberseguridad); riesgo limitado, con obligaciones de transparencia (informar de que se interactúa con un sistema de IA o de que un contenido ha sido generado o manipulado artificialmente); y riesgo mínimo, sin obligaciones específicas.

Matiz: un asistente de IA generativa de uso corriente (resumir un texto, redactar un borrador) no es por sí mismo un sistema de alto riesgo; lo sería el sistema usado para fines que el Reglamento enumera como tales, como valorar a candidatos en un proceso de selección.

Recuerda: cuatro niveles: inaceptable (prohibido), alto, limitado (transparencia), mínimo.

Alfabetización en IA y supervisión humana

El Reglamento obliga a los proveedores y a quienes utilizan sistemas de IA bajo su autoridad (responsables del despliegue) a adoptar medidas para que su personal tenga un nivel suficiente de alfabetización en IA. Para los sistemas de alto riesgo exige además que estén diseñados de modo que puedan ser supervisados por personas, de forma que la decisión final no quede en manos exclusivas de la máquina.

Recuerda: alfabetización en IA para el personal + supervisión humana en los sistemas de alto riesgo.

La Agencia Española de Supervisión de la Inteligencia Artificial (AESIA)

En España, la Agencia Española de Supervisión de la Inteligencia Artificial (AESIA) es la autoridad encargada de supervisar y garantizar el cumplimiento de la normativa de IA. Fue creada por la Ley 22/2021, de Presupuestos Generales del Estado para 2022, y su estatuto se aprobó por Real Decreto 729/2023, de 22 de agosto. Tiene su sede en A Coruña.

Recuerda: AESIA = autoridad supervisora de la IA en España.

Protección de datos y actuación administrativa automatizada

Cuando un asistente de IA trata datos personales se aplican el Reglamento (UE) 2016/679 (RGPD) y la Ley Orgánica 3/2018 (LOPDGDD): principios de licitud, minimización y limitación de la finalidad, confidencialidad, evaluación de impacto cuando proceda, y derecho de las personas a no ser objeto de decisiones basadas únicamente en un tratamiento automatizado con efectos jurídicos significativos (art. 22 RGPD).

Por su parte, el art. 41 de la Ley 40/2015, de Régimen Jurídico del Sector Público, define la actuación administrativa automatizada como la realizada íntegramente a través de medios electrónicos en un procedimiento administrativo y sin intervención directa de un empleado público, y exige establecer previamente el órgano responsable de definir las especificaciones, la programación, el mantenimiento, la supervisión y el control de calidad y, en su caso, la auditoría del sistema, así como el órgano responsable a efectos de impugnación. La Ley 15/2022, integral para la igualdad de trato y la no discriminación, se ocupa en su art. 23 de los algoritmos y los sistemas de toma de decisiones automatizadas, promoviendo que tengan en cuenta criterios de minimización de sesgos, transparencia y rendición de cuentas.

Matiz: el uso de un asistente de IA como ayuda para redactar un borrador no es, por sí solo, actuación administrativa automatizada: el borrador lo revisa, asume y firma un empleado público.

Recuerda: RGPD art. 22 (decisiones automatizadas); Ley 40/2015 art. 41 (actuación administrativa automatizada); Ley 15/2022 art. 23 (algoritmos y no discriminación); Esquema Nacional de Seguridad como marco de seguridad de los sistemas de la Administración.
