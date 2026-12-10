import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpilot.system.ui.spinner import _rs3_selected


class TestRS3StartupSelection(unittest.TestCase):
  def test_only_the_selected_rs3_gets_the_badge(self):
    with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {"PARAMS_ROOT": root, "OPENPILOT_PREFIX": "test"}):
      params = Path(root) / "test"
      params.mkdir()
      (params / "CarParamsPersistent").write_bytes(b"AUDI_A3_MK4")
      bundle = params / "CarPlatformBundle"
      self.assertFalse(_rs3_selected())

      for name, platform, expected in (
        ("Audi RS3 2026", "AUDI_A3_MK4", True),
        ("Volkswagen MQBevo Gen 2 2026", "AUDI_A3_MK4", False),
        ("Audi RS3 2025", "AUDI_A3_MK4", False),
        ("Audi RS3 2026", "MOCK", False),
      ):
        with self.subTest(name=name, platform=platform):
          bundle.write_text(json.dumps({"name": name, "platform": platform}), encoding="utf-8")
          self.assertEqual(_rs3_selected(), expected)

      for data in (b"{}", b"null", b"[]", b"{", b"\xff"):
        with self.subTest(data=data):
          bundle.write_bytes(data)
          self.assertFalse(_rs3_selected())
      bundle.unlink()
      self.assertFalse(_rs3_selected())
