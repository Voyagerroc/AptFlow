import json
import tempfile
import unittest
from pathlib import Path

from aptflow import load_bundle


class StoryboardBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "bundle.json"
        self.evidence = [{"id": "source", "url": "https://example.com"}]
        self.scene = {"title": "Demo", "body": "Evidence", "seconds": 1, "evidence_ids": ["source"]}

    def load(self, scenes):
        bundle = {"evidence": self.evidence, "scenes": scenes}
        self.path.write_text(json.dumps(bundle), encoding="utf-8")
        return load_bundle(self.path)

    def test_scene_count_outside_bounds(self):
        for count in (0, 13):
            with self.subTest(count=count), self.assertRaisesRegex(
                ValueError, "Provide between 1 and 12 scenes"
            ):
                self.load([self.scene] * count)

    def test_scene_count_bounds_are_accepted(self):
        for count in (1, 12):
            with self.subTest(count=count):
                scenes = [self.scene] * count
                self.assertEqual(self.load(scenes)["scenes"], scenes)

    def test_title_and_body_length_limits(self):
        for field, limit in (("title", 48), ("body", 200)):
            with self.subTest(field=field):
                valid = {**self.scene, field: "x" * limit}
                self.assertEqual(self.load([valid])["scenes"], [valid])
                with self.assertRaisesRegex(ValueError, f"Invalid scene {field}"):
                    self.load([{**valid, field: "x" * (limit + 1)}])

    def test_duplicate_evidence_ids_are_rejected(self):
        self.evidence.append({"id": "source", "url": "https://example.com/another"})
        with self.assertRaisesRegex(ValueError, "Evidence IDs must be unique"):
            self.load([self.scene])

    def test_boolean_seconds_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Scene seconds must be an integer"):
            self.load([{**self.scene, "seconds": True}])

    def test_total_duration_limit(self):
        scenes = [{**self.scene, "seconds": 15}] * 8
        self.assertEqual(self.load(scenes)["scenes"], scenes)
        with self.assertRaisesRegex(ValueError, "Maximum demo duration is 120 seconds"):
            self.load([*scenes, self.scene])
