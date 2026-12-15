#!/usr/bin/env python3
"""Locks PLUGIN_VERSION in _version.py to the version field in plugin.json
so the User-Agent string can't drift from the plugin loader's view of the version.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _version import PLUGIN_VERSION, USER_AGENT
from install_codex import BUNDLED_VERSION, SCRIPT_NAMES


class VersionParityTests(unittest.TestCase):
    def test_update_nudge_carries_the_cutover_date_in_the_0_3_27_release(self):
        self.assertEqual(PLUGIN_VERSION, "0.3.32")

    def test_plugin_version_matches_plugin_json(self):
        plugin_json = Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
        manifest = json.loads(plugin_json.read_text())
        self.assertEqual(PLUGIN_VERSION, manifest["version"])

    def test_plugin_version_matches_marketplace_json(self):
        marketplace_json = Path(__file__).resolve().parent.parent.parent.parent / ".claude-plugin" / "marketplace.json"
        marketplace = json.loads(marketplace_json.read_text())
        entry = next(p for p in marketplace["plugins"] if p["name"] == "aiqrank")
        self.assertEqual(PLUGIN_VERSION, entry["version"])

    def test_plugin_version_matches_codex_plugin_json(self):
        codex_json = Path(__file__).resolve().parent.parent / ".codex-plugin" / "plugin.json"
        manifest = json.loads(codex_json.read_text())
        self.assertEqual(PLUGIN_VERSION, manifest["version"])

    def test_codex_hooks_path_is_pinned_to_keep_user_hook_trust(self):
        codex_json = Path(__file__).resolve().parent.parent / ".codex-plugin" / "plugin.json"
        manifest = json.loads(codex_json.read_text())
        self.assertEqual(
            manifest["hooks"],
            "./hooks/codex-hooks.json",
            "Codex keys hook trust by hooks file path; moving or renaming this "
            "file makes every installed user's AIQ Rank hooks untrusted, and "
            "Codex skips them until each user re-approves. Keep the path.",
        )

    def test_codex_hooks_match_claude_hooks_within_codex_session_end_cap(self):
        """Codex clamps SessionEnd hooks to 3s and warns on every load if a
        plugin asks for more; Claude Code on the web needs the longer budget."""
        plugin_root = Path(__file__).resolve().parent.parent
        codex_manifest = json.loads((plugin_root / ".codex-plugin" / "plugin.json").read_text())
        codex_hooks = json.loads((plugin_root / codex_manifest["hooks"]).read_text())
        claude_hooks = json.loads((plugin_root / "hooks" / "hooks.json").read_text())

        for group in codex_hooks["hooks"]["SessionEnd"]:
            for hook in group["hooks"]:
                self.assertLessEqual(hook["timeout"], 3)
                hook["timeout"] = None
        for group in claude_hooks["hooks"]["SessionEnd"]:
            for hook in group["hooks"]:
                hook["timeout"] = None
        self.assertEqual(codex_hooks, claude_hooks)

    def test_user_agent_well_formed(self):
        self.assertTrue(USER_AGENT.startswith("aiqrank-plugin/"))
        self.assertIn(PLUGIN_VERSION, USER_AGENT)

    def test_codex_installer_version_matches_plugin(self):
        self.assertEqual(PLUGIN_VERSION, BUNDLED_VERSION)

    def test_codex_installer_bundles_pi_scanner_dependency(self):
        self.assertIn("scan_pi.py", SCRIPT_NAMES)

    def test_codex_installer_bundles_agent_runtime_scanner_dependency(self):
        self.assertIn("scan_agent_runtimes.py", SCRIPT_NAMES)

    def test_codex_installer_bundles_the_update_notice_helper(self):
        self.assertIn("check_update.py", SCRIPT_NAMES)

    def test_codex_installer_bundles_the_self_updater(self):
        """Without this, a Codex install could never reach a newer release."""
        self.assertIn("self_update.py", SCRIPT_NAMES)

    def test_codex_prompt_uses_canonical_scan_upload_path(self):
        prompt = (Path(__file__).resolve().parent.parent / "codex_prompts" / "aiqrank.md").read_text()
        self.assertIn("upload_metrics.py --scan", prompt)
        self.assertNotIn("scan_codex.py --days", prompt)

    def test_installed_agent_instructions_disclose_pi_scan_scope(self):
        plugin_root = Path(__file__).resolve().parent.parent
        instructions = [
            (plugin_root / "codex_prompts" / "aiqrank.md").read_text(),
            (plugin_root / "skills" / "aiqrank" / "SKILL.md").read_text(),
        ]

        for content in instructions:
            self.assertIn("Hermes, OpenClaw, and NanoClaw when present", content)
            self.assertIn("only aggregate metrics", content)

    def test_codex_instructions_explain_how_to_refresh_the_plugin(self):
        plugin_root = Path(__file__).resolve().parent.parent
        instructions = [
            (plugin_root / "codex_prompts" / "aiqrank.md").read_text(),
            (plugin_root / "skills" / "aiqrank" / "SKILL.md").read_text(),
        ]

        for content in instructions:
            self.assertIn("$aiqrank:aiqrank", content)
            self.assertIn("$aiqrank:aiqrank", content)
            self.assertIn("self_update.py", content)


if __name__ == "__main__":
    unittest.main()
