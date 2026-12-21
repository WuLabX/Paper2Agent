"""Ensure the skill can be installed by copying just one directory."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
ROOT = SKILLS / "amp2agent"


class SkillPackage(unittest.TestCase):
    def test_single_entry_point(self):
        self.assertEqual([p for p in SKILLS.iterdir() if p.is_dir()], [ROOT])
        self.assertEqual(list(ROOT.rglob("SKILL.md")), [ROOT / "SKILL.md"])
        self.assertEqual(list(ROOT.rglob("openai.yaml")), [ROOT / "agents/openai.yaml"])
        self.assertIn("name: amp2agent\n", (ROOT / "SKILL.md").read_text())

    def test_local_links_stay_in_package(self):
        for page in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                if "://" in link or link.startswith("#"):
                    continue
                with self.subTest(page=page.relative_to(ROOT), link=link):
                    target = (page.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.is_file())

    def test_notebook_manifest_is_reusable(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "example.ipynb"
            output = Path(temp) / "images"
            data = {"image/svg+xml": "<svg/>"}
            source.write_text(
                json.dumps(
                    {
                        "cells": [
                            {
                                "cell_type": "code",
                                "outputs": [
                                    {"output_type": "display_data", "data": data}
                                ],
                            }
                        ]
                    }
                )
            )
            for _ in range(2):
                subprocess.run(
                    [
                        sys.executable,
                        ROOT / "mcp/scripts/extract_notebook_images.py",
                        source,
                        output,
                    ],
                    check=True,
                    capture_output=True,
                )
                manifest = json.loads((output / "image-manifest.json").read_text())
                self.assertEqual(
                    manifest["generator"], "amp2agent.extract_notebook_images"
                )
                self.assertEqual((output / "figure_1.svg").read_text(), "<svg/>")


if __name__ == "__main__":
    unittest.main()
