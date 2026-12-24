# Configuring ibus-sekka

[日本語版 / Japanese version](settings.md)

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
