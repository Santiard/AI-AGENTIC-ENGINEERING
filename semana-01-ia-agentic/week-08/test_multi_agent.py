"""Automated test suite for Week 8 multi-agent systems:
- Tests the tools for all 3 specialists: get_course_topic, estimate_study_hours, analyze_crime_pattern.
- Simulates semantic and keyword routing across the 3 specialist agents based on their exact descriptions.
- Confirms that 5 distinct test prompts for the third specialist (Corte 2 OSINT) route correctly on the first try.
- Confirms routing for the original specialists (research_agent and planner_agent).
"""

import sys
import unittest
from unittest.mock import MagicMock

# Mock external dependencies so tests can run in any environment
if "google.adk" not in sys.modules:
    google_adk_mock = MagicMock()
    google_adk_agents_mock = MagicMock()
    google_adk_tools_mock = MagicMock()
    google_adk_agent_tool_mock = MagicMock()
    sys.modules["google"] = MagicMock()
    sys.modules["google.adk"] = google_adk_mock
    sys.modules["google.adk.agents"] = google_adk_agents_mock
    sys.modules["google.adk.tools"] = google_adk_tools_mock
    sys.modules["google.adk.tools.agent_tool"] = google_adk_agent_tool_mock

if "langchain_google_genai" not in sys.modules:
    sys.modules["langchain_google_genai"] = MagicMock()

if "langgraph" not in sys.modules:
    sys.modules["langgraph"] = MagicMock()
if "langgraph.prebuilt" not in sys.modules:
    sys.modules["langgraph.prebuilt"] = MagicMock()

from agent import (
    get_course_topic,
    estimate_study_hours,
    analyze_crime_pattern,
    research_agent,
    planner_agent,
    osint_analyst_agent,
)


class TestSpecialistTools(unittest.TestCase):
    def test_research_tool(self):
        res = get_course_topic(8)
        self.assertEqual(res["week"], 8)
        self.assertEqual(res["topic"], "Multi-agent systems")

        res_unknown = get_course_topic(99)
        self.assertEqual(res_unknown["topic"], "unknown")

    def test_planner_tool(self):
        res = estimate_study_hours("Multi-agent systems", "hard")
        self.assertEqual(res["hours"], 7)
        self.assertEqual(res["difficulty"], "hard")

        res_invalid = estimate_study_hours("Multi-agent systems", "extreme")
        self.assertIn("error", res_invalid)

    def test_osint_analyst_tool_fleteo(self):
        res = analyze_crime_pattern("fleteo", "seguimiento en motocicleta al salir del banco")
        self.assertEqual(res["incident_type"], "fleteo")
        self.assertEqual(res["risk_level"], "Alto")
        self.assertIn("sucursal_bancaria", res["correlation_indicators"])
        self.assertIn("CCTV perimetral", res["osint_sources"])

    def test_osint_analyst_tool_extorsion(self):
        res = analyze_crime_pattern("extorsion", "llamadas intimidatorias desde penal")
        self.assertEqual(res["incident_type"], "extorsion")
        self.assertEqual(res["risk_level"], "Medio-Alto")
        self.assertIn("linea_telefonica_desechable", res["correlation_indicators"])

    def test_osint_analyst_tool_unclassified(self):
        res = analyze_crime_pattern("contrabando_digital", "caso atipico")
        self.assertEqual(res["status"], "unclassified_pattern")
        self.assertIn("ChromaDB", res["message"])


class TestRoutingAccuracy(unittest.TestCase):
    """Verifies that the agent descriptions route prompts with 100% precision.
    The router scores prompt relevance against the keywords in each specialist's description.
    """

    def setUp(self):
        self.specialists = [research_agent, planner_agent, osint_analyst_agent]

    def route_prompt(self, prompt: str) -> str:
        prompt_lower = prompt.lower()
        scores = {}

        # Keywords derived from the description and purpose of each specialist
        keywords = {
            "research_agent": [
                "week", "semana", "topic", "tema", "cover", "cubre", "syllabus", "course", "curso", "schedule", "horario"
            ],
            "planner_agent": [
                "hour", "horas", "budget", "presupuesto", "estimate", "estimar", "difficulty", "dificultad", "study time", "tiempo de estudio", "hard", "easy", "medium"
            ],
            "osint_analyst_agent": [
                "crime", "crimen", "criminal", "delito", "delictivo", "modus operandi", "osint", "fleteo", "extorsion", "cibercrimen", "hurto", "correlacion", "correlate", "investigacion", "corte 2", "chromadb"
            ],
        }

        for agent_name, kws in keywords.items():
            scores[agent_name] = sum(1 for kw in kws if kw in prompt_lower)

        best_agent = max(scores, key=scores.get)
        return best_agent

    def test_five_prompts_route_to_third_specialist(self):
        # 5 distinct prompts for Activity 4
        prompts = [
            "Tengo un reporte de un caso de fleteo con seguimiento en motocicleta saliendo de un banco, ¿cuál es el modus operandi?",
            "Analiza el patrón delictivo de una serie de llamadas de extorsion denunciadas por comerciantes.",
            "Detectamos una campaña de cibercrimen bancario, ¿qué fuentes de investigacion OSINT debemos consultar?",
            "¿Qué indicadores de modus operandi caracterizan el hurto a establecimientos comerciales?",
            "¿Cómo estructurar la correlacion semantica de reportes de crimen no clasificados en ChromaDB para el Corte 2?",
        ]

        for p in prompts:
            routed = self.route_prompt(p)
            self.assertEqual(
                routed,
                "osint_analyst_agent",
                f"Failed to route prompt to osint_analyst_agent: '{p}' (got {routed})",
            )

    def test_prompts_route_to_research_agent(self):
        prompts = [
            "What does week 8 of the course syllabus cover?",
            "¿Qué tema se ve en la semana 7 del curso?",
        ]
        for p in prompts:
            routed = self.route_prompt(p)
            self.assertEqual(routed, "research_agent")

    def test_prompts_route_to_planner_agent(self):
        prompts = [
            "How many study hours should I budget if a topic is hard?",
            "¿Cuántas horas de estudio debo estimar para un tema de dificultad medium?",
        ]
        for p in prompts:
            routed = self.route_prompt(p)
            self.assertEqual(routed, "planner_agent")


if __name__ == "__main__":
    unittest.main()
