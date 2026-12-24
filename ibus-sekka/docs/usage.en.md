# Using ibus-sekka

[日本語版 / Japanese version](usage.md)

## Try it first

Switch the input source to Sekka. Try typing the following.

| Type | Result |
|---|---|
| `Nihongo` Ctrl-J | 日本語 |
| `desu` Ctrl-J | です |
| `kanJi` Ctrl-J | 感じ |

- For a word you want in kanji, make **the first letter uppercase**; where hiragana is fine, type in
  lowercase. For a word with okurigana, make **the letter where the okurigana starts uppercase**.
- A converted word is committed when you simply go on typing.
- If the word is not the one you want, press Ctrl-J again. The candidate window opens: press the label
  key (`a` `s` `d` `f` `j` `k` `l`) of the candidate you want.
- To type English, do not press Ctrl-J: type the word and press Space or Enter, and it goes in exactly
  as typed.

## How it looks in IBus

- **The word shown before you press**: while you type romaji, the word that Ctrl-J would give right
  now is shown in the line above the candidates, like `[日本語]`.
- **Registering a word** (Ctrl-R): the reading is shown in the line above the candidates as "reading
  登録 " (for example `せっか 登録 `). The word you are typing is shown at the input position of the
  application, with an underline only on the segment you are typing now.
- **Deleting from the dictionary** (Ctrl-X): the question 「辞書から消す？」 is also shown in the line
  above the candidates.

The keys, the layout of the candidates, SandS and sticky shift can be changed in the settings file.
See [Configuration](settings.en.md) for the items.

## More

Everything beyond this works the same way in every version of Sekka and is described in
[Using Sekka](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md).

- [Hiragana, katakana and letters](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#4-hiragana-katakana-and-letters)
- [Symbols and numbers](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#5-symbols-and-numbers)
- [Prefixes and suffixes](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#6-prefixes-and-suffixes)
- [Narrowing the candidates with a hint](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#7-narrowing-the-candidates-with-a-hint)
- [Registering and deleting words](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#8-registering-and-deleting-words)
- [Pressing Shift less (SandS and sticky shift)](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#9-pressing-shift-less)
- [Key reference](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#10-key-reference)
- [Typing with Alt held down](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md#typing-with-alt-held-down-linux-versions-only)

## Failure notices

When a dictionary cannot be opened or the settings contain an error, you are told with one of these
texts (in Japanese).

| Notice text | When |
|---|---|
| `Sekka: マスター辞書が見つかりません` (master dictionary not found) | The master dictionary is not found (including when the file in the `DictionaryPath` setting does not exist). Conversion is not possible |
| `Sekka: マスター辞書を開けません` (cannot open the master dictionary) | The master dictionary exists but cannot be opened |
| `Sekka: ユーザー辞書を開けません` (cannot open the user dictionary) | The user dictionary cannot be opened (for example when the fcitx5 version of Sekka is running at the same time). Conversion works, but learned and registered words are not kept |
| `Sekka: 設定に誤りがあります` (settings contain an error) | The settings file has a value that is not accepted |

- The notice appears both as a desktop notification and, the next time you type, in the line above the
  candidates. The notification also names the dictionary path or the settings items in error. It never
  contains what you typed or the contents of a dictionary.
- The line above the candidates stays until no typed text is left. Several notices are joined with
  ` / `.
- The same notice appears only once until the state changes. A settings error is notified again if it
  happens again after you fixed it.
- Typing does not stop because of a notice. After fixing a dictionary, run `ibus restart`.

## Known limitations

- In applications that do not tell the engine when a key is released, SandS does not work.
- When you press and release Space alone with SandS, the engine sends Space back to the application,
  which inserts one space. In old Qt5 applications and applications connected through XIM, this Space
  may not arrive.
