"""Week 8 — orchestrator + specialists in LangChain, mirroring ADK's AgentTool pattern.

Each specialist is its own create_react_agent; we wrap each one as a plain callable tool for the
coordinator, so calling a specialist is isolated (it runs, returns a string, the coordinator stays
in control) — the LangChain analog of ADK's AgentTool. A true sub_agents-style handoff needs an
explicit graph with conditional routing, which is Week 9's job (LangGraph I).

Third specialist added: ask_osint_analyst_agent (for the Corte 2 OSINT project).

Run with: python app.py
"""

import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

COURSE_TOPICS = {
    6: "Agent fundamentals", 7: "Google ADK", 8: "Multi-agent systems",
    9: "LangGraph I", 10: "LangGraph II + advanced RAG",
}
STUDY_HOURS_TABLE = {"easy": 2, "medium": 4, "hard": 7}

CRIME_PATTERNS = {
    "fleteo": {
        "modus_operandi": "Marcaje previo en entidad bancaria y seguimiento en motocicleta con arma de fuego",
        "primary_target": "Retiros de dinero en efectivo en sucursales financieras",
        "risk_level": "Alto",
        "correlation_indicators": ["sucursal_bancaria", "motocicleta", "parrillero_armado", "seguimiento_vehicular"],
        "osint_sources": ["CCTV perimetral", "registros de placas vehiculares", "reportes de incidentes similares"],
    },
    "extorsion": {
        "modus_operandi": "Llamadas intimidatorias desde centros penitenciarios suplantando grupos armados",
        "primary_target": "Comerciantes locales y contratistas",
        "risk_level": "Medio-Alto",
        "correlation_indicators": ["linea_telefonica_desechable", "suplantacion_grupo_ilegal", "exigencia_consignacion"],
        "osint_sources": ["Geolocalizacion de antenas BTS", "cuentas bancarias receptoras", "bases de números denunciados"],
    },
    "cibercrimen": {
        "modus_operandi": "Campañas dirigidas de spear-phishing bancario y secuestro de sesiones WhatsApp",
        "primary_target": "Usuarios de banca digital y pequeñas empresas",
        "risk_level": "Medio",
        "correlation_indicators": ["dominio_typosquatting", "mensajeria_sms_falsa", "transferencia_cripto"],
        "osint_sources": ["Registros WHOIS", "certificados SSL", "hashes de malware en VirusTotal"],
    },
    "hurto_comercio": {
        "modus_operandi": "Atraco coordinado a establecimientos comerciales con distracción previa y escape rápido",
        "primary_target": "Tiendas de retail y tecnología en horarios de cierre",
        "risk_level": "Medio",
        "correlation_indicators": ["vehiculo_escape_placas_falsas", "horario_cierre", "grupo_3_personas"],
        "osint_sources": ["Cámaras de vigilancia vecinales", "redes sociales comunitarias"],
    },
}


def get_course_topic(week: int) -> dict:
    """Look up which topic is covered in a given week of the AI Agentic Engineering course."""
    return {"week": week, "topic": COURSE_TOPICS.get(week, "unknown")}


def estimate_study_hours(topic: str, difficulty: str) -> dict:
    """Estimate independent study hours for a topic given a difficulty: 'easy', 'medium', or 'hard'."""
    hours = STUDY_HOURS_TABLE.get(difficulty.lower().strip())
    if hours is None:
        return {"error": f"Unknown difficulty '{difficulty}'. Use easy, medium, or hard."}
    return {"topic": topic, "difficulty": difficulty, "hours": hours}


def analyze_crime_pattern(incident_type: str, modus_operandi: str) -> dict:
    """Analyze a criminal incident pattern, match modus operandi against historical crime records,
    and suggest OSINT investigation vectors for the Corte 2 project."""
    key = incident_type.lower().strip()
    pattern = CRIME_PATTERNS.get(key)
    if not pattern:
        for k, v in CRIME_PATTERNS.items():
            if k in key or key in k:
                pattern = v
                key = k
                break
    if not pattern:
        return {
            "incident_type": incident_type,
            "status": "unclassified_pattern",
            "message": f"No direct predefined pattern for '{incident_type}'. Recommended action: run semantic vector search across ChromaDB incident records.",
            "recommended_workflow": "Generate dense embeddings of narrative and execute cosine similarity query in vector store.",
        }
    return {
        "incident_type": key,
        "matched_modus_operandi": pattern["modus_operandi"],
        "risk_level": pattern["risk_level"],
        "correlation_indicators": pattern["correlation_indicators"],
        "osint_sources": pattern["osint_sources"],
        "query_notes": f"Analyzed modus operandi '{modus_operandi}' against historical incident index.",
    }


def build_agent():
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest")

    research_agent = create_react_agent(
        model=llm, tools=[get_course_topic],
        prompt="Answer schedule/topic questions using get_course_topic. Be brief.",
    )
    planner_agent = create_react_agent(
        model=llm, tools=[estimate_study_hours],
        prompt="Answer study-time questions using estimate_study_hours. Be brief.",
    )
    osint_analyst_agent = create_react_agent(
        model=llm, tools=[analyze_crime_pattern],
        prompt=(
            "Answer criminal incident analysis, modus operandi, and OSINT questions using analyze_crime_pattern. "
            "Be brief and structured."
        ),
    )

    def ask_research_agent(question: str) -> str:
        """Ask the research specialist about the course schedule (e.g. what a given week covers)."""
        result = research_agent.invoke({"messages": [{"role": "user", "content": question}]})
        return result["messages"][-1].content

    def ask_planner_agent(question: str) -> str:
        """Ask the planner specialist for a study-time estimate for a topic and difficulty."""
        result = planner_agent.invoke({"messages": [{"role": "user", "content": question}]})
        return result["messages"][-1].content

    def ask_osint_analyst_agent(question: str) -> str:
        """Ask the OSINT specialist to evaluate crime reports, modus operandi patterns, and investigation vectors."""
        result = osint_analyst_agent.invoke({"messages": [{"role": "user", "content": question}]})
        return result["messages"][-1].content

    return create_react_agent(
        model=llm,
        tools=[ask_research_agent, ask_planner_agent, ask_osint_analyst_agent],
        prompt=(
            "Use ask_research_agent for what-does-week-N-cover questions, ask_planner_agent for "
            "study-time estimates, and ask_osint_analyst_agent for criminal incident analysis, "
            "modus operandi, and OSINT correlation questions. When a question needs multiple specialists, "
            "call all relevant tools and combine the results yourself into one final answer."
        ),
    )


def main():
    if not os.environ.get("GOOGLE_API_KEY"):
        raise SystemExit("Set GOOGLE_API_KEY before running (export GOOGLE_API_KEY=...)")

    agent = build_agent()
    print("Orchestrator (LangChain, AgentTool-style). Type a question, or 'quit' to exit.\n")
    while True:
        user_input = input("you> ").strip()
        if user_input.lower() in {"quit", "exit"}:
            break
        result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
        print("agent>", result["messages"][-1].content, "\n")


if __name__ == "__main__":
    main()
