import unittest
from pathlib import Path
from types import SimpleNamespace

from desktop import Editor
from hero_editor import d2s, gamedata, items
from heropages import BUILDS
from skill_help import HELP

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_templates(self):
        data = gamedata.GameData()
        self.assertEqual(len(BUILDS), 23)
        for name in BUILDS:
            with self.subTest(name=name):
                raw = (ROOT / "heroes" / (name + ".d2s")).read_bytes()
                char = d2s.D2S.parse(raw)
                block = items.ItemBlock.parse(char.tail, data.item_tables,
                                              has_merc=bool(char.merc_id))
                self.assertEqual(block.to_tail(), char.tail)
                self.assertEqual(char.to_bytes(), raw)

    def test_skills(self):
        data = gamedata.GameData()
        ids = {s["id"] for cls in d2s.CLASS_NAMES for s in data.class_skills(cls)}
        self.assertEqual(ids, set(HELP))
        self.assertEqual(len(ids), 240)
        self.assertEqual(len(list((ROOT / "skill-panels").glob("*.png"))), 24)

    def test_shift_steps_and_points(self):
        char = d2s.parse_file(ROOT / "heroes" / "blank.bin")
        char.set_stat("SkillPoints", 120)
        data = gamedata.GameData()
        noop = lambda *args: None
        field = SimpleNamespace(get=lambda: char.get_stat("SkillPoints"), set=noop)
        editor = SimpleNamespace(char=char, data=data, skill_points=field,
                                 skill_rows=data.class_skills(char.class_name),
                                 clear_hover=noop, update_skill_summary=noop,
                                 show_skill_image=noop, dirty=noop, status=field)
        for step in [1] * 6 + [-1] * 6:
            expected = min(99, max(0, char.skills[0] + step * 20))
            Editor.adjust_skill(editor, 0, step, True)
            saved = d2s.D2S.parse(char.to_bytes())
            self.assertEqual(saved.skills[0], expected)
            self.assertEqual(saved.get_stat("SkillPoints"), 120 - expected)
