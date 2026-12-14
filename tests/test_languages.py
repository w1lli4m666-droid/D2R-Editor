import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import languages
from hero_editor import gamedata, d2s, items
from heropages import LIB
from skill_help import HELP


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(languages.select, languages.choice, False)

    def test_windows_defaults(self):
        for tag, expected in [('en-US','en'), ('fr-FR','en'), ('ko-KR','ko'),
                              ('ja-JP','ja'), ('zh-HK','zh-TW'), ('zh-Hant','zh-TW'),
                              ('zh-TW','zh-TW'), ('zh-MO','zh-TW'), ('zh-SG','zh-CN'),
                              ('zh-Hans','zh-CN'), ('zh-CN','zh-CN')]:
            with patch.object(languages, 'windows_language', return_value=tag):
                languages.select('auto', save=False)
                self.assertEqual(languages.active, expected)

    def test_manual_choice(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
                languages, 'app_home', return_value=Path(folder)):
            for code in [*languages.NAMES, 'auto']:
                languages.select(code)
                self.assertEqual((Path(folder)/'language.txt').read_text('utf8'),code)

    def test_packs_and_roundtrip(self):
        raw = (LIB/'Javazon.d2s').read_bytes()
        languages.select('en', False)
        keys = set(languages.pack['ui'])
        for code in languages.NAMES:
            languages.select(code, False)
            data = languages.translate_tables(gamedata.GameData())
            if languages.pack:
                messages = languages.pack['ui']
                self.assertEqual(set(messages),keys)
                for key, value in messages.items():
                    self.assertCountEqual(re.findall(r'{[^}]+}',key), re.findall(r'{[^}]+}',value))
                self.assertTrue(all(languages.pack['help'][str(i)] for i in HELP))
            self.assertEqual(len(data.t['quest_names']),27)
            self.assertEqual(len(data.t['waypoint_names']),39)
            char = d2s.D2S.parse(raw)
            block = items.ItemBlock.parse(char.tail, data.item_tables,has_merc=bool(char.merc_id))
            self.assertEqual(block.to_tail(),char.tail)
            self.assertEqual(char.to_bytes(),raw)
