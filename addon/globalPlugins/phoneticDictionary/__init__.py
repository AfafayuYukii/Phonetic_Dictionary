# Phonetic Dictionary addon for NVDA
# Lets the user override the word spoken for each letter (e.g. Alpha -> Apple)
# Copyright (C) 2026 Yukii
# Licensed under the GNU General Public License, version 2

import wx
import inspect
import re
import config
import globalPluginHandler
import gui
from logHandler import log
from gui.settingsDialogs import SettingsPanel, NVDASettingsDialog
import characterProcessing
import addonHandler

addonHandler.initTranslation()

LATIN_LETTERS = "abcdefghijklmnopqrstuvwxyz"
RUSSIAN_LETTERS = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
GEORGIAN_LETTERS = "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ"
LETTERS = LATIN_LETTERS + RUSSIAN_LETTERS + GEORGIAN_LETTERS

# The default NATO words, shown to the user as a placeholder/reference.
# These are only used for display in the settings panel; the actual
# fallback speech still comes from NVDA's own locale character
# description data, so other languages/locales keep working normally.
_DEFAULT_NATO = {
	"a": "Alpha", "b": "Bravo", "c": "Charlie", "d": "Delta", "e": "Echo",
	"f": "Foxtrot", "g": "Golf", "h": "Hotel", "i": "India", "j": "Juliet",
	"k": "Kilo", "l": "Lima", "m": "Mike", "n": "November", "o": "Oscar",
	"p": "Papa", "q": "Quebec", "r": "Romeo", "s": "Sierra", "t": "Tango",
	"u": "Uniform", "v": "Victor", "w": "Whiskey", "x": "Xray", "y": "Yankee",
	"z": "Zulu",
}

# Defaults copied from NVDA's own locale characterDescriptions.dic files:
# source/locale/ru/characterDescriptions.dic and source/locale/ka/characterDescriptions.dic.
# These are the actual phonetic descriptions NVDA uses for Russian and Georgian,
# rather than guessed alphabet names or the current UI locale's fallback.
_RUSSIAN_NAMES = {
	"а": "Анна", "б": "Борис", "в": "Василий", "г": "Григорий",
	"д": "Дмитрий", "е": "Елена", "ё": "Ёлка", "ж": "Женя",
	"з": "Зинаида", "и": "Иван", "й": "Иван краткий",
	"к": "Константин", "л": "Леонид", "м": "Михаил", "н": "Николай",
	"о": "Ольга", "п": "Павел", "р": "Роман", "с": "Семён",
	"т": "Татьяна", "у": "Ульяна", "ф": "Фёдор", "х": "Харитон",
	"ц": "Цапля", "ч": "Человек", "ш": "Шура", "щ": "Щука",
	"ъ": "Твёрдый знак", "ы": "Еры", "ь": "Мягкий знак",
	"э": "Эхо", "ю": "Юрий", "я": "Яков",
}
_GEORGIAN_NAMES = {
	"ა": "არწივი", "ბ": "ბურთი", "გ": "გრიგალი", "დ": "დილა",
	"ე": "ენა", "ვ": "ვაზი", "ზ": "ზარი", "თ": "თოკი",
	"ი": "იხვი", "კ": "კომში", "ლ": "ლარნაკი", "მ": "მარწყვი",
	"ნ": "ნიავი", "ო": "ოქრო", "პ": "პური", "ჟ": "ჟოლო",
	"რ": "რემა", "ს": "სორო", "ტ": "ტალახი", "უ": "უსტარი",
	"ფ": "ფანქარი", "ქ": "ქარი", "ღ": "ღორი", "ყ": "ყანა",
	"შ": "შუქი", "ჩ": "ჩირი", "ც": "ციყვი", "ძ": "ძოწი",
	"წ": "წიწვი", "ჭ": "ჭრიჭინა", "ხ": "ხე", "ჯ": "ჯაჭვი",
	"ჰ": "ჰამაკი",
}


def _getDefaultLabel(letter):
	"""Return the actual NVDA locale description for this letter."""
	if letter in _RUSSIAN_NAMES:
		return _RUSSIAN_NAMES[letter]
	if letter in _GEORGIAN_NAMES:
		return _GEORGIAN_NAMES[letter]
	return _("no description")

CONFIG_SECTION = "phoneticDictionary"

# Add our section to NVDA's config spec. Every key defaults to an empty
# string, meaning "no override -- use NVDA's normal character description".
# This must happen before the settings panel or the patched lookup
# function are used.
_configSpec = config.conf.spec.setdefault(CONFIG_SECTION, {})
for letter in LETTERS:
	_configSpec.setdefault(letter, 'string(default="")')
for _lang in ("en", "ru", "ka"):
	_configSpec.setdefault(_lang + "SymbolReplacements", 'string(default="")')
	_configSpec.setdefault(_lang + "CapitalPrefix", 'string(default="")')
_configSpec.setdefault("migratedScriptSwitcherSymbols", "boolean(default=False)")
_configSpec.setdefault("migratedScriptSwitcherCapitals", "boolean(default=False)")

# Preserve existing custom symbol names from Script Switcher on the first run.
# This is a one-time migration so clearing them later in this panel stays cleared.
_pdConfig = config.conf[CONFIG_SECTION]
if not _pdConfig["migratedScriptSwitcherSymbols"]:
	try:
		_legacyConfig = config.conf.get("scriptSwitcher", {})
		for _lang in ("en", "ru", "ka"):
			_key = _lang + "SymbolReplacements"
			if not _pdConfig.get(_key) and _legacyConfig.get(_key):
				_pdConfig[_key] = _legacyConfig[_key]
	except Exception:
		log.debug("Phonetic Dictionary: could not migrate Script Switcher symbol settings", exc_info=True)
	_pdConfig["migratedScriptSwitcherSymbols"] = True

# Move existing capital-letter prefixes out of Script Switcher's configuration.
# The legacy keys remain readable in Script Switcher solely for this migration.
if not _pdConfig["migratedScriptSwitcherCapitals"]:
	try:
		_legacyConfig = config.conf.get("scriptSwitcher", {})
		for _lang in ("en", "ru", "ka"):
			_key = _lang + "CapitalPrefix"
			if not _pdConfig.get(_key) and _legacyConfig.get(_key):
				_pdConfig[_key] = _legacyConfig[_key]
	except Exception:
		log.debug("Phonetic Dictionary: could not migrate Script Switcher capital settings", exc_info=True)
	_pdConfig["migratedScriptSwitcherCapitals"] = True


# Keep a reference to NVDA's original lookup function so we can fall back
# to it, and so we can restore it cleanly if the addon is disabled.
# Language-specific punctuation names, moved from Script Switcher.
_SYMBOL_LANGS = ("ka", "ru", "en")
_SYMBOL_LANG_RE = re.compile(
	"([\\u10a0-\\u10ff\\u1c90-\\u1cbf\\u2d00-\\u2d2f]+)|"
	"([\\u0400-\\u052f\\u1c80-\\u1c8f\\u2de0-\\u2dff\\ua640-\\ua69f]+)|"
	"([A-Za-z\\u00c0-\\u024f\\u1e00-\\u1eff]+)"
)


def _languageForText(text):
	lang = None
	for match in _SYMBOL_LANG_RE.finditer(text or ""):
		lang = _SYMBOL_LANGS[match.lastindex - 1]
	return lang


def _parseSymbolReplacements(value):
	"""Parse one symbol=replacement entry per line."""
	result = {}
	for line in (value or "").splitlines():
		stripped = line.lstrip()
		if stripped.startswith("=="):
			symbol, replacement = "=", stripped[2:]
		elif stripped.startswith("=") and len(stripped) != len(line):
			symbol, replacement = " ", stripped[1:]
		elif "=" in line:
			symbol, replacement = line.split("=", 1)
			symbol = symbol.strip()
			if symbol.lower() == "space":
				symbol = " "
		else:
			continue
		if len(symbol) == 1:
			result[symbol] = replacement.strip()
	return result


_originalGetCharacterDescription = characterProcessing.getCharacterDescription


def _patchedGetCharacterDescription(locale, character):
	"""Replacement for characterProcessing.getCharacterDescription.
	Checks the user's custom phonetic dictionary first; if the character
	has no override configured, defers to NVDA's normal behaviour.
	"""
	if character and len(character) == 1:
		lowered = character.lower()
		if lowered in LETTERS:
			override = config.conf[CONFIG_SECTION].get(lowered, "")
			if override:
				return (override,)
	return _originalGetCharacterDescription(locale, character)


def _makeCapitalWrapper(fn):
	"""Apply this add-on's per-language prefix when NVDA spells a capital letter."""
	try:
		sig = inspect.signature(fn)
	except (TypeError, ValueError):
		return None

	def wrapper(*args, **kwargs):
		try:
			bound = sig.bind_partial(*args, **kwargs)
			text = bound.arguments.get("text", "")
			if not (
				isinstance(text, str)
				and len(text) == 1
				and text.isupper()
				and bound.arguments.get("sayCapForCapitals", False)
			):
				return fn(*bound.args, **bound.kwargs)
			lang = _languageForText(text) or "en"
			prefix = config.conf[CONFIG_SECTION].get(lang + "CapitalPrefix", "").strip()
			if not prefix:
				return fn(*bound.args, **bound.kwargs)
			# Prevent NVDA from adding its own generic capital cue as well.
			bound.arguments["sayCapForCapitals"] = False
			return iter([prefix + " "] + list(fn(*bound.args, **bound.kwargs)))
		except Exception:
			log.error("Phonetic Dictionary: per-language capital prefix failed", exc_info=True)
			return fn(*args, **kwargs)

	wrapper.__name__ = getattr(fn, "__name__", "_getSpellingSpeechWithoutCharMode")
	wrapper._phoneticDictionaryCapitalWrapped = fn
	return wrapper


class PhoneticDictionaryPanel(SettingsPanel):
	# Translators: title of the Phonetic Dictionary settings panel
	title = _("Phonetic Dictionary")

	def makeSettings(self, settingsSizer):
		helpText = wx.StaticText(
			self,
			label=_(
				"Enter a custom word to use for a letter, or leave blank to use "
				"NVDA's default (shown in brackets)."
			),
		)
		settingsSizer.Add(helpText, border=10, flag=wx.BOTTOM)

		self.edits = {}

		def addLanguageSection(sectionTitle, letters):
			heading = wx.StaticText(self, label=sectionTitle)
			heading.SetFont(heading.GetFont().Bold())
			settingsSizer.Add(heading, border=10, flag=wx.TOP | wx.BOTTOM)

			gridSizer = wx.FlexGridSizer(cols=4, hgap=15, vgap=8)
			for letter in letters:
				if letter in _DEFAULT_NATO:
					defaultText = _DEFAULT_NATO[letter]
				else:
					defaultText = _getDefaultLabel(letter)

				# Keep Georgian labels in Mkhedruli (the familiar lowercase
				# alphabet). upper() converts them to Mtavruli code points,
				# which some Windows UI fonts do not contain.
				displayLetter = letter if letter in GEORGIAN_LETTERS else letter.upper()
				labelText = _("{letter} (default: {default}):").format(
					letter=displayLetter, default=defaultText
				)
				label = wx.StaticText(self, label=labelText)
				currentValue = config.conf[CONFIG_SECTION].get(letter, "")
				edit = wx.TextCtrl(self, value=currentValue, size=(120, -1))
				self.edits[letter] = edit
				gridSizer.Add(label, flag=wx.ALIGN_CENTER_VERTICAL)
				gridSizer.Add(edit)
			settingsSizer.Add(gridSizer, border=5, flag=wx.LEFT | wx.BOTTOM)

		addLanguageSection(_("Latin letters"), LATIN_LETTERS)
		addLanguageSection(_("Russian letters"), RUSSIAN_LETTERS)
		addLanguageSection(_("Georgian letters"), GEORGIAN_LETTERS)

		capitalHeading = wx.StaticText(self, label=_("Capital-letter pronunciations"))
		capitalHeading.SetFont(capitalHeading.GetFont().Bold())
		settingsSizer.Add(capitalHeading, border=10, flag=wx.TOP | wx.BOTTOM)
		capitalHelp = wx.StaticText(
			self,
			label=_(
				"Enter the word to announce before a capital letter in each language. "
				"Leave a field blank to use NVDA's normal capital-letter behavior."
			),
		)
		capitalHelp.Wrap(650)
		settingsSizer.Add(capitalHelp, border=5, flag=wx.BOTTOM)
		self.capitalEdits = {}
		for lang, labelText in (("en", _("English")), ("ru", _("Russian")), ("ka", _("Georgian"))):
			label = wx.StaticText(self, label=_("%s capital prefix:") % labelText)
			edit = wx.TextCtrl(self, value=config.conf[CONFIG_SECTION].get(lang + "CapitalPrefix", ""), size=(220, -1))
			settingsSizer.Add(label, border=3, flag=wx.TOP)
			settingsSizer.Add(edit, flag=wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, border=5)
			self.capitalEdits[lang] = edit

		# Keep the punctuation controls in this add-on's own settings panel.
		symbolHeading = wx.StaticText(self, label=_("Special character pronunciations"))
		symbolHeading.SetFont(symbolHeading.GetFont().Bold())
		settingsSizer.Add(symbolHeading, border=10, flag=wx.TOP | wx.BOTTOM)
		symbolHelp = wx.StaticText(
			self,
			label=_(
				"Enter one replacement per line as symbol=word. These names are used "
				"when reading a character or typing it. Whole-line reading keeps NVDA's "
				"usual symbol-level behavior. For example, !=exclamation mark and "
				"?=question mark. To define the equals sign, write ==equals. "
				"To define the space, write space=word. Punctuation follows the most "
				"recently detected language (English, Russian, or Georgian)."
			),
		)
		symbolHelp.Wrap(650)
		settingsSizer.Add(symbolHelp, border=5, flag=wx.BOTTOM)
		self.symbolEdits = {}
		for lang, labelText in (("en", _("English")), ("ru", _("Russian")), ("ka", _("Georgian"))):
			label = wx.StaticText(self, label=_("%s symbol replacements (one per line):") % labelText)
			settingsSizer.Add(label, border=3, flag=wx.TOP)
			edit = wx.TextCtrl(
				self,
				value=config.conf[CONFIG_SECTION].get(lang + "SymbolReplacements", ""),
				style=wx.TE_MULTILINE | wx.WANTS_CHARS,
				size=(-1, 96),
			)
			settingsSizer.Add(edit, proportion=0, flag=wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, border=5)
			edit.Bind(wx.EVT_CHAR_HOOK, self._onSymbolCharHook)
			self.symbolEdits[lang] = edit
		self.Bind(wx.EVT_CHAR_HOOK, self._onSymbolCharHook)

		resetButton = wx.Button(self, label=_("Clear all custom pronunciations"))
		resetButton.Bind(wx.EVT_BUTTON, self.onResetAll)
		settingsSizer.Add(resetButton, border=10, flag=wx.TOP)

	def _onSymbolCharHook(self, evt):
		if evt.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
			focus = wx.Window.FindFocus()
			if focus in tuple(self.symbolEdits.values()):
				focus.WriteText("\n")
				evt.StopPropagation()
				return
		evt.Skip()

	def onResetAll(self, evt):
		for letter, edit in self.edits.items():
			edit.SetValue("")
		for edit in self.symbolEdits.values():
			edit.SetValue("")
		for edit in self.capitalEdits.values():
			edit.SetValue("")

	def onSave(self):
		for letter, edit in self.edits.items():
			config.conf[CONFIG_SECTION][letter] = edit.GetValue().strip()
		for lang, edit in self.symbolEdits.items():
			config.conf[CONFIG_SECTION][lang + "SymbolReplacements"] = edit.GetValue()
		for lang, edit in self.capitalEdits.items():
			config.conf[CONFIG_SECTION][lang + "CapitalPrefix"] = edit.GetValue().strip()

	def isValid(self):
		return True


class GlobalPlugin(globalPluginHandler.GlobalPlugin):

	def __init__(self):
		super().__init__()
		self._activeSymbolLanguage = "en"
		self._symbolPatches = {}
		self._speechPatch = None
		# Apply the patches so NVDA actually speaks the custom words.
		characterProcessing.getCharacterDescription = _patchedGetCharacterDescription
		self._patchSymbolProcessing()
		self._patchCapitalPronunciation()
		# Add our panel as its own category in NVDA's multi-page Settings dialog.
		NVDASettingsDialog.categoryClasses.append(PhoneticDictionaryPanel)

	def _patchCapitalPronunciation(self):
		try:
			import speech.speech as speechModule
		except Exception:
			log.error("Phonetic Dictionary: cannot import speech.speech", exc_info=True)
			return
		name = "_getSpellingSpeechWithoutCharMode"
		original = getattr(speechModule, name, None)
		if original is None:
			log.debug("Phonetic Dictionary: NVDA spelling function %s is unavailable", name)
			return
		wrapper = _makeCapitalWrapper(original)
		if wrapper is not None:
			setattr(speechModule, name, wrapper)
			self._speechPatch = (speechModule, name, original, wrapper)

	def _patchSymbolProcessing(self):
		for name in ("processSpeechSymbols", "processSpeechSymbol"):
			original = getattr(characterProcessing, name, None)
			if original is None:
				continue
			try:
				signature = inspect.signature(original)
			except (TypeError, ValueError):
				continue

			def makeWrapper(fn, sig, funcName):
				def wrapper(*args, **kwargs):
					try:
						bound = sig.bind_partial(*args, **kwargs)
						textName = "text" if "text" in bound.arguments else (
							"symbol" if "symbol" in bound.arguments else None
						)
						if textName is None:
							return fn(*args, **kwargs)
						text = bound.arguments.get(textName, "")
						if not isinstance(text, str):
							return fn(*args, **kwargs)
						lang = _languageForText(text)
						if lang:
							self._activeSymbolLanguage = lang
						if funcName == "processSpeechSymbols":
							# Whole-line processing keeps NVDA's usual symbol-level behavior.
							# Its final script becomes the language for following punctuation-only calls.
							return fn(*args, **kwargs)
						lang = lang or self._activeSymbolLanguage or "en"
						if "locale" in bound.arguments:
							bound.arguments["locale"] = lang
						if funcName == "processSpeechSymbol":
							mapping = _parseSymbolReplacements(
								config.conf[CONFIG_SECTION].get(lang + "SymbolReplacements", "")
							)
							if text in mapping and mapping[text]:
								return mapping[text]
						return fn(*bound.args, **bound.kwargs)
					except Exception:
						log.exception("Phonetic Dictionary: symbol pronunciation override failed")
						return fn(*args, **kwargs)
				wrapper.__name__ = getattr(fn, "__name__", funcName)
				wrapper._phoneticDictionaryWrapped = fn
				return wrapper

			wrapped = makeWrapper(original, signature, name)
			setattr(characterProcessing, name, wrapped)
			self._symbolPatches[name] = (original, wrapped)

	def terminate(self):
		super().terminate()
		# Restore NVDA's spelling routine only if our wrapper is still installed.
		if self._speechPatch:
			speechModule, name, original, wrapper = self._speechPatch
			if getattr(speechModule, name, None) is wrapper:
				setattr(speechModule, name, original)
			self._speechPatch = None
		# Restore only functions that are still wrapped by this instance.
		for name, (original, wrapped) in self._symbolPatches.items():
			if getattr(characterProcessing, name, None) is wrapped:
				setattr(characterProcessing, name, original)
		# Restore the original lookup function.
		if characterProcessing.getCharacterDescription is _patchedGetCharacterDescription:
			characterProcessing.getCharacterDescription = _originalGetCharacterDescription
		# Remove our category so it doesn't linger if the addon is disabled/removed.
		try:
			NVDASettingsDialog.categoryClasses.remove(PhoneticDictionaryPanel)
		except ValueError:
			pass
