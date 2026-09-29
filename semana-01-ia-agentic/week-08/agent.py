"""Week 8 — orchestrator + specialists using ADK's sub_agents (handoff).

Control transfers completely to the child specialist agent based on intent routing.
Specialists:
1. research_agent: Course topics and syllabus lookup.
2. planner_agent: Study time and hour budgeting.
3. osint_analyst_agent: Criminal incident pattern analysis and OSINT correlation (Corte 2 project).

Run with `adk web` from the `week-08/` or `adk/` directory.
"""

from google.adk.agents import Agent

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


# Specialist 1: Course Research
research_agent = Agent(
    model="gemini-flash-latest",
    name="research_agent",
    description="Looks up which topic is covered in a given week of the AI Agentic Engineering course syllabus.",
    instruction="Answer schedule and topic questions using get_course_topic. Be brief and factual.",
    tools=[get_course_topic],
)

# Specialist 2: Study Planner
planner_agent = Agent(
    model="gemini-flash-latest",
    name="planner_agent",
    description="Estimates how many study hours a student should budget for a topic at a given difficulty level.",
    instruction="Answer study-time and budgeting questions using estimate_study_hours. Be brief and factual.",
    tools=[estimate_study_hours],
)

# Specialist 3: Corte 2 OSINT Criminal Analyst
osint_analyst_agent = Agent(
    model="gemini-flash-latest",
    name="osint_analyst_agent",
    description=(
        "Analyzes criminal incident narratives, identifies modus operandi patterns, correlates crime reports, "
        "and suggests OSINT investigation vectors for the Corte 2 criminal analysis project."
    ),
    instruction=(
        "You are an OSINT criminal analysis specialist for the Corte 2 project. "
        "Use analyze_crime_pattern to evaluate criminal incidents, modus operandi, risk levels, and "
        "correlate indicators across crime reports. Be concise, analytical, and structured in your findings."
    ),
    tools=[analyze_crime_pattern],
)

# Coordinator using sub_agents handoff pattern
root_agent = Agent(
    model="gemini-flash-latest",
    name="orchestrator_subagents_agent",
    description="Coordinator that delegates to specialist agents via sub_agents handoff based on user intent.",
    instruction=(
        "You route incoming user requests to one of three specialist agents via sub_agents handoff: "
        "- For course schedule, weekly topics, and syllabus questions, route to research_agent. "
        "- For study time budgeting, hour estimates, and topic difficulty questions, route to planner_agent. "
        "- For criminal incident analysis, modus operandi, and OSINT correlation questions for the Corte 2 project, route to osint_analyst_agent. "
        "Transfer control directly to the chosen specialist; do not answer specialized domain questions yourself."
    ),
    sub_agents=[research_agent, planner_agent, osint_analyst_agent],
)
