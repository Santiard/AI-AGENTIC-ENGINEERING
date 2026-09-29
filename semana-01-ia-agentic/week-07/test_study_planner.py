"""Automated verification tests for Week 7 activities:
- Tests ADK tool implementations (set_preferred_pace, log_study_session, get_study_summary, reset_session_log)
- Tests LangChain stand-in tool implementations and scoped dictionary analog
- Verifies state scope isolation: reset_session_log MUST NOT clear user:preferred_pace or app counter.
"""

import sys
import unittest
from unittest.mock import MagicMock
from dataclasses import dataclass, field
from typing import Dict, Any

# Mock external packages if not installed in the environment so tests can run offline
if "google.adk" not in sys.modules:
    google_adk_mock = MagicMock()
    google_adk_agents_mock = MagicMock()
    google_adk_tools_mock = MagicMock()
    google_adk_tool_context_mock = MagicMock()

    class DummyToolContext:
        state: Dict[str, Any]

    google_adk_tool_context_mock.ToolContext = DummyToolContext
    sys.modules["google"] = MagicMock()
    sys.modules["google.adk"] = google_adk_mock
    sys.modules["google.adk.agents"] = google_adk_agents_mock
    sys.modules["google.adk.tools"] = google_adk_tools_mock
    sys.modules["google.adk.tools.tool_context"] = google_adk_tool_context_mock

if "langchain_google_genai" not in sys.modules:
    sys.modules["langchain_google_genai"] = MagicMock()

if "langgraph" not in sys.modules:
    sys.modules["langgraph"] = MagicMock()
if "langgraph.prebuilt" not in sys.modules:
    sys.modules["langgraph.prebuilt"] = MagicMock()


# Mock ToolContext to test ADK tool functions in isolation
@dataclass
class MockToolContext:
    state: Dict[str, Any] = field(default_factory=dict)


class TestADKStudyPlannerTools(unittest.TestCase):
    def setUp(self):
        from agent import set_preferred_pace, log_study_session, get_study_summary, reset_session_log
        self.set_preferred_pace = set_preferred_pace
        self.log_study_session = log_study_session
        self.get_study_summary = get_study_summary
        self.reset_session_log = reset_session_log
        self.context = MockToolContext()

    def test_set_preferred_pace_valid(self):
        result = self.set_preferred_pace("intense", self.context)
        self.assertEqual(result, {"preferred_pace": "intense"})
        self.assertEqual(self.context.state["user:preferred_pace"], "intense")

    def test_set_preferred_pace_invalid(self):
        result = self.set_preferred_pace("hyperactive", self.context)
        self.assertIn("error", result)
        self.assertNotIn("user:preferred_pace", self.context.state)

    def test_log_study_session_and_app_counter(self):
        # First session
        res1 = self.log_study_session("RAG Architecture", 2.5, self.context)
        self.assertTrue(res1["logged"])
        self.assertEqual(res1["sessions_this_conversation"], 1)
        self.assertEqual(self.context.state["app:total_sessions_logged_all_users"], 1)

        # Second session
        res2 = self.log_study_session("LangGraph Basics", 1.5, self.context)
        self.assertEqual(res2["sessions_this_conversation"], 2)
        self.assertEqual(self.context.state["app:total_sessions_logged_all_users"], 2)

    def test_get_study_summary(self):
        self.set_preferred_pace("relaxed", self.context)
        self.log_study_session("Transformers", 3.0, self.context)
        self.log_study_session("Agents", 2.0, self.context)

        summary = self.get_study_summary(self.context)
        self.assertEqual(summary["preferred_pace"], "relaxed")
        self.assertEqual(summary["sessions_this_conversation"], 2)
        self.assertEqual(summary["total_hours_this_conversation"], 5.0)
        self.assertEqual(summary["total_sessions_logged_all_users"], 2)

    def test_reset_session_log_preserves_user_and_app_scope(self):
        # Setup: set user preference, log a session (which increments app counter)
        self.set_preferred_pace("normal", self.context)
        self.log_study_session("ADK State Scopes", 1.0, self.context)

        # Pre-condition check
        self.assertEqual(len(self.context.state["session_log"]), 1)
        self.assertEqual(self.context.state["user:preferred_pace"], "normal")
        self.assertEqual(self.context.state["app:total_sessions_logged_all_users"], 1)

        # Action: reset session log
        reset_res = self.reset_session_log(self.context)
        self.assertTrue(reset_res["reset"])
        self.assertEqual(reset_res["sessions_remaining"], 0)

        # Post-condition check:
        # 1. session_log MUST be cleared
        self.assertEqual(self.context.state["session_log"], [])

        # 2. user:preferred_pace MUST NOT be cleared or modified
        self.assertEqual(self.context.state["user:preferred_pace"], "normal")

        # 3. app:total_sessions_logged_all_users MUST NOT be cleared or modified
        self.assertEqual(self.context.state["app:total_sessions_logged_all_users"], 1)

        # 4. get_study_summary reflects cleared session log while preserving user and app state
        summary = self.get_study_summary(self.context)
        self.assertEqual(summary["preferred_pace"], "normal")
        self.assertEqual(summary["sessions_this_conversation"], 0)
        self.assertEqual(summary["total_hours_this_conversation"], 0)
        self.assertEqual(summary["total_sessions_logged_all_users"], 1)


class TestLangChainAnalogTools(unittest.TestCase):
    def setUp(self):
        import app
        self.app = app
        # Reset state dictionaries before each test
        self.app.user_state.clear()
        self.app.app_state["total_sessions_logged_all_users"] = 0
        self.app.session_state["session_log"] = []

    def test_langchain_analog_workflow_and_isolation(self):
        # 1. Set user pace
        self.app.set_preferred_pace("intense")
        self.assertEqual(self.app.user_state["preferred_pace"], "intense")

        # 2. Log sessions
        self.app.log_study_session("Context Windows", 2.0)
        self.app.log_study_session("Prompt Chaining", 3.0)

        self.assertEqual(len(self.app.session_state["session_log"]), 2)
        self.assertEqual(self.app.app_state["total_sessions_logged_all_users"], 2)

        summary = self.app.get_study_summary()
        self.assertEqual(summary["preferred_pace"], "intense")
        self.assertEqual(summary["sessions_this_conversation"], 2)
        self.assertEqual(summary["total_hours_this_conversation"], 5.0)
        self.assertEqual(summary["total_sessions_logged_all_users"], 2)

        # 3. Reset session log
        res = self.app.reset_session_log()
        self.assertTrue(res["reset"])
        self.assertEqual(self.app.session_state["session_log"], [])

        # 4. Verify user and app scopes remain intact
        self.assertEqual(self.app.user_state["preferred_pace"], "intense")
        self.assertEqual(self.app.app_state["total_sessions_logged_all_users"], 2)


if __name__ == "__main__":
    unittest.main()
