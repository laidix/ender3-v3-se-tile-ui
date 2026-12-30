# Languages

Every language is one file in `klipper/languages`, for example `de.json`. Klipper reads
them when it starts, and the screen offers all of them in *Settings*, *Screen*,
*Language*. A text that is missing in a file stays English.

## Correct a text

Change it in the file and restart Klipper. Please send it as a pull request or open an
issue, the languages were not all checked by people who speak them.

## Add a language

```
python3 tools/texts.py new > klipper/languages/xx.json
```

This writes a file with all English texts. Fill in:

| Entry | Meaning |
|---|---|
| `name` | Name of the language in that language |
| `days`, `short`, `months` | From Monday and from January |
| `date` | Order of `{day}`, `{number}` and `{month}` |
| `texts` | English on the left, your text on the right |

Keep signs like `%d` and `%s` in the same order: a number or a name takes their place.
`%%` is a percent sign.

`python3 tools/texts.py` finds texts that are missing. With the
[simulator](development.md#simulator), `UI_LANG=xx python3 tests/test_screens.py` also
finds texts that are too long for a screen.

## Letters

The fonts of the display have room for 95 signs. Besides the English letters there are
ä ö ü Ä Ö Ü ß à è é ì ò ù. Other accents are left out: ë becomes e. Languages with
another alphabet need larger fonts, which is planned for a later version.
