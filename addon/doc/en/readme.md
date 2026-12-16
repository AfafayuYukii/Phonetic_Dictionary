# Phonetic Dictionary

**NVDA add-on for customizable character, punctuation, and capital-letter pronunciation**

- **Version:** 1.0
- **Supported scripts:** Latin, Cyrillic (Russian), and Georgian
- **License:** GNU General Public License, version 2 only (GPL-2.0-only)
- **Copyright:** Copyright (C) 2026 Yukii

> Maintainer: Yukii. The package has been tested by the maintainer on NVDA 2026.1. If you are building or redistributing a modified version, preserve applicable copyright notices and verify compatibility with the NVDA version you use.

## Overview

Phonetic Dictionary adds a **Phonetic Dictionary** category to NVDA's Settings dialog. It lets users customize the spoken descriptions of supported letters and configure language-specific pronunciations for capital letters and special characters.

The add-on is intended for users who spell text or have NVDA announce individual characters in English, Russian, or Georgian.

## Features

### Letter descriptions

The settings panel provides editable entries for:

- Latin letters `a`–`z` (English)
- Russian letters `а`–`я`, including `ё`
- Georgian Mkhedruli letters

Enter the word you want NVDA to speak for a letter. Leave the field empty to use NVDA's normal character description. The panel displays reference/default descriptions beside the letters; these labels are not custom values unless you enter them.

### Capital-letter prefixes

The panel has separate prefix fields for English, Russian, and Georgian. When NVDA's spelling speech routine requests a capital cue for an individual uppercase character, the configured prefix is spoken before the character's normal spelling output.

Leave a language's field empty to retain NVDA's normal capital-letter behavior. The prefix is selected from the script of the character. If the script cannot be determined, the implementation falls back to English.

### Special-character pronunciations

The panel provides a multiline replacement list for each language. Enter one mapping per line using:

```text
!=exclamation mark
?=question mark
==equals
space=space
```

The general format is `symbol=replacement`.

- Use `==replacement` to define the equals sign itself.
- Use `space=replacement` to define the space character.
- A symbol key must resolve to one character.
- The replacement is the text NVDA should speak for that symbol.

These overrides are applied by the add-on's individual-symbol processing hook, including character-by-character contexts. Whole-line symbol processing is intentionally left to NVDA's normal symbol-level behavior; this add-on does **not** promise to replace punctuation in every whole-line reading mode.

The language for a symbol is selected from the script detected in the text. If a symbol-processing call contains no recognizable script, the add-on uses the most recently detected symbol language; English is the initial fallback.

### Reset

The **Clear all custom pronunciations** button clears the letter overrides, capital prefixes, and special-character mappings in the panel. NVDA's normal behavior is then used where no custom value is configured.

## Installation

1. Open NVDA's Add-on Store or install the `.nvda-addon` package using NVDA.
2. Confirm the installation prompt.
3. Restart NVDA if requested.
4. Open NVDA Settings and select **Phonetic Dictionary**.

## Configuration

Open **NVDA Settings → Phonetic Dictionary**.

- For letters, enter a custom spoken word in the field next to the letter.
- For capitals, enter the prefix to announce before a capital letter for each language.
- For special characters, enter one `symbol=replacement` mapping per line in the relevant language box.
- Leave a field blank to fall back to NVDA's normal behavior.
- Select **Clear all custom pronunciations** to clear all custom entries in this panel.

## Compatibility and limitations

- The package manifest currently declares NVDA 2023.1 as the minimum version and 2026.1 as the last tested version. The maintainer reports testing this release with NVDA 2026.1.
- The add-on wraps NVDA character-description, symbol-processing, and spelling-speech functions. Changes to those internal NVDA APIs may affect compatibility with future NVDA releases.
- The symbol replacement feature operates through individual-symbol processing. Whole-line reading continues to use NVDA's normal symbol-level processing, as described above.
- This documentation describes the source package inspected for version 1.0. Test the actual release package on a clean NVDA profile before publishing.

## Troubleshooting

1. Confirm the add-on is enabled in NVDA's Add-on Store.
2. Reopen NVDA Settings and verify that the Phonetic Dictionary category is present.
3. Check that the relevant custom field is not empty and that the mapping syntax is valid.
4. For a punctuation-only announcement, remember that the language comes from the most recently detected script, with English as the initial fallback.
5. If a problem persists, provide the NVDA version, add-on version, reproduction steps, and relevant NVDA log entries when reporting it.

## Source code and license

The source code in this project is distributed under the GNU General Public License, version 2 only. The complete license text is provided in the repository-root [`COPYING.txt`](COPYING.txt) and is also included in each released `.nvda-addon` package. Copyright notices in source files identify the applicable contributors; do not remove or replace notices belonging to other contributors.

## Support and contributions

- **Maintainer:** Yukii
- **Issue tracker:** [https://github.com/AfafayuYukii/Phonetic_Dictionary/issues](https://github.com/AfafayuYukii/Phonetic_Dictionary/issues)

Bug reports should include the NVDA version, add-on version, steps to reproduce, expected behavior, and actual behavior. Do not include private or sensitive information in public reports.
