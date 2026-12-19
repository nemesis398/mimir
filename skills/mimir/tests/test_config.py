import json
import unittest

from helpers import (EXAMPLE_CONFIG, VaultTestCase, contact_data,
                     make_config)

import config


class ConfigTest(VaultTestCase):
    def example(self) -> dict:
        return json.loads(EXAMPLE_CONFIG.read_text(encoding="utf-8"))

    def write_config(self, data) -> None:
        text = data if isinstance(data, str) else json.dumps(data)
        self.write({".mimir.json": text})

    def assert_error_names(self, data, key: str) -> None:
        self.write_config(data)
        with self.assertRaises(config.ConfigError) as caught:
            config.load(self.vault)
        self.assertIn(key, str(caught.exception))

    def test_config_example_loads(self):
        self.write_config(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
        cfg = config.load(self.vault)
        self.assertEqual(cfg.states,
                         ("planned", "active", "paused", "done", "cancelled"))
        self.assertEqual(len(cfg.areas), 2)
        self.assertLessEqual({"project", "plan", "plan-part"}, set(cfg.kinds))
        plan = cfg.kinds["plan"]
        self.assertIsInstance(plan, config.Kind)
        self.assertEqual(plan.name, "plan")
        self.assertEqual(plan.progress, "checkboxes")
        self.assertIsInstance(cfg.view_properties, frozenset)
        self.assertIsInstance(cfg.size_cap_bytes, int)
        self.assertEqual(cfg.key_order, (
            "type", "status", "project", "domain", "progress", "updated",
            "created", "description", "tags", "aliases"))

    def test_system_folder_of_a_kind(self):
        for folder, expected in (("Contacts", "Contacts"),
                                 ("Contacts/", "Contacts"),
                                 ("Contacts/people", "Contacts/people"),
                                 ("people/Contacts", None),
                                 ("contacts", None), (None, None)):
            with self.subTest(folder=folder):
                cfg = make_config(contact_data(folder=folder))
                self.assertEqual(
                    cfg.system_folder_of(cfg.kinds["contact"]), expected)

    def test_example_has_a_system_folder_kind(self):
        self.write_config(self.example())
        cfg = config.load(self.vault)
        self.assertEqual(cfg.system_folder_of(cfg.kinds["contact"]),
                         "Contacts")
        self.assertIsNone(cfg.system_folder_of(cfg.kinds["meeting"]))

    def test_config_missing_key_names_it(self):
        data = self.example()
        del data["states"]
        self.assert_error_names(data, "states")

    def test_missing_file(self):
        with self.assertRaises(config.ConfigError) as caught:
            config.load(self.vault)
        self.assertIn(".mimir.json", str(caught.exception))

    def test_invalid_json(self):
        self.assert_error_names("{not json", ".mimir.json")

    def test_unknown_top_level_key(self):
        data = self.example()
        data["colour"] = "blue"
        self.assert_error_names(data, "colour")

    def test_wrong_types_name_the_key(self):
        data = self.example()
        data["areas"] = "Garden"
        self.assert_error_names(data, "areas")
        data = self.example()
        data["size_cap_bytes"] = True
        self.assert_error_names(data, "size_cap_bytes")
        data = self.example()
        data["states_by_type"] = {"computer": "stale"}
        self.assert_error_names(data, "states_by_type.computer")

    def test_style_keys(self):
        data = self.example()
        for key in ("key_order", "list_style", "style_skip_names"):
            data.pop(key, None)
        data["kinds"]["plan"].pop("front_required", None)
        cfg = config.from_dict(data)
        self.assertEqual((cfg.key_order, cfg.list_style, cfg.style_skip_names),
                         ((), None, ("*.excalidraw.md",)))
        self.assertFalse(cfg.kinds["plan"].front_required)
        data.update(key_order=["type", "status"], list_style="block",
                    style_skip_names=["*.canvas.md"])
        data["kinds"]["plan"]["front_required"] = True
        cfg = config.from_dict(data)
        self.assertEqual((cfg.key_order, cfg.list_style, cfg.style_skip_names),
                         (("type", "status"), "block", ("*.canvas.md",)))
        self.assertTrue(cfg.kinds["plan"].front_required)

    def test_style_keys_wrong_name_the_key(self):
        data = self.example()
        data["list_style"] = "inline"
        self.assert_error_names(data, "list_style")
        data = self.example()
        data["key_order"] = ["type", "type"]
        self.assert_error_names(data, "key_order")
        data = self.example()
        data["style_skip_names"] = "*.excalidraw.md"
        self.assert_error_names(data, "style_skip_names")
        data = self.example()
        data["kinds"]["plan"]["front_required"] = "yes"
        self.assert_error_names(data, "kinds.plan.front_required")

    def test_kind_fields(self):
        data = self.example()
        data["kinds"]["season"] = {"note_type": "project", "hub": True,
                                     "has_status": True,
                                     "folder": "Seasons"}
        self.write_config(data)
        cfg = config.load(self.vault)
        season = cfg.kinds["season"]
        self.assertEqual(season.note_type, "project")
        self.assertTrue(season.hub)
        self.assertEqual(season.folder, "Seasons")
        self.assertEqual(cfg.kinds["plan"].note_type, "plan")

    def test_kind_errors_name_the_key(self):
        data = self.example()
        data["kinds"]["plan"]["progress"] = "percent"
        self.assert_error_names(data, "kinds.plan.progress")
        data = self.example()
        data["kinds"]["plan"]["colour"] = "blue"
        self.assert_error_names(data, "kinds.plan.colour")
        data = self.example()
        data["kinds"]["plan"]["name"] = "other"
        self.assert_error_names(data, "kinds.plan.name")

    def test_kind_folder_loses_its_outer_slashes(self):
        for folder, expected in (("plans", "plans"), ("plans/", "plans"),
                                 ("/crm/plans//", "crm/plans")):
            with self.subTest(folder=folder):
                data = self.example()
                data["kinds"]["plan"]["folder"] = folder
                self.write_config(data)
                self.assertEqual(
                    config.load(self.vault).kinds["plan"].folder, expected)

    def test_kind_folder_refuses_odd_components(self):
        for folder in ("/", "crm//plans", ".", "./plans", "crm/./plans",
                       "..", "../plans", "plans/.."):
            with self.subTest(folder=folder):
                data = self.example()
                data["kinds"]["plan"]["folder"] = folder
                self.assert_error_names(data, "kinds.plan.folder")

    def test_format_keys_optional(self):
        self.write_config({k: v for k, v in self.example().items()
                           if k not in ("date_keys", "tag_pattern",
                                        "warn_words")})
        cfg = config.load(self.vault)
        self.assertEqual((cfg.date_keys, cfg.tag_pattern, cfg.warn_words),
                         ((), None, ()))
        self.assertIsNone(cfg.kinds["plan-part"].name_pattern)

    def test_format_keys_load(self):
        self.write_config(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
        cfg = config.load(self.vault)
        self.assertIn("updated", cfg.date_keys)
        self.assertIsInstance(cfg.tag_pattern, str)
        self.assertTrue(cfg.warn_words)
        self.assertIsInstance(cfg.kinds["plan"].name_pattern, str)

    def test_format_key_errors_name_the_key(self):
        data = self.example()
        data["date_keys"] = "updated"
        self.assert_error_names(data, "date_keys")
        data = self.example()
        data["tag_pattern"] = "[a-z"
        self.assert_error_names(data, "tag_pattern")
        data = self.example()
        data["warn_words"] = [1]
        self.assert_error_names(data, "warn_words")
        data = self.example()
        data["kinds"]["plan"]["name_pattern"] = "(unclosed"
        self.assert_error_names(data, "kinds.plan.name_pattern")

    def test_frozen(self):
        self.write_config(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
        cfg = config.load(self.vault)
        with self.assertRaises(AttributeError):
            cfg.size_cap_bytes = 1


if __name__ == "__main__":
    unittest.main()
