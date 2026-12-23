# Using and configuring ibus-sekka

[日本語版 / Japanese version](usage.md)

This document describes the items of the settings file of the IBus version of Sekka
(`ibus-engine-sekka`) and when they take effect, the failure notices, and how word registration,
SandS and sticky shift look in IBus. The keystrokes (modeless romaji-to-kana-kanji conversion, the
trigger key, choosing candidates, word registration and so on) are the same as in the fcitx5
version, so for the operation itself see the
[usage guide](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.en.md) of the
fcitx5 version.

## Settings file

The IBus version reads the same eight settings as the fcitx5 version from a JSON settings file.
There is no settings screen, so write the file with a text editor. ibus-sekka only reads this
file and never rewrites it.

Location:

- `$XDG_CONFIG_HOME/ibus-sekka/config.json`
- `$HOME/.config/ibus-sekka/config.json` when `XDG_CONFIG_HOME` is unset, empty or a relative path

When the file does not exist, is 0 bytes or contains only whitespace, all eight items use their
defaults and no notice is shown.

Example (make Ctrl+Space the trigger key and turn SandS on):

```sh
mkdir -p ~/.config/ibus-sekka
gnome-text-editor ~/.config/ibus-sekka/config.json
```

```json
{
  "TriggerKey": ["Control+space"],
  "SandS": true
}
```

The format is a UTF-8 JSON object (a leading BOM is skipped). Items you do not write use their
defaults, and unknown item names are ignored.

### Items

The names and defaults are the same as in the fcitx5 version and the Windows version. Keys are
written in the fcitx5 notation (`Control+j`, `semicolon`, `Control+space` and so on) and are
parsed by libsekka.

| Item | Type | Default | Meaning |
|---|---|---|---|
| `DictionaryPath` | string | `""` | Path of the master dictionary. When empty, it is searched for automatically ("Dictionary location" below) |
| `UserDictionaryPath` | string | `""` | Path of the user dictionary. When empty, `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db` (`~/.local/share/fcitx5/sekka/user-dict.db` when unset; the same place as the fcitx5 version) |
| `TriggerKey` | array of strings | `["Control+j"]` | Trigger keys. 1 to 16 keys |
| `SandS` | boolean | `false` | SandS (Space acts as Shift while it is held down) |
| `StickyShiftKey` | string | `""` | The sticky shift key. When empty, sticky shift is off |
| `HintKey` | string | `"semicolon"` | The hint key (`;`) |
| `SelectionKeys` | string | `"asdfjkl"` | Keys that choose candidates. Their order is the order of the labels, and their number is the number of candidates on a page |
| `CandidateLayout` | `"Vertical"` or `"Horizontal"` | `"Vertical"` | Layout of the candidates (vertical or horizontal) |

### When settings take effect

- The six key items (`TriggerKey`, `SandS`, `StickyShiftKey`, `HintKey`, `SelectionKeys`,
  `CandidateLayout`) take effect from the next focus. Each time the engine gets focus, it reads
  the file again if it has changed. Saving alone does not affect the window that has focus now,
  so switch to another window and back. Input you are typing is not changed.
- The two dictionary location items (`DictionaryPath`, `UserDictionaryPath`) take effect after the
  engine restarts (`ibus restart`). Until then, the previous dictionaries stay in use.

### Rejected values

- The file is not valid JSON, is not an object, or could not be read: all eight items use their
  defaults, and "settings contain an error" is notified.
- An item has the wrong type or a value libsekka does not accept (a mistake in a key notation, a
  character that cannot be a selection key, an unknown `CandidateLayout` value and so on): only
  that item goes back to its default, the engine keeps working, and "settings contain an error" is
  notified (the body of the notification names the rejected items). After you fix and save the
  file, it takes effect from the next focus.
- When the file written in `DictionaryPath` or `UserDictionaryPath` does not exist, it is treated
  the same as a dictionary that is not found (for the master dictionary, "master dictionary not
  found").

### Dictionary location

When `DictionaryPath` is empty, the master dictionary `ibus-sekka/master-dict.db` is searched for
in this order, and the first one found is used: `$XDG_DATA_HOME` (`~/.local/share` when unset),
each directory in `$XDG_DATA_DIRS` (`/usr/local/share:/usr/share` when unset), and the data
directory chosen at build time.

## Failure notices

When a dictionary cannot be opened or the settings contain an error, keystrokes are not silently
passed through; the engine tells you in the following two ways. The text of the notices is in
Japanese.

| Notice text | When |
|---|---|
| `Sekka: マスター辞書が見つかりません` (master dictionary not found) | The master dictionary is not found (including when the file in `DictionaryPath` does not exist). Conversion is not possible |
| `Sekka: マスター辞書を開けません` (cannot open the master dictionary) | The master dictionary exists but cannot be opened |
| `Sekka: ユーザー辞書を開けません` (cannot open the user dictionary) | The user dictionary cannot be opened (including when the fcitx5 version of Sekka runs at the same time and another process has it open). Conversion continues with the master dictionary, but learning and word registration are not kept |
| `Sekka: 設定に誤りがあります` (settings contain an error) | The settings file has a value that is not accepted |

- Desktop notification: one desktop notification per kind (in GNOME, a notification in the top
  bar). Its body states the kind and what to do (the dictionary path, the names of the rejected
  settings items). Typed characters and dictionary contents are not included.
- The line above the candidates: at the first keystroke after the notice, the same text is shown
  in the line above the candidates (several notices are joined with ` / `). It stays until the
  preedit becomes empty again and is not shown after that. Even where notifications do not
  arrive, this line tells you.
- The same notice is shown only once until the state changes. It is not repeated at every
  keystroke or focus. A dictionary notice does not change until the engine restarts. A settings
  error is notified again if it happens again after you fixed it.
- Keystrokes do not stop because of a notice. After fixing a dictionary, run `ibus restart`.

## Word registration, SandS and sticky shift

The keystrokes are the same as in the fcitx5 version (word registration and the "SandS and sticky
shift" section of the
[usage guide](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.en.md#sands-and-sticky-shift)
of the fcitx5 version). SandS and sticky shift are turned on with `SandS` and `StickyShiftKey` in
the settings file (both off by default).

How they look in IBus:

- Word registration (Ctrl-R during conversion): the reading being registered and the prompt are
  shown in the line above the candidates as "reading 登録 " (for example `せっか 登録 `). The preedit
  (at the input position of the application) shows the word being composed, with an underline only
  on the segment you are typing now and a cursor. Enter commits the word to the application, and
  Esc or Ctrl-G returns to the display before the registration.
- A single tap of Space with SandS (pressed and released without any other key in between): the
  engine sends Space back to the application, which inserts one space. Letters typed while holding
  Space are uppercase, and releasing Space then inserts no space.

## Known limitations

- In applications that do not pass key releases to the engine, SandS does not work (the engine
  cannot tell that Space was released).
- In old Qt5 applications and applications connected through XIM, the Space that the engine sends
  back for a single tap of SandS may not arrive.
