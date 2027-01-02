# Changelog

All notable changes to py-abbr, called krunner-abbr until 3.0.0. The
releases are on [GitHub](https://github.com/nivaca/py-abbr/releases) and,
since 4.2.0, on [Zenodo](https://doi.org/10.5281/zenodo.24735541).

## 4.13.1 — 2027-01-01

- The documentation was revised, in English and in Spanish: plainer wording,
  no contractions, and curly quotes in the Spanish.

## 4.13.0 — 2026-12-31

- **No Flatpak in the releases** any more (4.12.2 has the last one):
  `tools/release.py` makes it only with `--flatpak` (in place of
  `--no-flatpak`), and whoever wants it makes it from the source with
  `tools/bundle-flatpak.py`, as the README and the manuals say.

- The settings dialog: a file loaded with **Load from a File** keeps the
  `[ai] command` of the configuration in use (the dialog has no field to
  show it, and it is run); the name of the abbreviation to edit reaches it
  in `PY_ABBR_KEY`, not in the command line, where Qt read a name such as
  `-platformpluginpath` as an option of its own.

- Quick Phrase's answer drops the separators (`\x1e`, `\x1f`) from the
  texts it holds: a copied text with them made entries of its own for
  fcitx5's add-on.

- `APPIMAGE` counts only when py-abbr runs from inside that AppImage
  (`appimage_of`: the file must be in `APPDIR`), and the AppImage's
  `AppRun` always uses its own folder: started by another AppImage (an
  editor's), py-abbr took that one for its own, and wrote it in its
  autostart entry.

- The history reads the clipboard's types again after its text or its
  picture (`still` in `py_abbr_clipboard.py`): a password copied in
  between was kept without its mark.

- Plain text goes to the clipboard as plain text: `wl-copy --type
  text/plain`, also for the primary selection; without the type wl-copy
  guessed, and a text that started with `<html>` was offered as HTML.

- What opens and what links: an `action = "open"` abbreviation opens only
  web pages, mails, files and folders (`open_target`; an option such as
  `--manual` or a `javascript:` or `smb:` from `{input}` is refused, with
  a notification), and so does its drag as a link; Markdown makes links
  only to `http`, `https` and `mailto` (`LINK_SCHEMES`); `run_builtin`
  opens only the help and the list.
- `install.py` refuses to install from a folder that belongs to another
  user or that others can write in (D-Bus runs its code at each login),
  and the `Exec=` lines it writes, and those of the autostart entry
  (`launcher`), quote each argument as the `.desktop` specification says
  (`exec_line` in `py_abbr_host.py`): a folder with a `$`, a `%` or a
  space no longer breaks, nor expands, in the command.
- **The AppImage is built from pinned parts.** `tools/bundle-appimage.py`
  downloads the Python AppImage (3.14.9), appimagetool (1.9.1) and its
  runtime (20251108) at fixed versions, each checked against its SHA-256
  before it runs, and the Ubuntu image of the compilation by its digest;
  appimagetool gets the runtime with `--runtime-file`, where it fetched
  the "continuous" one each time. No GitHub API and no token any more.
  The compiled libraries are copied with their links as links, and one
  that leads out of their folder stops the build. The tests, the builds
  and the containers of `tools/release.py` run without tokens in their
  environment (`build_env`); only Copr, the push, GitHub and Zenodo get
  them.
- `tools/release.py` tags and pushes the commit it built and tested, by
  its hash (`HASH:refs/heads/main`), and stops if HEAD moved or files
  changed meanwhile (a new file too, which the packages would carry);
  before, it pushed `main` as it was at that moment, with any commit made
  during the release.
- The clipboard is read up to its limit (`max_size_mb`) and no further:
  `run_quiet` reads wl-paste's output as it comes and stops it past the
  limit, where it read all of it first (a clipboard of GB, or without
  end, filled the memory for 3 seconds). The X11 helper leaves out texts
  over the limit, as it did pictures, and `History.items` reads only as
  many rows as it is asked for.
- Only the template places the cursor: the mark that `{cursor}` leaves
  (U+E000) is taken out of the clipboard, the history and the output of
  commands, and the Left keys after a paste are at most 2000
  (`BACK_MAX`). A copied text with that character moved the cursor, or
  asked for as many Left keys as it had characters.
- Text from the clipboard and from abbreviation files is shown as plain
  text, never as HTML: in the tips of the rows (`plain_tip`), the line of
  keys ("Copied: …"), the labels of forms and the bodies of notifications
  (`notify_body`). An `<img src="file:…">` copied from a page loaded a
  file, and an `<a href>` became a link.
- In the Flatpak, the values for a host command (`ABBR_ARG`,
  `ABBR_INPUT`, the answers to prompts) no longer go as `--env=` on
  `flatpak-spawn`'s command line, which any user can read in `/proc`: they
  go in a file of 0600 (`env_file` in `py_abbr_host.py`) that the host's
  shell reads and deletes before the command runs.
- **D-Bus answers only those it is for.** The KRunner runner answers
  only the owners of `org.kde.krunner`, `org.kde.plasmashell` and
  `org.kde.KWin` (`py_abbr_caller.py`), and its `Run` runs only an id that
  a recent `Match` offered (`offered_only`): any program on the session
  bus could read the clipboard and its history with `Match`, and with a
  made-up id `Run` ran any command (`\x1c|sh(…)`) or pasted any text. The
  window's `QuickPhrase` and `QuickPhraseRun` answer only with
  `quick_phrase` on and when called from fcitx5; `ReportWindow` and
  `ReportFocus` only from KWin; `PauseHistory` takes 0 to a week.
- **No more picture bombs.** A copied PNG or GIF whose header says more
  than 25 million pixels (`IMAGE_MAX_PIXELS`) is not kept; a few KB could
  say 20000 × 20000, 1.6 GB to draw. The pictures of the history are read
  with `QImageReader`, decoded at the size they are shown (`scaled_image`
  in `py_abbr_icons.py`): the icons at 128 px, the preview at its height
  and the screen's scale, a drag at 4096 px; before, each was decoded
  whole, and the window kept up to 300 of them.
- **Copied text can no longer hang the window.** Filters run on the
  clipboard while you type, and some took minutes on a crafted text: the
  `titulo` pattern (40,000 empty lines, over a minute), the italic and
  link patterns of `format = "markdown"` (`"*a "*40000`, almost two
  minutes) and `calc` (`(((9**99)**99)**99)**99` never ended). Now they
  run in linear time, `calc` refuses numbers over about 6,000 digits, and
  a clipboard of more than 100,000 characters is filtered only with Enter
  (`LIVE_MAX`).
- **No password back after a paste.** When a password manager's password
  was on the clipboard, pasting an abbreviation put it back as plain text,
  without its mark: the history kept it, and the manager could no longer
  clear it. Now it is not put back (`clipboard_is_secret` in
  `py_abbr_desktop.py`).
- **Private files.** The history (`clipboard.sqlite3` with its `-wal` and
  `-shm`), the state files (`usage.json`, `searches.json`, `pasting.json`,
  `added.json`), the backups of the configuration, the help pages and the
  portal token are 0600, in folders of 0700; before, the umask made them
  0644 in folders of 0755, readable by other users when the home folder
  was. Old ones are corrected when they are opened or written again.
  `atomic_write` writes 0600 by default, `private_dir` makes the folders,
  and the history has `PRAGMA secure_delete`.
- **Imports with no hidden commands.** `--import-espanso`: a value that goes
  inside a placeholder (a date format, a default, a choice, the trigger of a
  `match`) may not contain `|`, which started filters there, so `%Y|sh(…)`
  in a shared file ran a command; such matches are skipped. Field and
  variable names must be plain names (a choice's name went in unchecked).
  Imported abbreviations that run a command get `lazy = true` (Enter only),
  and the notes list them. The file's name stays on its comment line.

## 4.12.2 — 2026-12-27

- `build_rpm.py` puts beside the RPM the public key in `packaging/`, the one
  that is published, and no longer exports it from the keyring.
- `tests/test_zenodo.py`: the test of a deposit of an older version checks
  a `.tar.gz` again; it renamed the `.zip` to itself, so it checked
  nothing.

## 4.12.1 — 2026-12-17

- The AppImage opens its window on systems without the X11 libraries that
  Qt 6.5 and later needs: a new Ubuntu 24.04 or Debian 13 has no
  `libxcb-cursor`, and the AppImage ended at once with "no Qt platform
  plugin could be initialized". It carries them now (`libxcb-cursor`,
  `-icccm`, `-image`, `-keysyms`, `-render-util`, `-util`, `-xkb`,
  `libxkbcommon` and `libxkbcommon-x11`, from Debian 10, pinned by SHA-256,
  with their copyright notices) in `opt/x11-libs/`, and
  `packaging/appimage/x11_libs.py`, at the end of its Python's
  `sitecustomize.py`, loads each one only when the system lacks it
  (`libxkbcommon` and its x11 library together). `docs/THIRD-PARTY.md`
  lists them.
- The Zenodo deposit holds the source of the tag as a `.zip`
  (`py-abbr-VERSION-source.zip`, made by `git archive`, manuals included),
  with its signature, a signed `SHA256SUMS` and the public key; before, it
  was a `.tar.gz`, with the packages of the release beside it, which now
  stay on GitHub only. `tools/zenodo.py` still takes a deposit with a
  `.tar.gz`, as older drafts have.
- `tools/zenodo.py upload --resume [ID]` finishes a draft whose upload
  Zenodo cut (a 500, 502 or 504 in the middle): it keeps the files that
  arrived whole (by their MD5), removes damaged or foreign ones, uploads
  only the missing ones, and goes on with the metadata and, with
  `--publish`, the publication. `upload` now gives the draft its title
  before the files, so that `--resume` finds it, and a failed upload says
  the command that finishes it. Six new tests (309 in all).

## 4.12.0 — 2026-12-16

- **About py-abbr**, in the menu of the tray icon: the version, the
  author, the licence and the links (the code, the Zenodo DOI, the
  software of others), with **Copy Versions** for a bug report
  (`py_abbr_about.py`).

## 4.11.0 — 2026-12-16

- **A limit for the pictures of the history.** `max_images_mb` in
  `[clipboard]` (tab Clipboard, "All pictures", 100 MB by default) caps
  the size of all the pictures together; past it, the oldest go. The
  pinned ones and the last one copied stay, and 0 means no limit.
- **`ex |shuffle` shows its result again.** A chain was taken for a shell
  command (or a question to Claude) whenever its text had `|sh` (or `|ai`)
  in it, so `|shuffle` waited for Enter. The filters are now read by name.
- **A wrong value in the configuration no longer stops it from loading.**
  `min_prefix_chars = "a"`, a `disabled_groups` written as a string or a
  `paste_keys` that is not a table fall back to their defaults, and the
  rest of the file loads; before, the settings stayed half applied.
- **Settings, "Load from a File"** no longer crashes on a file written by
  hand that lacks `[settings]` or some of its values: they get their
  defaults. A prefix brought by Import or Restore now restarts KRunner
  when saved.
- **The preview of the settings runs commands aside.** An abbreviation with
  `{cmd:…}` (or one that asks Claude, with Run Now) says "Running…" while
  it works, instead of freezing the dialog.
- **KRunner does not wait for commands when it lists everything.** With
  the keyword alone, an abbreviation with `{cmd:…}` says "press Enter to
  run and copy", and runs in a thread on Enter. `{clipboard|sh(…)}` is
  now treated as a command too: it no longer runs on every key.
- On X11, the last entry is put back into an emptied clipboard only if
  nothing was copied in the meantime.
- If copying fails before a paste, py-abbr says so and stays responsive;
  before, it waited for that paste forever.
- `--replace-klipper` also changes `history = 'klipper'` written with
  single quotes or bare.
- The usage counts, the note of what is being pasted and the pictures of
  the history are written whole or not at all (one helper,
  `atomic_write`, for every such file), so another process never reads
  half of one.
- The "Filters" results are in one group in Spanish too, and an error in
  the window says "error" in the language of the interface.
- `build_rpm.py --mock` signs the packages that mock rebuilds before they
  go to `dist/`; and every package (the ZIP and the Flatpak too, not only
  the tarball) refuses to include a file with a private key.
- The clipboard history closes its database connections, adds its new
  columns once per process (two processes at once no longer clash), and
  deletes the picture files no entry uses any more (left by a save cut
  short) when it starts. On X11 its helper does not send pictures bigger
  than `max_size_mb`.
- The window frees each right-click menu, keeps at most 300 icons, and
  drops expired command results; the settings dialog measures the widest
  name once, so a long list of abbreviations draws quickly again.
- Less work on every key: the usage file is looked at once per query, and
  what each template uses (commands, prompts, Claude) is worked out once
  until the abbreviations change.
- Opening the help no longer rebuilds the list page (which runs every
  `{cmd:…}`), unless it is missing; the help gives the ranges of the
  options from the program itself, and says that `clip` lists py-abbr's
  own history (or Klipper's).
- `tools/release.py`: before building it checks that GitHub has nothing
  this copy lacks; Copr gets the source RPM already built and signed; the
  deposit for Zenodo is gathered and checked before anything is pushed;
  and `main` and the tag are pushed together (`--atomic`).
  `tools/test.py` stops a test file that runs more than ten minutes. The
  engine's tests wait for what they expect instead of a fixed time.
- Copying through `wl-copy` or `xclip` waits at most three seconds for them
  to take the text, so a program that hangs can no longer freeze py-abbr.
- Code shared instead of repeated: the shortcut field of the welcome and
  settings dialogs (`py_abbr_widgets.py`), the loading of KWin scripts,
  the reading and writing through `wl-copy` and `xclip`, the check of
  what sends text to Claude, and the copy of the RPMs to `dist/`. The
  settings dialog fills and reads its options and the fields of an
  abbreviation from two tables (`BOUND`, `ENTRY_FIELDS`); new tests check
  that every option and every field goes round unchanged.
- The two biggest modules are split: the reading and writing of the
  configuration file, without Qt, go to `py_abbr_settings_io.py`; the
  drawn icons to `py_abbr_icons.py`, the list of results to
  `py_abbr_results.py` and the tray icon to `py_abbr_tray.py`.
- The settings dialog, the form of the prompts and the dialogs to edit an
  entry and to suggest an example take their sizes in proportion to the
  font, so a bigger font gives them more room.
- The `wl-paste` processes that the history stops are waited for (no
  zombies left until py-abbr ends), and commands still waiting in the
  window are dropped when it quits.
- New tests for `tools/release.py` (`tests/test_release.py`): the order of
  publishing, the atomic push and the notes taken from the changelog.
- The Spanish interface, the Spanish manual and the other texts quote with
  “ ” (and ‘ ’ inside) instead of angle quotes; the `quotes` filter and
  its examples still write them where they are asked to.
- The docstrings of the modules are all in Spanish now; the texts of
  `--help` of `py_abbr.py`, `build_rpm.py` and `build_zip.py` stay in
  English, in a constant of their own (`HELP`).

## 4.10.0 — 2026-12-12

- **A red dot on the tray icon while a password is copied.** When the
  clipboard or the selection holds what a password manager marks as
  secret, py-abbr's tray icon has a red dot, and its tooltip says where
  the password is; the dot goes when something else is copied. The idea
  comes from Plasma's Clipboard applet (plasma-workspace, Plasma 6.9).

## 4.9.0 — 2026-12-11

- **A pasted abbreviation stays in the clipboard history.** Until now,
  with `restore_clipboard` on, py-abbr's own history left it out. Now it
  keeps it, and a new setting, `erase_after_paste` ("Erase from clipboard
  history after paste", tab General, `false` by default), leaves it out
  as before.

## 4.8.1 — 2026-12-09

- The release script (`tools/release.py`) makes the tag with
  nicolasvaughan@proton.me, the address of the signing key, as the
  tagger's, so that GitHub shows the tag as verified; the commits keep
  their own address.
- **The packages leave no file out.** `docs/DESCRIPCIÓN_es.md` was missing
  from the RPM, the source tarball, the ZIP and the Flatpak: `git ls-files`
  writes names that are not ASCII quoted, and the build took them for
  files that did not exist. It now reads the list with `-z`.
- **The install scripts are in Python**, as in my other runners:
  `./install.py` and `./uninstall.py` take the place of `install.sh` and
  `uninstall.sh`, with the same options (`--clean`, `--replace-klipper`,
  `--keep-klipper`, `--purge`), and write the same files.
  `./install.py --uninstall` is the same as `./uninstall.py`. The AppImage
  runs them with its own Python (`install`, `uninstall`).
- `tools/bundle-appimage.py` works also with podman without root: the
  files the container makes are no longer given to another of its user ids.

## 4.8.0 — 2026-12-03

- **An AppImage and a Flatpak**, in each release on GitHub, signed like the
  rest. The AppImage brings its own Python 3.14, PyQt6, dbus-python and
  PyGObject; `py-abbr-4.8.0-x86_64.AppImage install` registers it in
  KRunner, in the application menu and in the shortcuts. The Flatpak
  (`flatpak install --user py-abbr-4.8.0-x86_64.flatpak`) uses the runtime
  of Flathub, `org.freedesktop.Platform` 26.08. It is not a real sandbox:
  it sees the session bus and the files of the system, and runs `wl-copy`,
  `ydotool`, `kdialog` and the other programs on the system with
  `flatpak-spawn --host`, so that it can do all that the RPM does. All the
  packages share the configuration in `~/.config/py-abbr`.
- `tools/bundle-appimage.py` and `tools/bundle-flatpak.py` make them, and
  run the tests with the Python of each package; `tools/release.py` makes
  both (`--no-appimage` and `--no-flatpak` leave them out).
- `install.sh` can write the commands of the AppImage in the files it
  makes, instead of the Python of the folder.

## 4.7.1 — 2026-12-02

- **A user manual**, in English and in Spanish (`docs/MANUAL_en.pdf`,
  `docs/MANUAL_es.pdf`): everything the README says, ordered as a manual,
  with pictures of the window and of each tab of the settings, a table of
  the keys and an index. The RPM installs both with its documentation.
- **Pictures** in the README, and `tools/screenshots.py`, that makes them
  in both languages without a screen, from the bundled examples.

## 4.7.0 — 2026-12-02

- **Emoji by name.** `emoji star` lists ⭐, 🌟, 🌠 and the other emoji whose
  name or keywords have the words typed; Enter copies one. The names are
  Unicode's (CLDR, from Fedora's `cldr-emoji-annotation`, now recommended by
  the package), in English, in the language of the interface, and in those
  of the new setting `emoji_languages` (`["es"]`: `emoji estrella`); accents
  do not matter. Skin tones appear only when a word asks for them
  (`emoji thumbs up medium`), and flags by their country
  (`emoji flag colombia`). Ordinary symbols are left to `char`. In KRunner
  too. In the window each row shows its emoji large, as its icon; where Qt
  cannot draw the colour emoji font (the PyQt6 installed with pip), it is
  drawn in black and white, and a flag as its country code.

## 4.6.1 — 2026-12-02

- **A wider search.** The words of the text of an abbreviation are
  searched too, after its name, description and keywords (`regards`
  finds the one that writes "Best regards"), and a search of several
  words finds the abbreviations that have all of them, in any order. In
  KRunner too.
- **A softer window.** It fades in when it opens and out when it closes
  (Esc, the shortcut, a click elsewhere), in about 0.15 s, following
  the speed of Plasma's animations; closing to paste is still at once.
  It has a soft shadow, a magnifier in the search line, a shorter hint
  and more room inside. `shadow` and `animate` in `[window]` (the tab
  Look) turn them off.
- **The window shows the last 10 abbreviations used** when it opens
  (`recent_count` is 10 by default now, not 5), and has room for 10
  results without scrolling (`rows`, 10 now, not 8). A `recent_count` or
  `rows` written in your file stays as it is.
- **When nothing matches**, the abbreviations marked `fallback = true`
  are offered with all that you typed as their text. The examples have
  one, `web`, a web search; the form has a check for it.
- **Typos while you type.** From 4 letters, a name whose start has a
  typo is found before you finish it (`signf` and `sgino` find
  `signoff`; one typo in four letters, two swapped letters count as
  one). And among names found alike, the closer one goes first: `isod`
  before `isodt`.
- **Earlier searches.** In the window, Ctrl+Up and Ctrl+Down bring back
  what you typed before choosing a result, only those that contain what
  is in the line. The last 100 are kept in
  `~/.local/state/py-abbr/searches.json`.
- **Commands do not stop the window.** In the window, an abbreviation with
  `{cmd:…}` is computed in another thread: its row says "Running…" and fills
  in when the command ends, and you can go on typing. KRunner computes it as
  before.
- **Three more examples:** `GPL` (the SPDX identifier of the GPL 3 or
  later), `gclone` (`git clone --depth=1` of the address on the
  clipboard) and `c&p` ("commit and push").
- **The usual shortcuts.** The first-steps dialog proposes
  Meta+Alt+Space for the window (Done sets it). The package and
  `install.sh` install a Plasma shortcut scheme, "py-abbr (Meta+Alt+Space,
  Meta+V)", which gives both keys at once: System Settings → Shortcuts →
  Import, and choose it in the list.
- **The settings dialog opens on the tab used last**, while the app
  runs (after a new start, on General), and on the abbreviations when
  it is opened on one (Alt+E, Ctrl+N).
- **Fixes.** Ctrl+C in the terminal, and `pkill`, quit the app
  cleanly (before, Ctrl+C ended with a TypeError about the tray icon).
  `calc` no longer prints a warning of Python when the clipboard has
  text that is not a calculation, such as a command with `\.`.
- **`tools/examples.py`** lists the abbreviations suggested for the
  examples on GitHub ("Suggest for the Examples…"), says what to look at
  in each, adds the chosen ones to `abbreviations.toml`, and closes their
  issues with thanks once published.

## 4.6.0 — 2026-12-02

- **Seventeen more colour themes**, from the themes of Doom Emacs
  (doom-themes): Doom One and One Light, Vibrant, Dracula, Gruvbox and
  Gruvbox Light, Tokyo Night, Palenight, Material, Zenburn, Nord Light and
  Tomorrow Day, Nord Aurora, Ayu Dark, Mirage and Light, and Moonlight.
  Their colours are those of doom-themes; all of them pass the same test of
  contrast as the others. They are in the menu Colors of the tab Look,
  after a line, and in `color_scheme`.
- **The window fits what it shows.** The list is as tall as its results
  (up to `rows`), and the preview as its text (up to `preview_lines`).
- **A shorter line of keys.** It shows the keys of the chosen result, and
  what Enter does with it ("Enter asks, then copies", "Enter opens"); F1
  shows all of them.
- **Quieter rows.** "found in the description" (the bold already shows
  it) and "press Enter, then fill in the prompt" are no longer in every
  row; an abbreviation that asks first has "…" after its title. The tip
  of a row has everything. KRunner shows the same as before.
- **When nothing matches**, a grey line in the list says what to try.
- **The first key is searched at once**; the next ones, as before, when
  typing stops for 30 ms.
- **Save to a File… and Load from a File…**, beside Restore… in the row
  Backups of the tab General of the settings dialog: the settings and
  abbreviations in a file of your choice, and back; loading asks whether
  to take everything, only the settings or only the abbreviations.

## 4.5.0 — 2026-12-02

- **Asking Claude.** An abbreviation with `ai = "an instruction"` sends
  a text to Claude when you press Enter, and pastes or copies the
  answer: `ai = "Reformulate this better in English."`. The text is what
  you write after the name, or else the clipboard (or the expansion of
  `text`, if there is one). The filter `ai(…)` does the same inside
  templates and chains. Nothing is sent while you write. Claude is
  reached with the `claude` command of Claude Code (the default, with
  your account and no key) or with the Anthropic API (`python3-anthropic`
  and a key): `[ai]` in the file, or the tab General of the settings.

- **The order of the list** in the settings dialog: by group, as in the
  file, by name, newest first, most used or last used, in a menu beside
  the filter. It changes only the list; the file keeps its order. For
  "newest first", py-abbr writes now when each abbreviation appeared;
  the ones that were there before have no date and come last.
- **How many recent ones** the window shows when it opens
  (`recent_count` in `[window]`, 5 by default, from 1 to 30).

- **Suggest for the Examples…** In the settings dialog, the right click on
  an abbreviation proposes it for the examples that py-abbr brings: it is
  shown as TOML, to be corrected, with a warning if something looks
  personal, and the browser opens a new issue on GitHub with it. Nothing
  is sent until you submit it there. The right click also duplicates or
  removes the abbreviation.

- **Fixed:** a result with a NUL byte (`|unbase64` of binary data) broke
  the whole answer to KRunner, and would have broken Quick Phrase's. Such
  a byte is shown now as ␀; Enter still copies the text as it is.
- The lines on each paste ("paste: …"), left from a search for a bug,
  are written only with `PY_ABBR_DEBUG=1`.
- The explanations of the options in the settings dialog are now tips,
  shown when the mouse is over an option, instead of texts under each
  one, which took much room (and lost their last lines when a tab was
  taller than the dialog). The tabs scroll when they need it.

## 4.4.0 — 2026-12-02

- **Fuzzy search.** From 3 letters, the names that have the typed letters
  in the same order, with others between them, are found too: `mcrns`
  finds `macrons`. They come after all the other matches, the closest
  first, with "the letters of …" under them. `fuzzy = false` in
  `[settings]` (or the tab General) turns it off.
- **Groups in the window.** `#` lists all the abbreviations by group, each
  under its name; `#lat` only the groups that start so, and `#lat sig`
  searches in them. When the results of a search come from more than one
  group, they are together under the name of their group, as in KRunner.
  `group_headers` in `[window]` (tab Look) turns the names off.
- **The global shortcuts in the settings dialog** (Plasma): a field
  Shortcut in the tab Window opens the window, and one in the tab
  Clipboard opens the history. They show the keys set now, also ones set
  by hand in System Settings, which move to py-abbr's own entry when they
  change. Keys that another program has are not taken: the dialog says
  which program it is.
- **First steps:** the first time the window opens, for someone who never
  used py-abbr, a small dialog offers the shortcut, starting with the
  session and (in Plasma, when Klipper runs) replacing Klipper.
  `py-abbr app --welcome` and the tray menu show it again.
- **Drag a result** out of the window, to a document, a mail, the browser
  (as a link, for `action = "open"`) or, for a picture of the history, to
  the file manager. Formatted abbreviations go as formatted text.
- **The clipboard as it was, after pasting.** Half a second after an
  abbreviation is pasted, what was on the clipboard comes back, and the
  abbreviation is not kept in the history. `restore_clipboard = false` in
  `[settings]` (tab General) leaves it as before. Pasting an entry of the
  history still leaves it on the clipboard.
- **Pause the history**, from the menu of the tray icon (5 minutes, an
  hour, or until resumed) or with `py-abbr app --pause-history [MINUTES]`
  and `--resume-history`. The tooltip of the icon says it is paused.
- **Texts not kept, and old entries forgotten:** `ignore` in
  `[clipboard]` (tab Clipboard, "Not if it matches") takes regular
  expressions; a copied text that matches one is not kept. `max_age_days`
  ("Forget after") forgets the entries not used for so many days; the
  pinned ones stay.
- **Ctrl+N on an entry of the history** makes a new abbreviation with its
  text (its braces doubled, so they stay braces).
- **Abbreviations for some programs:** `apps = ["kate"]` offers an
  abbreviation only when one writes in those programs, and puts it first
  there in the list of the keyword alone. In Plasma, a KWin script, loaded
  only when some abbreviation has `apps`, tells which program has the
  focus; elsewhere they are offered everywhere. A field "Only in" in the
  settings.
- **More in the history:** under each entry, when it was copied and from
  which program; `clip img`, `clip pin` and `clip today` list only the
  pictures, the pinned or today's entries; Shift+arrows (or Ctrl+click)
  choose several entries, which Enter copies and Ctrl+Enter pastes
  together, one a line; Alt+E edits an entry, its text or a note, and
  `clip` finds the notes too; the tray menu has the last ten copies.
- **Selection and clipboard in step** (`sync_selection` in `[clipboard]`,
  off by default): what is selected is copied, and what is copied is
  selected.
- **fcitx5's Quick Phrase** (`quick_phrase` in `[settings]`, off by
  default): its key (Super+`) and the name write the abbreviations in any
  program that uses fcitx5, terminals included, without the clipboard.
  The fixed ones go in a file of phrases; for the others a small add-on
  (it needs fcitx5-lua) asks the running app, so dates and the clipboard
  are current, and what has to run first is run and pasted by py-abbr.
  Typed text goes after a colon: `tr:hello`.
- **`char`: characters by name.** `char alpha` gives α, `char e acute`
  é; also `char U+00E9`, and a pasted character shows its name.
- **Ctrl+Shift+Enter pastes as plain text** (`key_plain`), also a
  formatted abbreviation.
- **Dated backups.** Each save of the settings dialog keeps a dated copy
  of the file in `~/.local/state/py-abbr/backups/` (the last 20);
  "Restore a Backup…" in the tab General loads one, to be saved.
- **Fixed:** an abbreviation with an error had no group in the window.
- **Fixed:** with the Clipboard off in Plasma's tray, every reading of the
  clipboard wrote three `ERROR:dbus.proxies:Introspect error … /klipper`
  lines: plasmashell keeps Klipper's name on the bus, but not its object.
  py-abbr no longer inspects the object, and takes Klipper as running only
  when it answers (the notice about Klipper looked only at the name).

The ideas come from clipse, espanso, CopyQ, Beeftext, clipcat, diodon and
GPaste (docs/THIRD-PARTY.md).

## 4.3.0 — 2026-12-01

- **`py-abbr app --replace-klipper`** makes py-abbr's clipboard history
  replace Klipper in Plasma: it turns the Clipboard off in the system
  tray, gives Meta+V to `py-abbr app --clip` (Klipper loses it; another
  shortcut that has it is left alone), sets `history = "own"` and starts
  the window with the session. `--use-klipper` undoes it. `install.sh`
  asks whether to do it (`--replace-klipper` and `--keep-klipper` answer
  before); with the RPM, the window says it once, in a notification, when
  Klipper is also keeping the clipboard.
- **A tab Look** in the settings, with the font and the colors (from the
  tab Window) and new options for the list and the window: the density
  (compact, one line per result; normal; roomy), the numbers of Alt+1…9,
  the icons, alternating rows, the line of keys, the height and the font
  of the preview, the opacity, round or square corners and the border.
  They are `density`, `numbers`, `icons`, `alternate_rows`, `key_hints`,
  `preview_lines`, `preview_font`, `opacity`, `corners` and `border` in
  `[window]`. The ideas come from CopyQ and clipmenu
  (docs/THIRD-PARTY.md).
- **Fixed:** on Wayland, a centred window (or one in the upper part)
  appeared first where KWin put it, on the left, and then jumped to its
  place. Now a KWin script waits for it and places it as soon as KWin
  takes it, before it is drawn.
- **Fixed:** the entry that starts the window with the session could name
  a passing Python (one of uv's temporary builds, when the window had been
  started with `uv run`); once that Python was gone, the window no longer
  started, and nothing kept the clipboard. Now the entry says `py-abbr
  app` with the package, and never a Python in a cache or temporary
  folder; the window writes a broken entry again when it starts.
- Releases are published on GitHub only, no longer on Codeberg, and each
  one is deposited on Zenodo too (`tools/zenodo.py`).

## 4.2.0 — 2026-12-01

- **Color themes**, as in py-pdftools: besides the colors of the system,
  Breeze and Breeze Dark (the colors of KDE), Nord, Solarized Light,
  Solarized Dark, Sepia and High contrast. They are chosen in the tab
  Window of the settings dialog (`color_scheme` in `[window]`), and they
  color the window and its tray menu, the settings dialog and the form of
  the questions. The window changes at once. The old values `light` and
  `dark` are read as Breeze and Breeze Dark.
- **Keys of the window**: Enter copies, and **Ctrl+Enter** copies, closes the
  window and pastes (before it was Shift+Enter). These keys, and those of
  the template, of editing and of the settings, can be changed in a new
  tab Keys of the settings dialog (`key_…` in `[window]`); the line under
  the results shows the keys of now.
- **Paste delay**: how long the window waits after closing before it
  pastes, `paste_delay` in `[window]`, 0.5 seconds by default.
- **Centred window**: `center` in `[window]` opens it in the middle of the
  screen instead of the upper part. On Plasma with Wayland, where a program
  can not place its windows, a small KWin script places it.
- **More in the window**: Alt+1 … Alt+9 copy the result with that
  number; Ctrl+C copies and leaves the window open (with text selected
  in the line, it copies that text); Ctrl+N makes a new abbreviation,
  named as the word typed and with the clipboard as its text; Tab
  completes the name of the chosen abbreviation, filter or command. The
  mouse: a double click copies, the middle button pastes, the right
  button opens a menu of actions. The letters typed are in bold in the
  results; Markdown and HTML abbreviations are previewed formatted; and
  `recent` shows the last five used when the window opens. Alt+click and
  drag moves the window, which has no title bar (the window system moves
  it, also on Wayland).
- **The interface in Spanish**: `language` in `[settings]` (in the tab
  General: automatic, English or Español) changes the window, the tray
  menu, the settings dialog, the form, the results in KRunner and the
  notifications. Automatic is Spanish when the system is in Spanish. The
  help and list pages and the README stay in English. A test checks that
  every text of the settings dialog has its Spanish one.
- **A clipboard history of its own**, so Klipper is not needed: text and
  pictures, and if you want the primary selection. `clip` in the window
  (or `ex clip` in KRunner) lists it, and `py-abbr app --clip` opens the
  window on it (for a shortcut like Meta+V): Enter copies, Ctrl+Enter
  pastes, Ctrl+P pins, Shift+Delete deletes. What a password manager marks
  as secret, and the copies of excluded programs, are never kept; the
  last entry comes back when the clipboard empties. The window keeps it
  while it runs: on Wayland with `wl-paste --watch` (KWin and wlroots
  desktops), on X11 and GNOME with a small helper. A tab Clipboard of the
  settings, and `[clipboard]` in the file; `history = "klipper"` keeps
  Klipper's, as before. The ideas come from CopyQ, cliphist, GPaste,
  diodon, greenclip, clipse and clipcat (docs/THIRD-PARTY.md).
- **`--no-tray`**, as in py-pdftools: `py-abbr app --no-tray` (or
  `py_abbr_app.py --no-tray`) runs this time on its own, beside the copy
  that may be running, with no tray icon, and ends when its window closes
  (once its paste or question is done). It is for trying a version from
  the source without closing the installed one. Not with `--hidden`.
- The options that are only for KRunner (the trigger keyword) are in a
  tab of their own, KRunner, the last one of the settings dialog.
- A test checks that the text of every theme can be read (4.5 to 1);
  Breeze keeps the blue selection of KDE.
- The chosen result stayed unmarked after the settings of the window
  changed, and Enter had nothing to copy.
- **A uv project**: `pyproject.toml` and `uv.lock`, to run the program and
  its tests from the folder with `uv sync` and `uv run` (see the README).
  It is not a Python package; the RPM and the ZIP stay as they are.
  `tools/release.py` runs the tests in its environment too, after
  checking that `uv.lock` still matches (`--no-uv` skips it).
- `docs/THIRD-PARTY.md` and `docs/TERCEROS_es.md`: the software that
  py-abbr uses and the colors taken from Breeze, Nord and Solarized, with
  their authors and licences.

## 4.1.0 — 2026-12-01

- **The program is called py-abbr also on the screen**, not
  "Abbreviations": in the application menu (its description,
  "Abbreviation expander", still finds it), the window, the tray icon,
  the notifications, the settings dialog, the questions, the help and
  list pages ("py-abbr Help", "py-abbr List"), KRunner's list of
  plugins and the group of its results. The settings tab Abbreviations
  keeps its name, because it holds the abbreviations.
- **Ctrl+,** in the window opens the settings dialog (and closes the
  window), as in many programs. The tray menu shows it next to
  Settings.

## 4.0.2 — 2026-12-01

- The entry of the window in the application menu is found also by
  writing "py-abbr" (or the old name, "krunner-abbr"); before, only
  "Abbreviations" and some words like "snippet" found it.

## 4.0.1 — 2026-12-01

- **On Copr.** `sudo dnf copr enable nivaca/py-abbr` and `sudo dnf
  install py-abbr` install it on Fedora 44, 45 and Rawhide.
  `tools/release.py --publish` sends each release there (`--no-copr` to
  skip it).
- The tests of the window failed to load where there is no Qt (as in the
  builds of Copr), instead of being skipped.
- `install.sh` and `uninstall.sh` stop the runner and the window whatever
  folder they were started from: a runner started through a link to the
  folder (like `~/dev`) kept running the old code.

## 4.0.0 — 2026-12-01

- **A new name: py-abbr.** It is no longer only a KRunner plugin, so
  krunner-abbr was a misleading name. The repositories, the package, the
  command (`py-abbr`, `py-abbr app`, `py-abbr settings`), the modules
  (`py_abbr*.py`) and the folders have the new name.
- The configuration and the usage counts move by themselves, the first
  time, from `~/.config/krunner-abbr` and `~/.local/state/krunner-abbr`
  to `~/.config/py-abbr` and `~/.local/state/py-abbr`. A link with the old
  name stays, and a folder that was a link moves as a link. Nothing is
  moved when the new folder is already there.
- The RPM `py-abbr` replaces `krunner-abbr` on update (Obsoletes).
- In KRunner nothing changes: the plugin keeps its name, its keyword and
  its D-Bus service. `krunner_abbr.py` and `krunner_abbr_app.py` remain as
  small launchers of the new files, so what `install.sh` registered
  before keeps working until it is run again. An autostart entry of the
  window made by 3.0.0 is updated by itself.
- The signing key is published as `RPM-GPG-KEY-py-abbr` (the same key).

## 3.0.0 — 2026-12-01

- **A window without KRunner.** `krunner_abbr_app.py` (`krunner-abbr app`
  with the RPM) is a small search window with the same abbreviations,
  filters and configuration, for Plasma and for other desktops. A global
  shortcut on the command shows or hides it; it stays in the background,
  with a tray icon where there is a tray. Shift+Enter pastes. It uses
  PyQt6, or PySide6 when that one works.
- The results and what Enter does are now in one module,
  `krunner_abbr_engine.py`, used by KRunner and by the window. The
  KRunner runner works as before.
- Outside KWin, the window to paste in is found with `xprop` on X11.
- The window is only the search line while nothing is written, as in
  KRunner; the results and the preview open below it when one writes.
- The tray icon is the program's own: a small key with "ab" and three
  dots, drawn in the text color of the theme. The clipboard icon of
  before made it look like a clipboard manager. The entry in the
  application menu uses the same key, as an icon of its own
  (`io.github.nivaca.AbbrApp.svg`), white with dark letters.
- The settings dialog has a tab Window, with the options of the window
  in a new table `[window]` of the file: font and size, colors (as the
  system, light or dark), width, number of visible results, the
  preview, closing on focus loss, the tray icon, and starting with the
  session (hidden in the tray). The window follows the changes at once.
  The hints of the tab General say which options are only for KRunner.
- The RPM no longer requires Plasma (`plasma-workspace`), so it can be
  installed in GNOME and other desktops for the window. It recommends
  PyQt6 or PySide6, and `kdialog` only when Plasma is there.
- The settings dialog and the form use PyQt6 or PySide6, whichever
  works (PyQt6 first). PySide6 crashes when its `shiboken6` is of
  another version (a pip copy in `~/.local` over Fedora's), and then
  the dialog did not open.
- Faster: the clipboard is read once per query, not once for each
  abbreviation that uses it (the full list takes 5 ms instead of 14);
  the shortcut of the window answers in about 35 ms, because the command
  loads only D-Bus when the window is already running.
- The code is reorganized: every module imports what it needs, without
  the old façade in `krunner_abbr.py`, and the window is in a module of
  its own.
- Tests: `tools/test.py` runs them all in parallel (50 tests), also in
  the `%check` of the RPM.
- Signed releases: the RPM is always signed and checked, and
  `tools/release.py` makes the RPM, the ZIP and the source with their
  signatures and `SHA256SUMS`. The package metadata uses
  nicolasvaughan@proton.me.
- `build_rpm.py` copies the newest RPM to `dist/` too, in place of the
  older ones there.
- The compiled `__pycache__` files are no longer in the repository, and
  `dist/` is ignored.

## 2.0.1 — 2026-11-17

- Python 3.14 or later is needed (it was 3.11): the runner, the settings
  dialog and the build scripts stop with a message on an older Python,
  and the RPM requires it.
- A new filter, `utf16`, turns UTF-16 code units into text:
  `\uD83D\uDE00` inside a text, or only the units (`D83D DE00`,
  `U+00E9`), become 😀 and é. Surrogate pairs are joined.
- The release has a zip, `krunner-abbr-2.0.1.zip`, with the whole
  program: unzip it and run `./install.sh` in its folder.

## 2.0 — 2026-10-29

- **Pasting with `|paste`.** Enter copies the result; to paste it too,
  write `|paste` at the end of the query (`ex isod|paste`, `ex |upper|paste
  text`). The result says "Enter pastes" before Enter is pressed. The
  setting `enter_pastes` and the button Copy and paste are gone.
- Pasting goes through the "remote control" portal of Plasma, so nothing
  extra is needed: Plasma asks once for permission, which is kept in
  `~/.local/state/krunner-abbr/portal-token`. `ydotool` is used only if the
  portal does not work; `wtype` is no longer used.
- Results with several lines, or long ones, are shown in KRunner on up to
  five lines, and a result that is a web address can be dragged to the
  browser or to a document.
- KRunner's help (`?`) lists the syntax of this plugin (the runner uses
  the DBus2 API).
- When the keyword is changed in the settings dialog, KRunner is
  restarted, since it asks for the keyword only when it starts.
- The settings dialog marks the problems of an abbreviation and of the
  keyword, and a removed abbreviation can be brought back with undo.
- `./install.sh --clean` replaces the configuration with the example,
  keeping the old file as `abbreviations.toml.bak-` plus the date and
  time.
- `build_zip.py` makes a zip of the program.

## 1.1 — 2026-10-29

- **A Fedora package.** `./build_rpm.py` makes an RPM (also `--srpm`,
  `--release N`, `--mock CHROOT` and `--copr PROJECT`), which puts the
  program in `/usr/share/krunner-abbr` with a command `krunner-abbr`. The
  files for the package are in `packaging/`.
- The program, which was one file, is divided into modules:
  `krunner_abbr_config.py`, `_desktop`, `_filters`, `_match`, `_service`
  and `_template`.

## 1.0 — 2026-10-28

- First version: a plugin for KRunner (KDE Plasma 6) that expands
  abbreviations. Writing the keyword and an abbreviation (`ex isod`) puts
  the expansion on the clipboard, and can also paste it in the window
  where one was working. The abbreviations are kept in one TOML file and
  can give dates in any format and language, text from the clipboard,
  forms that ask for data, shell commands, filters for case and quotes,
  Latin and Spanish helpers, and links.
- A settings dialog (PySide6), help and list pages, an importer of
  espanso files, a command line, and `install.sh` and `uninstall.sh`.
- The default keyword is `ex` (it was `abbr`).
- GPL-3.0-or-later.
