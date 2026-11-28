#!/usr/bin/env python3
"""Runs omarchy-link's own PC test-suite against the launcher's real LinkServer (JVM harness) instead of
its Python mock TV. Read-only use of /workspace/omarchy-link: mock_tv is swapped in sys.modules.

    ./gradlew compileDebugUnitTestJavaWithJavac && python3 tools/link-e2e/run_pc_suite.py [-k pattern]
"""
import os
import sys
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINK = Path(os.environ.get("OMARCHY_LINK") or (HERE.parents[2] / "pc-plugin/omarchy-link"))   # the plugin in this repo
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(LINK / "tests"))
sys.path.insert(0, str(LINK / "lib"))
import javatv  # noqa: E402

shim = types.ModuleType("mock_tv")
shim.MockTV = javatv.JavaTV
sys.modules["mock_tv"] = shim
os.chdir(LINK / "tests")
names = sys.argv[1:] or ["test_e2e", "test_assistant.AssistantOverLink", "test_ai", "test_mirror.Mirror.test_tv_gets_the_same_numbers",
                          "test_mirror.Mirror.test_tv_switches_sources",
                          # Send to TV over the Link channel (PROTOCOL.md Cast) against the real LinkServer
                          "test_cast.CastE2E.test_cast_falls_back_to_link", "test_cast.CastE2E.test_link_kinds_and_upload",
                          "test_cast.CastE2E.test_link_serves_big_file_only_with_consent", "test_cast.CastE2E.test_screen_experimental",
                          "test_cast.CastE2E.test_old_launcher_and_clipboard",
                          # Agent monitor (PROTOCOL.md §6 Agents) + prompt push
                          "test_agents.OverLink"]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
# Answered by the launcher's OmarchyLink, not by LinkServer: FakeHost has no agent-alert switch or level filter.
# Covered on the TV side by AgentAlertMinTest.
SKIP = {"test_notify_for_agent_hooks": "agent alerts and their level filter live in OmarchyLink (AgentAlertMinTest)",
        "test_app_tokens_ask_page_and_logs": "after the token routes (which pass here) it needs agent alerts and the "
                                             "question dialog, both in OmarchyLink; run it against the mock TV"}


def _skip(s):
    for t in list(s):
        if isinstance(t, unittest.TestSuite):
            _skip(t)
        elif t.id().rsplit(".", 1)[-1] in SKIP:
            setattr(t, t._testMethodName, unittest.skip(SKIP[t.id().rsplit(".", 1)[-1]])(getattr(t, t._testMethodName)))


_skip(suite)
r = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if r.wasSuccessful() else 1)
