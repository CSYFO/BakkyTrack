import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QLocale
from PyQt6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QMainWindow

from i18n import CATALOG_DIR, LanguageManager, add_combo_item, bind_text, browser_locale, locale_for, message, number, tr
from ui.titlebar import TitleBar


class LocaleTests(unittest.TestCase):
    def test_system_keeps_region_and_falls_back_to_english(self):
        self.assertEqual(locale_for("system", QLocale("fr_CA")).name(), "fr_CA")
        self.assertEqual(locale_for("system", QLocale("es_ES")).language(), QLocale.Language.English)
        self.assertEqual(locale_for("invalid").language(), QLocale.Language.English)


class TranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.manager = LanguageManager(self.app, "en")

    def tearDown(self):
        for translator in self.manager.translators:
            self.app.removeTranslator(translator)
            translator.deleteLater()
        QLocale.setDefault(QLocale.system())
        self.app.processEvents()

    def test_live_translation_keeps_input_and_combo_data(self):
        label = bind_text(QLabel(), message("Dashboard"))
        entry = bind_text(QLineEdit(), message("Automatic detection"), "setPlaceholderText")
        entry.setText("typed text")
        combo = QComboBox()
        add_combo_item(combo, "English", "en")
        add_combo_item(combo, message("Automatic"), "auto")
        combo.setCurrentIndex(1)
        changes = []
        combo.currentIndexChanged.connect(changes.append)
        for code, expected in (("de", "Übersicht"), ("fr", "Tableau de bord"), ("en", "Dashboard")):
            self.manager.set_language(code)
            self.app.processEvents()
            self.assertEqual(label.text(), expected)
            self.assertEqual(entry.text(), "typed text")
            self.assertEqual(combo.currentData(), "auto")
        self.assertEqual(changes, [])

    def test_placeholders_plural_and_formatting_come_from_catalog(self):
        self.manager.set_language("de")
        self.assertEqual(tr("● Loading…"), "● Wird geladen …")
        self.assertEqual(tr("✓ Found: {path}", path=r"D:\test"), r"✓ Gefunden: D:\test")
        self.assertEqual(tr("✓ Configured in %n folder(s)", n=1), "✓ In 1 Ordner eingerichtet")
        self.assertEqual(tr("✓ Configured in %n folder(s)", n=2), "✓ In 2 Ordnern eingerichtet")
        self.assertEqual(number(109.27, 2), "109,27")
        self.assertEqual(browser_locale(self.manager)["text"]["victory"], "SIEG")

    def test_missing_catalog_uses_english_source(self):
        with tempfile.TemporaryDirectory() as folder, patch("i18n.CATALOG_DIR", Path(folder)):
            with self.assertLogs("i18n", "WARNING") as log:
                self.manager.set_language("fr")
        self.assertIn("file is missing", " ".join(log.output))
        self.assertEqual(self.manager.preference, "fr")
        self.assertEqual(self.manager.language, "en")
        self.assertEqual(tr("Dashboard"), "Dashboard")

    def test_system_fallback_can_recover_without_changing_preference_or_input(self):
        entry = QLineEdit("typed text")
        window = QMainWindow()
        bar = TitleBar(window)
        with tempfile.TemporaryDirectory() as folder:
            local = Path(folder)
            catalog = local / "bakkytrack_fr.qm"
            catalog.write_bytes(b"corrupt")
            shutil.copyfile(CATALOG_DIR / "bakkytrack_en.qm", local / "bakkytrack_en.qm")
            with patch("i18n.CATALOG_DIR", local), patch(
                "i18n.locale_for", side_effect=lambda pref: locale_for(pref, QLocale("fr_CA"))
            ):
                with self.assertLogs("i18n", "WARNING") as log:
                    self.manager.set_language("system")
                self.assertIn("invalid", " ".join(log.output))
                bar.set_language(self.manager.preference, self.manager.language, self.manager.using_fallback)
                self.assertEqual(bar._lang_btn.text(), "EN")
                self.assertIn("Using English", bar._lang_btn.toolTip())
                self.assertEqual(self.manager.preference, "system")
                shutil.copyfile(CATALOG_DIR / "bakkytrack_fr.qm", catalog)
                self.manager.set_language("system")
                bar.set_language(self.manager.preference, self.manager.language, self.manager.using_fallback)
                self.assertEqual(bar._lang_btn.text(), "FR")
                self.assertEqual(self.manager.locale.name(), "fr_CA")
                self.assertEqual(entry.text(), "typed text")
                self.assertEqual(tr("Dashboard"), "Tableau de bord")

    def test_wrong_language_catalog_falls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            local = Path(folder)
            shutil.copyfile(CATALOG_DIR / "bakkytrack_fr.qm", local / "bakkytrack_de.qm")
            shutil.copyfile(CATALOG_DIR / "bakkytrack_en.qm", local / "bakkytrack_en.qm")
            with patch("i18n.CATALOG_DIR", local), self.assertLogs("i18n", "WARNING") as log:
                self.manager.set_language("de")
        self.assertIn("expected 'de'", " ".join(log.output))
        self.assertEqual(self.manager.preference, "de")
        self.assertTrue(self.manager.using_fallback)
        self.assertEqual(self.manager.language, "en")
