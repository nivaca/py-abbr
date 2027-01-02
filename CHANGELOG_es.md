# Registro de cambios

Los cambios notables de py-abbr, que se llamó krunner-abbr hasta la 3.0.0.
Las versiones publicadas están en
[GitHub](https://github.com/nivaca/py-abbr/releases) y, desde la 4.2.0, en
[Zenodo](https://doi.org/10.5281/zenodo.24735541).

## 4.13.1 — 2027-01-01

- La documentación, revisada en español y en inglés: redacción más llana, y
  comillas “ ” en español.

## 4.13.0 — 2026-12-31

- **Las versiones ya no traen Flatpak** (el último está en la 4.12.2):
  `tools/release.py` lo hace solo con `--flatpak` (en lugar de
  `--no-flatpak`), y quien lo quiera lo hace desde el código con
  `tools/bundle-flatpak.py`, como explican el README y los manuales.

- El diálogo de configuración: un archivo cargado con **Cargar de un
  archivo** conserva el `[ai] command` de la configuración en uso (el
  diálogo no tiene campo para verlo, y se ejecuta); el nombre de la
  abreviatura que editar le llega en `PY_ABBR_KEY`, no en la línea de
  comandos, donde Qt leía un nombre como `-platformpluginpath` como
  opción suya.

- La respuesta a la Frase rápida quita los separadores (`\x1e`, `\x1f`)
  de los textos que lleva: un texto copiado con ellos hacía entradas
  propias para el complemento de fcitx5.

- `APPIMAGE` vale solo cuando py-abbr corre desde dentro de esa AppImage
  (`appimage_of`: el archivo debe estar en `APPDIR`), y el `AppRun` de
  la AppImage usa siempre su propia carpeta: arrancado por otra AppImage
  (la de un editor), py-abbr la tomaba por suya y la escribía en su
  entrada de inicio automático.

- El historial vuelve a leer los tipos del portapapeles después de su
  texto o su imagen (`still` en `py_abbr_clipboard.py`): una contraseña
  copiada entre medias se guardaba sin su marca.

- El texto simple va al portapapeles como texto simple: `wl-copy --type
  text/plain`, también en la selección primaria; sin el tipo wl-copy lo
  adivinaba, y un texto que empezaba con `<html>` se ofrecía como HTML.

- Qué se abre y qué es enlace: una abreviatura con `action = "open"` abre
  solo páginas web, correos, archivos y carpetas (`open_target`; una
  opción como `--manual`, o un `javascript:` o `smb:` venido de
  `{input}`, se rechaza con una notificación), y lo mismo al arrastrarla
  como enlace; el Markdown hace enlaces solo a `http`, `https` y `mailto`
  (`LINK_SCHEMES`); `run_builtin` abre solo la ayuda y la lista.
- `install.py` se niega a instalar desde una carpeta de otro usuario o en
  la que otros pueden escribir (D-Bus corre su código en cada inicio de
  sesión), y las líneas `Exec=` que escribe, y las de la entrada de
  inicio automático (`launcher`), citan cada argumento como dice la
  especificación de los `.desktop` (`exec_line` en `py_abbr_host.py`):
  una carpeta con `$`, `%` o un espacio ya no rompe la orden ni se
  expande en ella.
- **La AppImage se construye con partes fijas.**
  `tools/bundle-appimage.py` baja la AppImage de Python (3.14.9),
  appimagetool (1.9.1) y su runtime (20251108) en versiones fijas, cada
  una comprobada con su SHA-256 antes de correr, y la imagen de Ubuntu de
  la compilación por su resumen; appimagetool recibe el runtime con
  `--runtime-file`, cuando antes bajaba cada vez el “continuous”. Ya no
  usa la API de GitHub ni un token. Las bibliotecas compiladas se copian
  con sus enlaces como enlaces, y uno que salga de su carpeta detiene la
  construcción. Las pruebas, las compilaciones y los contenedores de
  `tools/release.py` corren sin tokens en el entorno (`build_env`); solo
  Copr, el envío, GitHub y Zenodo los reciben.
- `tools/release.py` marca y envía el commit que compiló y probó, por su
  hash (`HASH:refs/heads/main`), y se detiene si HEAD se movió o cambió
  algún archivo entretanto (también uno nuevo, que iría en los
  paquetes); antes enviaba `main` tal como estuviera en ese momento, con
  cualquier commit hecho durante la publicación.
- El portapapeles se lee hasta su límite (`max_size_mb`) y no más:
  `run_quiet` lee la salida de wl-paste a medida que llega y la detiene
  pasado el límite; antes la leía entera primero (un portapapeles de GB, o
  sin fin, llenaba la memoria durante 3 segundos). El ayudante de X11
  deja fuera los textos mayores que el límite, como ya hacía con las
  imágenes, y `History.items` lee solo las filas que se le piden.
- Solo la plantilla pone el cursor: la marca que deja `{cursor}`
  (U+E000) se quita del portapapeles, del historial y de la salida de las
  órdenes, y las flechas a la izquierda tras pegar son a lo sumo 2000
  (`BACK_MAX`). Un texto copiado con ese carácter movía el cursor, o pedía
  tantas flechas como caracteres tuviera.
- El texto del portapapeles y de los archivos de abreviaturas se muestra
  como texto, nunca como HTML: en los avisos de las filas (`plain_tip`),
  la línea de teclas (“Copiado: …”), las etiquetas de los formularios y
  el cuerpo de las notificaciones (`notify_body`). Un `<img
  src="file:…">` copiado de una página cargaba un archivo, y un `<a
  href>` se volvía enlace.
- En el Flatpak, los valores para una orden del sistema (`ABBR_ARG`,
  `ABBR_INPUT`, las respuestas a las preguntas) ya no van como `--env=` en
  la línea de comandos de `flatpak-spawn`, que cualquier usuario lee en
  `/proc`: van en un archivo de 0600 (`env_file` en `py_abbr_host.py`) que
  el intérprete del sistema lee y borra antes de correr la orden.
- **D-Bus responde solo a quien debe.** El servicio de KRunner responde
  solo a los dueños de `org.kde.krunner`, `org.kde.plasmashell` y
  `org.kde.KWin` (`py_abbr_caller.py`), y su `Run` corre solo un id que
  un `Match` reciente ofreció (`offered_only`). Antes cualquier programa
  del bus de la sesión podía leer con `Match` el portapapeles y su
  historial, y con un id inventado `Run` corría cualquier orden
  (`\x1c|sh(…)`) o pegaba cualquier texto. `QuickPhrase` y
  `QuickPhraseRun`, los de la ventana, responden solo con `quick_phrase`
  activo y si los llama fcitx5; `ReportWindow` y `ReportFocus`, solo a
  KWin; `PauseHistory` acepta de 0 a una semana.
- **Sin bombas de imágenes.** Un PNG o GIF copiado cuya cabecera dice más
  de 25 millones de píxeles (`IMAGE_MAX_PIXELS`) no se guarda: unos KB
  podían decir 20000 × 20000, 1,6 GB al dibujarlo. Las imágenes del
  historial se leen con `QImageReader` y se decodifican del tamaño en que
  se muestran (`scaled_image` en `py_abbr_icons.py`): los iconos a 128 px,
  la vista previa a su altura y a la escala de la pantalla, el arrastre a
  4096 px. Antes cada una se decodificaba entera, y la ventana guardaba
  hasta 300.
- **Un texto copiado ya no puede colgar la ventana.** Los filtros corren
  sobre el portapapeles mientras se escribe, y algunos tardaban minutos con
  un texto preparado: el patrón de `titulo` (40 000 líneas vacías, más de
  un minuto), los de cursiva y enlaces de `format = "markdown"`
  (`"*a "*40000`, casi dos minutos) y `calc` (`(((9**99)**99)**99)**99` no
  terminaba). Ahora corren en tiempo lineal, `calc` rechaza los números de
  más de unas 6000 cifras y un portapapeles de más de 100 000 caracteres
  solo se filtra con Intro (`LIVE_MAX`).
- **Sin devolver contraseñas al pegar.** Si había en el portapapeles una
  contraseña de un gestor, pegar una abreviatura la devolvía como texto
  simple, sin su marca: el historial la guardaba y el gestor ya no podía
  borrarla. Ahora no se devuelve (`clipboard_is_secret` en
  `py_abbr_desktop.py`).
- **Archivos privados.** El historial (`clipboard.sqlite3`, con su `-wal`
  y su `-shm`), los archivos de estado (`usage.json`, `searches.json`,
  `pasting.json`, `added.json`), las copias de la configuración, las
  páginas de ayuda y la ficha del portal quedan en 0600, dentro de carpetas
  de 0700. Antes la umask los dejaba en 0644, en carpetas de 0755, y otros
  usuarios podían leerlos si la carpeta personal estaba abierta. Los
  viejos se corrigen al abrirlos o escribirlos otra vez. `atomic_write`
  escribe 0600 por omisión, `private_dir` hace las carpetas y el historial
  tiene `PRAGMA secure_delete`.
- **Importar sin órdenes escondidas.** `--import-espanso`: un valor que va
  dentro de un marcador (un formato de fecha, un valor por omisión, una
  opción, el disparador de un `match`) ya no puede llevar `|`, que allí
  empezaba filtros: `%Y|sh(…)` en un archivo compartido corría una orden.
  Esas entradas se omiten. Los nombres de campos y variables tienen que ser
  nombres simples (el de una opción entraba sin revisar). Las abreviaturas
  importadas que corren una orden quedan con `lazy = true` (solo con Intro),
  y las notas las nombran. El nombre del archivo queda en su línea de
  comentario.

## 4.12.2 — 2026-12-27

- `build_rpm.py` pone junto al RPM la clave pública de `packaging/`, la que
  se publica, y ya no la exporta del llavero.
- `tests/test_zenodo.py`: la prueba de un depósito de una versión anterior
  vuelve a revisar un `.tar.gz`; renombraba el `.zip` a sí mismo, así que no
  revisaba nada.

## 4.12.1 — 2026-12-17

- La AppImage abre su ventana en sistemas sin las bibliotecas de X11 que
  Qt 6.5 y posteriores necesitan: un Ubuntu 24.04 o un Debian 13 recién
  instalados no tienen `libxcb-cursor`, y la AppImage terminaba enseguida
  con “no Qt platform plugin could be initialized”. Ahora las lleva
  (`libxcb-cursor`, `-icccm`, `-image`, `-keysyms`, `-render-util`,
  `-util`, `-xkb`, `libxkbcommon` y `libxkbcommon-x11`, de Debian 10, fijadas
  por su SHA-256, con sus avisos de copyright) en `opt/x11-libs/`, y
  `packaging/appimage/x11_libs.py`, al final del `sitecustomize.py` de su
  Python, carga cada una solo si el sistema no la tiene (`libxkbcommon` y
  su biblioteca x11, juntas). `docs/TERCEROS_es.md` las enumera.
- El depósito de Zenodo lleva el código de la etiqueta en un `.zip`
  (`py-abbr-VERSIÓN-source.zip`, hecho con `git archive`, con los manuales),
  con su firma, un `SHA256SUMS` firmado y la clave pública; antes era un
  `.tar.gz`, y llevaba al lado los paquetes de la versión, que ahora quedan
  solo en GitHub. `tools/zenodo.py` sigue aceptando un depósito con
  `.tar.gz`, como los borradores de antes.
- `tools/zenodo.py upload --resume [ID]` termina un borrador cuya subida
  Zenodo cortó (un 500, 502 o 504 a medias): conserva los archivos que
  llegaron enteros (por su MD5), borra los dañados o ajenos, sube solo los
  que faltan y sigue con los metadatos y, con `--publish`, la publicación.
  `upload` le da ahora el título al borrador antes de los archivos, para
  que `--resume` lo encuentre, y una subida fallida dice la orden que la
  termina. Seis pruebas nuevas (309 en total).

## 4.12.0 — 2026-12-16

- **Acerca de py-abbr**, en el menú del icono de la bandeja: la versión,
  el autor, la licencia y los enlaces (el código, el DOI de Zenodo, el
  software de otros), con **Copiar las versiones** para avisar de un error
  (`py_abbr_about.py`).

## 4.11.0 — 2026-12-16

- **Un límite para las imágenes del historial.** `max_images_mb` en
  `[clipboard]` (pestaña Portapapeles, “Todas las imágenes”, 100 MB por
  omisión) limita lo que ocupan juntas todas las imágenes; si se pasa,
  salen las más viejas. Las fijadas y la última copiada se quedan, y 0
  quiere decir sin límite.
- **`ex |shuffle` vuelve a mostrar su resultado.** Una cadena se tomaba por
  una orden de la terminal (o por una pregunta a Claude) siempre que su
  texto tuviera `|sh` (o `|ai`), así que `|shuffle` esperaba a Enter. Ahora
  los filtros se leen por su nombre.
- **Un valor equivocado en la configuración ya no impide cargarla.**
  `min_prefix_chars = "a"`, un `disabled_groups` escrito como texto o un
  `paste_keys` que no es tabla vuelven a su valor por omisión, y el resto
  del archivo se carga; antes, los ajustes quedaban aplicados a medias.
- **Configuración, “Cargar de un archivo”** ya no se cae con un archivo
  escrito a mano al que le falta `[settings]` o alguno de sus valores:
  toman los de omisión. Un prefijo que llega con Importar o Restaurar
  ahora reinicia KRunner al guardar.
- **La vista previa de la configuración corre las órdenes aparte.** Una
  abreviatura con `{cmd:…}` (o una que le pregunta a Claude, con Probar
  ahora) dice “Ejecutando…” mientras trabaja, en vez de congelar el
  diálogo.
- **KRunner no espera a las órdenes cuando lo lista todo.** Con la palabra
  clave sola, una abreviatura con `{cmd:…}` dice que se pulse Enter, y
  corre en un hilo al pulsarlo. `{clipboard|sh(…)}` también cuenta ya como
  orden: no corre con cada tecla.
- En X11, la última entrada vuelve a un portapapeles vacío solo si no se
  copió nada entretanto.
- Si copiar falla antes de pegar, py-abbr lo dice y sigue respondiendo;
  antes esperaba ese pegado para siempre.
- `--replace-klipper` también cambia `history = 'klipper'` escrito con
  comillas simples o sin comillas.
- Los conteos de uso, la nota de lo que se está pegando y las imágenes del
  historial se escriben enteros o no se escriben (una sola función,
  `atomic_write`, para todos esos archivos): otro proceso nunca lee medio
  archivo.
- Los resultados de “Filtros” quedan en un solo grupo también en español,
  y un error en la ventana dice “error” en el idioma de la interfaz.
- `build_rpm.py --mock` firma los paquetes que mock reconstruye antes de
  copiarlos a `dist/`; y todos los paquetes (también el ZIP y el Flatpak,
  no solo el tarball) se niegan a llevar un archivo con una clave privada.
- El historial del portapapeles cierra sus conexiones a la base de datos,
  añade sus columnas nuevas una vez por proceso (dos procesos a la vez ya
  no chocan) y, al arrancar, borra las imágenes que ninguna entrada usa
  (las que dejó un guardado interrumpido). En X11 su ayudante no manda
  imágenes mayores que `max_size_mb`.
- La ventana libera cada menú del clic derecho, guarda a lo sumo 300 iconos
  y descarta los resultados de órdenes ya caducados; el diálogo de
  configuración mide una vez el nombre más ancho, así que una lista larga
  de abreviaturas vuelve a dibujarse rápido.
- Menos trabajo con cada tecla: el archivo de usos se mira una vez por
  consulta, y lo que usa cada plantilla (órdenes, preguntas, Claude) se
  calcula una vez hasta que cambian las abreviaturas.
- Abrir la ayuda ya no rehace la página de la lista (que corre cada
  `{cmd:…}`), salvo que falte; la ayuda toma del propio programa los
  rangos de las opciones, y dice que `clip` muestra el historial propio de
  py-abbr (o el de Klipper).
- `tools/release.py`: antes de compilar revisa que GitHub no tenga nada
  que falte en esta copia; a Copr le manda el RPM de código ya hecho y
  firmado; el depósito de Zenodo se reúne y se comprueba antes de subir
  nada, y `main` y la etiqueta suben juntas (`--atomic`). `tools/test.py`
  detiene un archivo de pruebas que tarde más de diez minutos. Las pruebas
  del motor esperan lo que esperan, no un tiempo fijo.
- Al copiar con `wl-copy` o `xclip` se les espera a lo sumo tres segundos
  para que tomen el texto: un programa colgado ya no congela py-abbr.
- Código compartido en lugar de repetido: el campo del atajo de los
  diálogos de bienvenida y de configuración (`py_abbr_widgets.py`), la
  carga de los scripts de KWin, la lectura y la escritura con `wl-copy` y
  `xclip`, la prueba de lo que manda texto a Claude y la copia de los RPM a
  `dist/`. El diálogo de configuración llena y lee sus opciones y los
  campos de una abreviatura a partir de dos tablas (`BOUND`,
  `ENTRY_FIELDS`); pruebas nuevas revisan que cada opción y cada campo
  vuelvan sin cambios.
- Los dos módulos más grandes se dividen: la lectura y la escritura del
  archivo de configuración, sin Qt, pasan a `py_abbr_settings_io.py`; los
  iconos dibujados a `py_abbr_icons.py`, la lista de resultados a
  `py_abbr_results.py` y el icono de la bandeja a `py_abbr_tray.py`.
- El diálogo de configuración, el formulario de las preguntas y los
  diálogos para editar una entrada y sugerir un ejemplo toman su tamaño en
  proporción a la letra: con una letra más grande tienen más sitio.
- Se espera a los procesos de `wl-paste` que el historial detiene (ya no
  quedan zombis hasta que py-abbr termina), y las órdenes que aún esperan
  en la ventana se descartan al salir.
- Pruebas nuevas de `tools/release.py` (`tests/test_release.py`): el orden
  de la publicación, el envío atómico y las notas sacadas del registro de
  cambios.
- La interfaz en español, el manual en español y los demás textos citan
  con “ ” (y ‘ ’ por dentro) en lugar de comillas angulares; el filtro
  `quotes` y sus ejemplos las siguen escribiendo cuando se les piden.
- Las cadenas de documentación de los módulos están todas en español; los
  textos de `--help` de `py_abbr.py`, `build_rpm.py` y `build_zip.py`
  siguen en inglés, en una constante propia (`HELP`).

## 4.10.0 — 2026-12-12

- **Un punto rojo en el icono de la bandeja mientras hay una contraseña
  copiada.** Cuando el portapapeles o la selección guardan lo que un
  gestor de contraseñas marca como secreto, el icono de py-abbr en la
  bandeja lleva un punto rojo, y su ayuda emergente dice dónde está la
  contraseña; el punto se va al copiar otra cosa. La idea viene del
  Portapapeles de Plasma (plasma-workspace, Plasma 6.9).

## 4.9.0 — 2026-12-11

- **La abreviatura pegada se queda en el historial del portapapeles.**
  Hasta ahora, con `restore_clipboard` activo, el historial propio de
  py-abbr la dejaba fuera. Ahora la guarda, y un ajuste nuevo,
  `erase_after_paste` (“Borrar del historial del portapapeles después de
  pegar”, pestaña General, `false` por omisión), la deja fuera como
  antes.

## 4.8.1 — 2026-12-09

- El guion de publicación (`tools/release.py`) pone la etiqueta con
  nicolasvaughan@proton.me, la dirección de la clave de firma, como la de
  quien etiqueta, para que GitHub la muestre como verificada; los commits
  conservan la suya.
- **Los paquetes ya no dejan fuera ningún archivo.** Faltaba
  `docs/DESCRIPCIÓN_es.md` en el RPM, el código fuente, el ZIP y el
  Flatpak: `git ls-files` escribe entre comillas los nombres que no son
  ASCII, y la compilación los tomaba por archivos que no existían. Ahora
  lee la lista con `-z`.
- **Los guiones de instalación están en Python**, como en mis otros
  runners: `./install.py` y `./uninstall.py` reemplazan a `install.sh` y
  `uninstall.sh`, con las mismas opciones (`--clean`, `--replace-klipper`,
  `--keep-klipper`, `--purge`), y escriben los mismos archivos.
  `./install.py --uninstall` equivale a `./uninstall.py`. La AppImage los
  corre con su propio Python (`install`, `uninstall`).
- `tools/bundle-appimage.py` funciona también con podman sin root: los
  archivos que hace el contenedor ya no quedan de otro de sus usuarios.

## 4.8.0 — 2026-12-03

- **Una AppImage y un Flatpak**, en cada versión de GitHub, firmados como
  lo demás. La AppImage trae su propio Python 3.14, PyQt6, dbus-python y
  PyGObject; `py-abbr-4.8.0-x86_64.AppImage install` la registra en
  KRunner, en el menú de aplicaciones y en los atajos. El Flatpak
  (`flatpak install --user py-abbr-4.8.0-x86_64.flatpak`) usa el runtime de
  Flathub, `org.freedesktop.Platform` 26.08. No es un sandbox de verdad: ve
  el bus de la sesión y los archivos del sistema, y corre `wl-copy`,
  `ydotool`, `kdialog` y los demás programas en el sistema con
  `flatpak-spawn --host`, para poder hacer todo lo que hace el RPM. Todos
  los paquetes comparten la configuración de `~/.config/py-abbr`.
- `tools/bundle-appimage.py` y `tools/bundle-flatpak.py` los hacen, y
  corren las pruebas con el Python de cada paquete; `tools/release.py` hace
  los dos (`--no-appimage` y `--no-flatpak` los dejan fuera).
- `install.sh` puede escribir las órdenes de la AppImage en los archivos
  que hace, en lugar del Python de la carpeta.

## 4.7.1 — 2026-12-02

- **Un manual del usuario**, en inglés y en español (`docs/MANUAL_en.pdf`,
  `docs/MANUAL_es.pdf`): todo lo que dice el README, ordenado como manual,
  con imágenes de la ventana y de cada pestaña de la configuración, una
  tabla de las teclas y un índice analítico. El RPM instala ambos con su
  documentación.
- **Imágenes** en el README, y `tools/screenshots.py`, que las hace en los
  dos idiomas sin pantalla, con los ejemplos que trae el programa.

## 4.7.0 — 2026-12-02

- **Emojis por su nombre.** `emoji star` muestra ⭐, 🌟, 🌠 y los demás
  emojis cuyo nombre o palabras clave tienen lo escrito; Intro copia
  uno. Los nombres son los de Unicode (CLDR, del paquete
  `cldr-emoji-annotation` de Fedora, que el paquete ahora recomienda),
  en inglés, en el idioma de la interfaz y en los de la nueva opción
  `emoji_languages` (`["es"]`: `emoji estrella`); las tildes no
  importan. Los tonos de piel salen solo si una palabra los pide
  (`emoji thumbs up medium`), y las banderas por su país
  (`emoji flag colombia`). Los símbolos corrientes quedan para `char`.
  También en KRunner. En la ventana cada fila muestra su emoji en
  grande, como icono; donde Qt no puede dibujar la fuente de emojis en
  color (el PyQt6 instalado con pip), se dibuja en blanco y negro, y una
  bandera con el código de su país.

## 4.6.1 — 2026-12-02

- **Una búsqueda más amplia.** También se buscan las palabras del texto
  de cada abreviatura, después del nombre, la descripción y las palabras
  clave (`regards` encuentra la que escribe “Best regards”), y una
  búsqueda de varias palabras encuentra las abreviaturas que las tienen
  todas, en cualquier orden. También en KRunner.
- **Una ventana más suave.** Aparece con un fundido al abrirse y
  desaparece igual al cerrarse (Esc, el atajo, un clic en otra parte), en
  unos 0,15 s, a la velocidad de las animaciones de Plasma; al cerrarse
  para pegar sigue siendo inmediata. Tiene una sombra suave, una lupa en
  la línea de búsqueda, un texto de ayuda más corto y más aire adentro.
  `shadow` y `animate` en `[window]` (la pestaña Apariencia) los quitan.
- **La ventana muestra las 10 últimas abreviaturas usadas** al abrirse
  (`recent_count` vale ahora 10 por omisión, no 5), y tiene sitio para 10
  resultados sin desplazarse (`rows`, ahora 10, no 8). Un `recent_count`
  o un `rows` escritos en el archivo quedan como están.
- **Cuando nada coincide** se ofrecen las abreviaturas marcadas con
  `fallback = true`, con todo lo escrito como su texto. Los ejemplos
  traen una, `web`, una búsqueda en la web; el formulario tiene una
  casilla para ello.
- **Erratas mientras se escribe.** Desde 4 letras, un nombre cuyo
  comienzo tiene una errata se encuentra antes de terminarlo (`signf` y
  `sgino` encuentran `signoff`; una errata cada cuatro letras, y dos
  letras cambiadas de sitio cuentan como una). Y entre nombres hallados
  por igual va primero el más cercano: `isod` antes que `isodt`.
- **Búsquedas anteriores.** En la ventana, Ctrl+Arriba y Ctrl+Abajo
  traen lo que se escribió antes de elegir un resultado, solo lo que
  contiene lo que hay en la línea. Se guardan las 100 últimas en
  `~/.local/state/py-abbr/searches.json`.
- **Las órdenes no detienen la ventana.** En la ventana, una abreviatura
  con `{cmd:…}` se calcula en otro hilo: su fila dice “Ejecutando…” y se
  llena cuando la orden termina, y se puede seguir escribiendo. KRunner
  la calcula como antes.
- **Tres ejemplos más:** `GPL` (el identificador SPDX de la GPL 3 o
  posterior), `gclone` (`git clone --depth=1` de la dirección que está en
  el portapapeles) y `c&p` (“commit and push”).
- **Los atajos de siempre.** Los primeros pasos proponen Meta+Alt+Espacio
  para la ventana (Done lo pone). El paquete e `install.sh` instalan un
  esquema de atajos de Plasma, “py-abbr (Meta+Alt+Espacio, Meta+V)”, que
  da las dos teclas de una vez: Preferencias del sistema → Atajos →
  Importar, y elegirlo en la lista.
- **El diálogo de configuración abre en la última pestaña usada**
  mientras el programa corre (tras un arranque nuevo, en General), y en
  las abreviaturas cuando se abre sobre una (Alt+E, Ctrl+N).
- **Arreglos.** Ctrl+C en la terminal, y `pkill`, cierran el programa
  como es debido (antes Ctrl+C terminaba con un TypeError sobre el icono
  de la bandeja). `calc` ya no imprime un aviso de Python cuando el
  portapapeles tiene un texto que no es una cuenta, como una orden con
  `\.`.
- **`tools/examples.py`** muestra las abreviaturas propuestas en GitHub
  para los ejemplos (“Suggest for the Examples…”), dice qué mirar en cada
  una, añade las elegidas a `abbreviations.toml` y, una vez publicadas,
  cierra sus incidencias con un agradecimiento.

## 4.6.0 — 2026-12-02

- **Diecisiete temas de color más**, de los temas de Doom Emacs (doom-themes):
  Doom One y One Light, Vibrant, Dracula, Gruvbox y Gruvbox Light, Tokyo
  Night, Palenight, Material, Zenburn, Nord Light, Tomorrow Day, Nord
  Aurora, Ayu Dark, Mirage y Light, y Moonlight. Sus
  colores son los de doom-themes, y todos pasan la misma prueba de
  contraste que los demás. Están en el menú Colores de la pestaña
  Apariencia, después de una raya, y en `color_scheme`.
- **La ventana se ajusta a lo que muestra.** La lista tiene la altura de
  sus resultados (hasta `rows`), y la vista previa la de su texto (hasta
  `preview_lines`).
- **Una línea de teclas más corta.** Muestra las teclas del resultado
  elegido y lo que hace Enter con él (“Intro pregunta y copia”, “Intro
  abre”); F1 las muestra todas.
- **Filas más limpias.** “found in the description” (ya lo dice la
  negrita) y “press Enter, then fill in the prompt” ya no se repiten en
  cada fila; la abreviatura que pregunta algo antes lleva “…” tras el
  título. La pista de la fila lo tiene todo. KRunner muestra lo mismo que
  antes.
- **Cuando nada coincide**, una línea gris en la lista dice qué probar.
- **La primera tecla se busca enseguida**; las siguientes, como antes,
  cuando se deja de escribir 30 ms.
- **Guardar en un archivo… y Cargar de un archivo…**, junto a Restaurar…
  en la fila Copias de la pestaña General del diálogo de configuración:
  los ajustes y las abreviaturas en el archivo que se elija, y de vuelta;
  al cargar se pregunta si tomar todo, solo los ajustes o solo las
  abreviaturas.

## 4.5.0 — 2026-12-02

- **Preguntarle a Claude.** Una abreviatura con `ai = "una instrucción"`
  le manda un texto a Claude al pulsar Intro, y pega o copia la
  respuesta: `ai = "Reformulate this better in English."`. El texto es
  lo que se escribe después del nombre, o si no el portapapeles (o la
  expansión de `text`, si la hay). El filtro `ai(…)` hace lo mismo dentro
  de las plantillas y las cadenas. Mientras se escribe no se manda nada.
  A Claude se llega con la orden `claude` de Claude Code (la de entrada,
  con la cuenta propia y sin clave) o con la API de Anthropic
  (`python3-anthropic` y una clave): `[ai]` en el archivo, o la pestaña
  General de la configuración.

- **El orden de la lista** del diálogo de configuración: por grupo, como
  en el archivo, por nombre, las más nuevas primero, las más usadas o las
  usadas por última vez, en un menú junto al filtro. Solo cambia la
  lista; el archivo guarda su orden. Para “las más nuevas”, py-abbr anota
  ahora cuándo apareció cada abreviatura; las que ya estaban no tienen
  fecha y van al final.
- **Cuántas recientes** muestra la ventana al abrirse (`recent_count` en
  `[window]`, 5 de entrada, de 1 a 30).

- **Proponer para los ejemplos…** En el diálogo de configuración, el clic
  derecho en una abreviatura la propone para los ejemplos que trae
  py-abbr: se muestra como TOML, para corregirla, con un aviso si algo
  parece personal, y el navegador abre una incidencia nueva en GitHub
  con ella. Nada se envía hasta que se la mande allí. El clic derecho
  también la duplica o la quita.

- **Corregido:** un resultado con un byte NUL (`|unbase64` de datos
  binarios) rompía toda la respuesta a KRunner, y habría roto la de la
  Frase rápida. Ese byte se muestra ahora como ␀; Intro sigue copiando el
  texto tal cual.
- Las líneas de cada pegado (“paste: …”), que quedaban de la búsqueda de
  un error, se escriben solo con `PY_ABBR_DEBUG=1`.
- Las explicaciones de las opciones del diálogo de configuración son
  ahora sugerencias que aparecen al pasar el ratón sobre una opción, en
  vez de textos bajo cada una, que ocupaban mucho espacio (y perdían sus
  últimas líneas cuando una pestaña era más alta que el diálogo). Las
  pestañas se desplazan cuando hace falta.

## 4.4.0 — 2026-12-02

- **Búsqueda aproximada.** Desde 3 letras se encuentran también los
  nombres que tienen las letras escritas en el mismo orden, con otras en
  medio: `mcrns` encuentra `macrons`. Van después de todas las demás
  coincidencias, primero las más cercanas, con “las letras de …” debajo.
  `fuzzy = false` en `[settings]` (o la pestaña General) la apaga.
- **Grupos en la ventana.** `#` lista todas las abreviaturas por grupo,
  cada una bajo su nombre; `#lat`, solo los grupos que empiezan así, y
  `#lat sig` busca en ellos. Cuando los resultados de una búsqueda vienen
  de más de un grupo, van juntos bajo el nombre de su grupo, como en
  KRunner. `group_headers` en `[window]` (pestaña Apariencia) quita los
  nombres.
- **Los atajos globales en el diálogo de configuración** (Plasma): un
  campo Atajo en la pestaña Ventana abre la ventana, y otro en la pestaña
  Portapapeles abre el historial. Muestran las teclas de ahora, también
  las puestas a mano en Preferencias del sistema, que pasan a la entrada
  propia de py-abbr cuando cambian. Las teclas que tiene otro programa no
  se toman: el diálogo dice cuál es.
- **Primeros pasos:** la primera vez que se abre la ventana, para quien
  nunca usó py-abbr, un diálogo pequeño ofrece el atajo, arrancar con la
  sesión y (en Plasma, si Klipper corre) reemplazar a Klipper.
  `py-abbr app --welcome` y el menú del icono lo vuelven a mostrar.
- **Arrastrar un resultado** fuera de la ventana: a un documento, a un
  correo, al navegador (como enlace, con `action = "open"`) o, si es una
  imagen del historial, al gestor de archivos. Las abreviaturas con
  formato van como texto con formato.
- **El portapapeles como estaba, después de pegar.** Medio segundo
  después de pegar una abreviatura vuelve lo que había en el
  portapapeles, y la abreviatura no queda en el historial.
  `restore_clipboard = false` en `[settings]` (pestaña General) lo deja
  como antes. Pegar una entrada del historial la sigue dejando en el
  portapapeles.
- **Pausar el historial**, desde el menú del icono de la bandeja (5
  minutos, una hora o hasta reanudarlo) o con `py-abbr app
  --pause-history [MINUTOS]` y `--resume-history`. La descripción
  emergente del icono dice que está en pausa.
- **Textos que no se guardan, y entradas viejas olvidadas:** `ignore` en
  `[clipboard]` (pestaña Portapapeles, “No si coincide con”) recibe
  expresiones regulares; un texto copiado que coincida con alguna no se
  guarda. `max_age_days` (“Olvidar tras”) olvida las entradas que no se
  usaron en tantos días; las fijadas se quedan.
- **Ctrl+N sobre una entrada del historial** crea una abreviatura nueva
  con su texto (con las llaves dobladas, para que sigan siendo llaves).
- **Abreviaturas para algunos programas:** `apps = ["kate"]` ofrece una
  abreviatura solo cuando se escribe en esos programas, y la pone primero
  allí en la lista de la palabra clave sola. En Plasma lo dice un script
  de KWin, que se carga solo si alguna abreviatura tiene `apps`; en otros
  escritorios se ofrecen en todas partes. Un campo “Solo en” en la
  configuración.
- **Más en el historial:** debajo de cada entrada, cuándo se copió y de
  qué programa; `clip img`, `clip pin` y `clip today` (o `imagen`,
  `fijadas`, `hoy`) listan solo las imágenes, las fijadas o las de hoy;
  Mayús+flechas (o Ctrl+clic) eligen varias entradas, que Intro copia y
  Ctrl+Intro pega juntas, una por línea; Alt+E edita una entrada, su
  texto o una nota, y `clip` busca también en las notas; el menú de la
  bandeja tiene las últimas diez copias.
- **Selección y portapapeles a la par** (`sync_selection` en
  `[clipboard]`, apagado de entrada): lo seleccionado se copia, y lo
  copiado queda seleccionado.
- **La Frase rápida de fcitx5** (`quick_phrase` en `[settings]`,
  apagada de entrada): su tecla (Super+`) y el nombre escriben las
  abreviaturas en cualquier programa que use fcitx5, también las
  terminales, sin el portapapeles. Las fijas van en un archivo de frases;
  para las demás, un complemento pequeño (pide fcitx5-lua) le pregunta a
  la ventana en marcha, así que las fechas y el portapapeles están al día,
  y lo que hay que correr primero lo corre y lo pega py-abbr. El texto
  escrito va tras dos puntos: `tr:hello`.
- **`char`: caracteres por su nombre.** `char alpha` da α, `char e
  acute` da é; también `char U+00E9`, y un carácter pegado muestra su
  nombre.
- **Ctrl+Mayús+Intro pega sin formato** (`key_plain`), también una
  abreviatura con formato.
- **Copias de seguridad con fecha.** Cada guardado del diálogo de
  configuración deja una copia del archivo en
  `~/.local/state/py-abbr/backups/` (las últimas 20); “Restaurar una
  copia de seguridad…”, en la pestaña General, carga una, que se escribe
  al guardar.
- **Corregido:** una abreviatura con un error no tenía grupo en la
  ventana.
- **Corregido:** con el Portapapeles apagado en la bandeja de Plasma, cada
  lectura del portapapeles escribía tres líneas `ERROR:dbus.proxies:
  Introspect error … /klipper`: plasmashell conserva el nombre de Klipper
  en el bus, pero no su objeto. py-abbr ya no inspecciona el objeto, y da
  a Klipper por activo solo si contesta (el aviso sobre Klipper miraba
  solo el nombre).

Las ideas vienen de clipse, espanso, CopyQ, Beeftext, clipcat, diodon y
GPaste (docs/TERCEROS_es.md).

## 4.3.0 — 2026-12-01

- **`py-abbr app --replace-klipper`** hace que el historial del
  portapapeles de py-abbr reemplace a Klipper en Plasma: quita el
  Portapapeles de la bandeja del sistema, le da Meta+V a `py-abbr app
  --clip` (Klipper lo pierde; si lo tiene otro atajo, no se toca), pone
  `history = "own"` y arranca la ventana con la sesión. `--use-klipper` lo
  deshace. `install.sh` pregunta si hacerlo (`--replace-klipper` y
  `--keep-klipper` responden antes); con el RPM, la ventana lo dice una
  vez, en una notificación, cuando Klipper también guarda el portapapeles.
- **Una pestaña Apariencia** en la configuración, con la fuente y los
  colores (antes en la pestaña Ventana) y opciones nuevas para la lista y la
  ventana: la densidad (compacta, una línea por resultado; normal;
  holgada), los números de Alt+1…9, los iconos, las filas alternas, la
  línea de teclas, la altura y la fuente de la vista previa, la opacidad,
  las esquinas redondeadas o rectas y el borde. Son `density`, `numbers`,
  `icons`, `alternate_rows`, `key_hints`, `preview_lines`, `preview_font`,
  `opacity`, `corners` y `border` en `[window]`. Las ideas vienen de CopyQ
  y clipmenu (docs/TERCEROS_es.md).
- **Corregido:** en Wayland, la ventana centrada (o en la parte de
  arriba) aparecía primero donde la ponía KWin, a la izquierda, y luego
  saltaba a su sitio. Ahora un guion de KWin la espera y la ubica en cuanto
  KWin la recibe, antes de dibujarla.
- **Corregido:** la entrada que arranca la ventana con la sesión podía
  nombrar un Python pasajero (una de las compilaciones temporales de uv,
  cuando la ventana se había abierto con `uv run`); borrado ese Python, la
  ventana ya no arrancaba y nadie guardaba el portapapeles. Ahora la
  entrada dice `py-abbr app` con el paquete, y nunca un Python de una
  carpeta de caché o temporal; la ventana reescribe al arrancar una entrada
  que ya no sirve.
- Las versiones se publican solo en GitHub, ya no en Codeberg, y cada una
  se deposita también en Zenodo (`tools/zenodo.py`).

## 4.2.0 — 2026-12-01

- **Temas de color**, como en py-pdftools: además de los colores del
  sistema, Breeze y Breeze Dark (los colores de KDE), Nord, Solarized
  Light, Solarized Dark, Sepia y Alto contraste. Se eligen en la pestaña
  Window del diálogo de configuración (`color_scheme` en `[window]`) y
  colorean la ventana y el menú de su bandeja, el diálogo de configuración
  y el formulario de las preguntas. La ventana cambia al instante. Los
  valores viejos `light` y `dark` se leen como Breeze y Breeze Dark.
- **Teclas de la ventana**: Intro copia, y **Ctrl+Intro** copia, cierra la
  ventana y pega (antes era Mayús+Intro). Estas teclas, y las de la
  plantilla, la edición y la configuración, se cambian en una pestaña
  nueva, Keys, del diálogo de configuración (`key_…` en `[window]`); la
  línea bajo los resultados muestra las teclas vigentes.
- **Espera para pegar**: cuánto espera la ventana después de cerrarse
  antes de pegar, `paste_delay` en `[window]`, medio segundo por omisión.
- **Ventana centrada**: `center` en `[window]` la abre en el medio de la
  pantalla en lugar de la parte de arriba. En Plasma con Wayland, donde un
  programa no puede ubicar sus ventanas, la ubica un pequeño script de KWin.
- **Más en la ventana**: Alt+1 … Alt+9 copian el resultado con ese
  número; Ctrl+C copia y deja la ventana abierta (con texto elegido en la
  línea, copia ese texto); Ctrl+N hace una abreviatura nueva, con el
  nombre de la palabra escrita y el portapapeles como texto; Tab completa
  el nombre de la abreviatura, el filtro o la orden elegidos. El ratón:
  doble clic copia, el botón del medio pega, el derecho abre un menú de
  acciones. Las letras escritas van en negrita en los resultados; las
  abreviaturas en Markdown y HTML se ven con formato en la vista previa; y
  `recent` muestra las últimas cinco usadas al abrir la ventana. Alt+clic y
  arrastrar mueve la ventana, que no tiene barra de título (la mueve el
  sistema de ventanas, también en Wayland).
- **La interfaz en español**: `language` en `[settings]` (en la pestaña
  General: automático, English o Español) cambia la ventana, el menú de la
  bandeja, el diálogo de configuración, el formulario, los resultados en
  KRunner y las notificaciones. Automático es español cuando el sistema
  está en español. Las páginas de ayuda y de la lista y el README siguen en
  inglés. Una prueba revisa que cada texto del diálogo tenga su versión en
  español.
- **Un historial del portapapeles propio**, para no necesitar Klipper:
  texto e imágenes, y si se quiere la selección primaria. `clip` en la
  ventana (o `ex clip` en KRunner) lo lista, y `py-abbr app --clip` abre la
  ventana en él (para un atajo como Meta+V): Intro copia, Ctrl+Intro pega,
  Ctrl+P fija, Mayús+Supr borra. Lo que un gestor de contraseñas marca
  como secreto, y lo copiado en programas excluidos, no se guarda nunca; la
  última entrada vuelve cuando el portapapeles se vacía. Lo guarda la
  ventana mientras corre: en Wayland con `wl-paste --watch` (KWin y los
  escritorios wlroots), en X11 y GNOME con un pequeño ayudante. Una
  pestaña Portapapeles en la configuración, y `[clipboard]` en el archivo;
  `history = "klipper"` conserva el de Klipper, como antes. Las ideas
  vienen de CopyQ, cliphist, GPaste, diodon, greenclip, clipse y clipcat
  (docs/TERCEROS_es.md).
- **`--no-tray`**, como en py-pdftools: `py-abbr app --no-tray` (o
  `py_abbr_app.py --no-tray`) corre esta vez por su cuenta, junto a la
  copia que pueda estar corriendo, sin icono en la bandeja, y termina al
  cerrarse su ventana (cuando acaba lo que pegaba o preguntaba). Sirve para
  probar una versión desde el código sin cerrar la instalada. No va con
  `--hidden`.
- Las opciones que son solo de KRunner (la palabra clave) están en una
  pestaña propia, KRunner, la última del diálogo de configuración.
- Una prueba revisa que el texto de cada tema se lea (4,5 a 1); Breeze
  conserva la selección azul de KDE.
- El resultado elegido quedaba sin marcar después de cambiar las opciones
  de la ventana, y Enter no tenía qué copiar.
- **Un proyecto de uv**: `pyproject.toml` y `uv.lock`, para correr el
  programa y sus pruebas desde la carpeta con `uv sync` y `uv run` (véase
  el README). No es un paquete de Python; el RPM y el ZIP siguen igual.
  `tools/release.py` corre también las pruebas en su entorno, después de
  revisar que `uv.lock` siga al día (`--no-uv` lo salta).
- `docs/THIRD-PARTY.md` y `docs/TERCEROS_es.md`: el software que usa
  py-abbr y los colores tomados de Breeze, Nord y Solarized, con sus
  autores y licencias.

## 4.1.0 — 2026-12-01

- **El programa se llama py-abbr también en pantalla**, no
  “Abbreviations”: en el menú de aplicaciones (su descripción,
  “Abbreviation expander”, lo sigue encontrando), la ventana, el icono de
  la bandeja, las notificaciones, el diálogo de configuración, las
  preguntas, las páginas de ayuda y de la lista (“py-abbr Help”, “py-abbr
  List”), la lista de complementos de KRunner y el grupo de sus
  resultados. La pestaña Abbreviations del diálogo conserva su nombre,
  porque contiene las abreviaturas.
- **Ctrl+,** en la ventana abre el diálogo de configuración (y cierra la
  ventana), como en muchos programas. El menú de la bandeja lo muestra
  junto a Settings.

## 4.0.2 — 2026-12-01

- La entrada de la ventana en el menú de aplicaciones se encuentra también
  escribiendo “py-abbr” (o el nombre viejo, “krunner-abbr”); antes solo la
  encontraban “Abbreviations” y algunas palabras como “snippet”.

## 4.0.1 — 2026-12-01

- **En Copr.** `sudo dnf copr enable nivaca/py-abbr` y `sudo dnf install
  py-abbr` lo instalan en Fedora 44, 45 y Rawhide. `tools/release.py
  --publish` manda allí cada versión (`--no-copr` para no hacerlo).
- Las pruebas de la ventana no se podían cargar donde no hay Qt (como en
  las compilaciones de Copr), en lugar de saltarse.
- `install.sh` y `uninstall.sh` detienen el runner y la ventana sin
  importar desde qué carpeta se iniciaron: un runner iniciado por un
  enlace a la carpeta (como `~/dev`) seguía con el código viejo.

## 4.0.0 — 2026-12-01

- **Un nombre nuevo: py-abbr.** Ya no es solo un complemento de KRunner,
  así que krunner-abbr era un nombre engañoso. Los repositorios, el
  paquete, la orden (`py-abbr`, `py-abbr app`, `py-abbr settings`), los
  módulos (`py_abbr*.py`) y las carpetas tienen el nombre nuevo.
- La configuración y la cuenta de uso pasan solas, la primera vez, de
  `~/.config/krunner-abbr` y `~/.local/state/krunner-abbr` a
  `~/.config/py-abbr` y `~/.local/state/py-abbr`. Queda un enlace con el
  nombre viejo, y una carpeta que era un enlace pasa como enlace. No se
  mueve nada si la carpeta nueva ya existe.
- El RPM `py-abbr` reemplaza a `krunner-abbr` al actualizar (Obsoletes).
- En KRunner no cambia nada: el complemento conserva su nombre, su palabra
  clave y su servicio D-Bus. `krunner_abbr.py` y `krunner_abbr_app.py`
  quedan como pequeños lanzadores de los archivos nuevos, así que lo que
  `install.sh` registró antes sigue funcionando hasta que se vuelva a
  correr. Un arranque con la sesión de la ventana hecho por la 3.0.0 se
  actualiza solo.
- La clave de firma se publica como `RPM-GPG-KEY-py-abbr` (es la misma).

## 3.0.0 — 2026-12-01

- **Una ventana sin KRunner.** `krunner_abbr_app.py` (`krunner-abbr app`
  con el RPM) es una ventanita de búsqueda con las mismas abreviaturas,
  filtros y configuración, para Plasma y para otros escritorios. Un atajo
  global con esa orden la muestra o la esconde; queda en segundo plano,
  con un icono en la bandeja donde la hay. Mayús+Enter pega. Usa PyQt6, o
  PySide6 cuando este funciona.
- Los resultados y lo que hace Enter están ahora en un solo módulo,
  `krunner_abbr_engine.py`, que usan KRunner y la ventana. El runner de
  KRunner funciona como antes.
- Fuera de KWin, la ventana donde se pega se averigua con `xprop` en X11.
- La ventana es solo la línea de búsqueda mientras no se escribe nada,
  como en KRunner; los resultados y la vista previa se abren debajo al
  escribir.
- El icono de la bandeja es propio del programa: una tecla con “ab” y
  tres puntos, dibujada con el color del texto del tema. El icono de
  portapapeles de antes lo hacía parecer un gestor del portapapeles. La
  entrada del menú de aplicaciones usa la misma tecla, como icono propio
  (`io.github.nivaca.AbbrApp.svg`), blanca con letras oscuras.
- El diálogo de configuración tiene una pestaña Window, con las opciones de
  la ventana en una tabla nueva `[window]` del archivo: fuente y tamaño,
  colores (como el sistema, claros u oscuros), ancho, número de
  resultados visibles, la vista previa, cerrarse al perder el foco, el
  icono de la bandeja y arrancar con la sesión (escondida en la bandeja).
  La ventana sigue los cambios al instante. Las explicaciones de la
  pestaña General dicen qué opciones son solo para KRunner.
- El RPM ya no exige Plasma (`plasma-workspace`), así que se puede
  instalar en GNOME y otros escritorios para usar la ventana. Recomienda
  PyQt6 o PySide6, y `kdialog` solo cuando Plasma está.
- El diálogo de configuración y el formulario usan PyQt6 o PySide6, el
  que funcione (primero PyQt6). PySide6 se cae cuando su `shiboken6` es de
  otra versión (una copia de pip en `~/.local` encima de la de Fedora), y
  entonces el diálogo no se abría.
- Más rápido: el portapapeles se lee una vez por consulta, no una vez por
  cada abreviatura que lo usa (la lista completa tarda 5 ms en vez de 14);
  el atajo de la ventana responde en unos 35 ms, porque la orden solo carga
  D-Bus cuando la ventana ya está abierta.
- El código está reorganizado: cada módulo importa lo que necesita, sin la
  vieja fachada de `krunner_abbr.py`, y la ventana tiene su propio módulo.
- Pruebas: `tools/test.py` las corre todas a la vez (50 pruebas), también
  en el `%check` del RPM.
- Versiones firmadas: el RPM siempre se firma y se comprueba, y
  `tools/release.py` hace el RPM, el ZIP y el código fuente con sus firmas y
  `SHA256SUMS`. Los metadatos del paquete usan nicolasvaughan@proton.me.
- `build_rpm.py` copia también el RPM más reciente en `dist/`, en lugar
  de los anteriores que hubiera allí.
- Los archivos compilados de `__pycache__` ya no están en el repositorio,
  y `dist/` se ignora.

## 2.0.1 — 2026-11-17

- Se necesita Python 3.14 o posterior (antes, 3.11): el runner, el
  diálogo de configuración y los scripts de construcción se detienen con
  un mensaje en un Python anterior, y el RPM lo exige.
- Un filtro nuevo, `utf16`, convierte unidades de código UTF-16 en texto:
  `\uD83D\uDE00` dentro de un texto, o solo las unidades (`D83D DE00`,
  `U+00E9`), se convierten en 😀 y é. Los pares sustitutos se unen.
- La versión publicada trae un zip, `krunner-abbr-2.0.1.zip`, con el
  programa entero: se descomprime y se ejecuta `./install.sh` en su
  carpeta.

## 2.0 — 2026-10-29

- **Pegar con `|paste`.** Enter copia el resultado; para pegarlo además,
  se escribe `|paste` al final de la consulta (`ex isod|paste`, `ex
  |upper|paste text`). El resultado dice "Enter pastes" antes de pulsar
  Enter. Desaparecen el ajuste `enter_pastes` y el botón Copy and paste.
- El pegado pasa por el portal de "control remoto" de Plasma, así que no
  hace falta nada más: Plasma pide permiso una vez, y el permiso se
  guarda en `~/.local/state/krunner-abbr/portal-token`. `ydotool` se usa
  solo si el portal no funciona; `wtype` ya no se usa.
- Los resultados de varias líneas, o los largos, se muestran en KRunner
  en hasta cinco líneas, y un resultado que sea una dirección web puede
  arrastrarse al navegador o a un documento.
- La ayuda de KRunner (`?`) muestra la sintaxis de este plugin (el runner
  usa la API DBus2).
- Cuando se cambia la palabra clave en el diálogo de configuración,
  KRunner se reinicia, porque solo pide la palabra clave al arrancar.
- El diálogo de configuración señala los problemas de una abreviatura y
  de la palabra clave, y una abreviatura eliminada puede recuperarse con
  deshacer.
- `./install.sh --clean` reemplaza la configuración por la de ejemplo y
  conserva el archivo anterior como `abbreviations.toml.bak-` seguido de
  la fecha y la hora.
- `build_zip.py` hace un zip del programa.

## 1.1 — 2026-10-29

- **Un paquete para Fedora.** `./build_rpm.py` hace un RPM (también
  `--srpm`, `--release N`, `--mock CHROOT` y `--copr PROJECT`), que pone
  el programa en `/usr/share/krunner-abbr` con una orden `krunner-abbr`.
  Los archivos del paquete están en `packaging/`.
- El programa, que era un solo archivo, se divide en módulos:
  `krunner_abbr_config.py`, `_desktop`, `_filters`, `_match`, `_service`
  y `_template`.

## 1.0 — 2026-10-28

- Primera versión: un plugin para KRunner (KDE Plasma 6) que expande
  abreviaturas. Al escribir la palabra clave y una abreviatura (`ex isod`)
  la expansión queda en el portapapeles, y también puede pegarse en la
  ventana en la que se estaba trabajando. Las abreviaturas se guardan en
  un solo archivo TOML y pueden dar fechas en cualquier formato e idioma,
  texto del portapapeles, formularios que piden datos, órdenes de la
  shell, filtros de mayúsculas y de comillas, ayudas para latín y
  español, y enlaces.
- Un diálogo de configuración (PySide6), páginas de ayuda y de lista, un
  importador de archivos de espanso, una línea de comandos, e `install.sh`
  y `uninstall.sh`.
- La palabra clave por omisión es `ex` (antes era `abbr`).
- GPL-3.0-or-later.
