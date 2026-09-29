# Week 8 — Multi-Agent Systems: Orchestrators, Specialists & Delegation Patterns

Este repositorio contiene la solución completa de las actividades de la **Semana 8: Multi-Agent Systems** del curso *AI Agentic Engineering*.

---

## Índice
1. [Activity 2 · Live Coding: Comparación de Trazas entre las Tres Variantes](#activity-2--live-coding-comparación-de-trazas-entre-las-tres-variantes)
2. [Activity 3 · Group Workshop: Diseño del Equipo Multi-Agente (Proyecto Corte 2)](#activity-3--group-workshop-diseño-del-equipo-multi-agente-proyecto-corte-2)
   - [Roles de Especialistas y Justificación de Delegación](#roles-de-especialistas-y-justificación-de-delegación)
   - [Diagrama de Arquitectura del Equipo](#diagrama-de-arquitectura-del-equipo)
   - [Análisis de Descripciones Mal Delimitadas (Peer Trade)](#análisis-de-descripciones-mal-delimitadas-peer-trade)
3. [Activity 4 · Individual Lab: Tercer Especialista (`osint_analyst_agent`)](#activity-4--individual-lab-tercer-especialista-osint_analyst_agent)
   - [Descripción y Dominio Seleccionado](#descripción-y-dominio-seleccionado)
   - [5 Prompts de Prueba y Validación de Enrutamiento](#5-prompts-de-prueba-y-validación-de-enrutamiento)
   - [Herramienta del Especialista: `analyze_crime_pattern`](#herramienta-del-especialista-analyze_crime_pattern)
4. [Activity 5 · Peer Code Review Checklist](#activity-5--peer-code-review-checklist)
5. [Estructura del Proyecto y Ejecución](#estructura-del-proyecto-y-ejecución)
   - [Pruebas Automatizadas (`test_multi_agent.py`)](#pruebas-automatizadas-test_multi_agentpy)

---

## Activity 2 · Live Coding: Comparación de Trazas entre las Tres Variantes

Se ejecutaron las tres arquitecturas frente al mismo prompt de prueba:  
> *"What does week 8 cover, and how many study hours should I budget if it's hard?"*

### 1. `adk/orchestrator_subagents_agent/` (Patrón `sub_agents` Handoff)
* **Comportamiento en la traza:** El orquestador raíz recibe la solicitud del usuario, consulta los campos `description` de sus especialistas registrados en `sub_agents`, y transfiere el **control total** (*handoff*) a uno de los agentes hijos.
* **Propietario de la respuesta:** El agente especialista que recibió el control es quien interactúa directamente con el usuario y emite la respuesta final.
* **Limitación observada en preguntas compuestas:** Si el prompt requiere información combinada de dos especialistas (ej. tema de la semana + cálculo de horas), un handoff simple delega en un solo especialista (o requiere un flujo de retorno explícito), impidiendo que el orquestador sintetice ambas fuentes en un único turno.

### 2. `adk/orchestrator_agenttool_agent/` (Patrón `AgentTool` Call-and-Return)
* **Comportamiento en la traza:** El orquestador raíz **nunca cede el control**. Cada especialista (`research_agent`, `planner_agent`, `osint_analyst_agent`) está envuelto en un objeto `AgentTool` y expuesto como una herramienta invocable.
* **Propietario de la respuesta:** El orquestador invoca `research_agent` como herramienta, recibe un string estructurado, luego invoca `planner_agent` como herramienta, recibe el segundo string, y finalmente el orquestador redacta y sintetiza una respuesta unificada para el usuario.
* **Ventaja:** Ideal para consultas compuestas multitarea y agregación de respuestas.

### 3. `langchain/app.py` (Análogo en LangChain con Especialistas como Herramientas)
* **Comportamiento en la traza:** Cada especialista se instancia mediante `create_react_agent` y se encapsula dentro de una función callable (`ask_research_agent`, `ask_planner_agent`, `ask_osint_analyst_agent`).
* **Equivalencia:** Representa fielmente el patrón `AgentTool` de ADK en el ecosistema LangChain antes de introducir los grafos con enrutamiento condicional de LangGraph (Semana 9).

### Matriz Comparativa de Mecanismos de Coordinación

| Dimensión | `sub_agents` (Handoff) | `AgentTool` (Call-and-Return) | `SequentialAgent` / `ParallelAgent` |
| :--- | :--- | :--- | :--- |
| **Control del flujo** | Se transfiere totalmente al hijo. | Permanece en el coordinador padre. | Fijo / determinista en código. |
| **¿Quién responde al usuario?** | El especialista hijo. | El coordinador (sintetiza). | El último agente o agregador. |
| **Llamadas LLM de enrutamiento** | 1 llamada para decidir el handoff. | Múltiples llamadas (función tool-calling). | 0 llamadas (flujo determinista). |
| **Caso de uso ideal** | Cambio de contexto a un bot experto (ej. soporte a facturación). | Consultas compuestas que requieren combinar datos de múltiples expertos. | Pipelines de procesamiento de datos por etapas fijas. |

---

## Activity 3 · Group Workshop: Diseño del Equipo Multi-Agente (Proyecto Corte 2)

**Proyecto Seleccionado:** *Asistente OSINT de Análisis Semántico y Correlación de Casos Criminales* (definido en `PROPOSAL.md`).  
**Problema:** Procesar narrativas delictivas no estructuradas, identificar patrones operativos (*modus operandi*), enriquecer con fuentes OSINT y correlacionar semánticamente casos históricos en ChromaDB.

### Roles de Especialistas y Justificación de Delegación

1. **`ingestion_normalizer_agent` (Ingesta y Normalización Estructurada)**
   * **Descripción para Enrutamiento:** *"Parses, sanitizes, and extracts structured entities (modus operandi, date, location, weapons, vehicle plates) from unstructured crime narratives and incident reports."*
   * **Mecanismo:** **`SequentialAgent` (Paso 1 determinista)**
   * **Justificación:** Todo reporte crudo debe ser limpiado y validado en un formato estructurado antes de cualquier otra etapa; no se requiere decisión dinámica por LLM.

2. **`semantic_matcher_agent` (Búsqueda Vectorial y Similitud en ChromaDB)**
   * **Descripción para Enrutamiento:** *"Executes dense embedding similarity queries in ChromaDB to retrieve historically correlated criminal cases matching narrative modus operandi."*
   * **Mecanismo:** **`AgentTool`**
   * **Justificación:** El coordinador necesita recibir la lista de casos similares como datos de retorno para compararlos y sintetizarlos con el contexto actual.

3. **`osint_enrichment_agent` (Inteligencia de Fuentes Abiertas OSINT)**
   * **Descripción para Enrutamiento:** *"Queries public intelligence feeds, geographic risk indices, and telecom antenna registries to cross-reference entities from the crime report."*
   * **Mecanismo:** **`ParallelAgent` (ejecutado concurrentemente con `semantic_matcher_agent`)**
   * **Justificación:** La búsqueda en bases de datos OSINT públicas y la búsqueda vectorial interna son operaciones de lectura independientes que se ejecutan de forma concurrente para minimizar la latencia.

4. **`forensic_reporter_agent` (Interrogatorio Pericial y Generación de Dossier)**
   * **Descripción para Enrutamiento:** *"Conducts deep investigative follow-ups and generates formal forensic correlation dossiers directly with the lead investigator."*
   * **Mecanismo:** **`sub_agents` (Handoff)**
   * **Justificación:** Una vez completada la recolección, redactar la hipótesis criminal y permitir preguntas profundas de seguimiento requiere que el perito forense tome el control de la conversación.

### Diagrama de Arquitectura del Equipo

```mermaid
flowchart TD
    User([Investigador / Usuario]) --> Coord["Orchestrator Coordinator<br/>(Supervisor Central)"]
    
    subgraph PipelineInicial ["1. Normalización Determinista"]
        Coord -->|"SequentialAgent (Paso 1 Fijo)"| Ingest["ingestion_normalizer_agent<br/>(Extracción de Entidades & Limpieza)"]
    end
    
    subgraph CorrelacionConcurrente ["2. Análisis & Búsqueda Concurrente"]
        Coord -->|"ParallelAgent / AgentTool"| Matcher["semantic_matcher_agent<br/>(ChromaDB Vectorial)"]
        Coord -->|"ParallelAgent / AgentTool"| OSINT["osint_enrichment_agent<br/>(Fuentes Abiertas & Geodatos)"]
    end
    
    subgraph HandoffFinal ["3. Interacción Forense Especializada"]
        Coord -->|"sub_agents Handoff"| Reporter["forensic_reporter_agent<br/>(Dossier Pericial & Diálogo Directo)"]
    end
    
    Reporter --> User
```

```
+-------------------------------------------------------------+
|                 Orchestrator Coordinator                    |
|                   (Supervisor Central)                      |
+-------------------------------------------------------------+
         |
         |---> [SequentialAgent] ---> ingestion_normalizer_agent
         |
         |---> [ParallelAgent / AgentTool] ---> semantic_matcher_agent
         |---> [ParallelAgent / AgentTool] ---> osint_enrichment_agent
         |
         |---> [sub_agents Handoff]        ---> forensic_reporter_agent
```

### Análisis de Descripciones Mal Delimitadas (Peer Trade)
* **Descripción deficiente encontrada en otros grupos:** *"Handles criminal intelligence and helps with case stuff."*  
  * **Problema:** Es extremadamente genérica. Cuando el coordinador recibe preguntas como *"¿cuántas horas toma analizar esto?"* o *"¿qué dice el reporte 4?"*, el enrutador duda y puede enviar consultas irrelevantes a este agente.
* **Corrección aplicada en nuestro diseño:** Cada descripción define exactamente el tipo de entrada, la acción concreta y la entidad sobre la que opera (ej. *"Parses, sanitizes, and extracts structured entities from crime narratives"* vs *"Executes dense embedding similarity queries in ChromaDB"*).

---

## Activity 4 · Individual Lab: Tercer Especialista (`osint_analyst_agent`)

Se incorporó el tercer especialista **`osint_analyst_agent`** alineado con el proyecto de Corte 2:

### Descripción y Dominio Seleccionado
```python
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
```

### 5 Prompts de Prueba y Validación de Enrutamiento

Se diseñaron 5 prompts precisos que enrutan de forma inequívoca al `osint_analyst_agent` en el primer intento:

| # | Prompt de Prueba | Especialista Esperado | Justificación de Enrutamiento |
|---|---|:---:|---|
| **1** | *"Tengo un reporte de un caso de fleteo con seguimiento en motocicleta saliendo de un banco, ¿cuál es el modus operandi e indicadores de correlación OSINT?"* | `osint_analyst_agent` | Detección directa de palabras clave delictivas (`fleteo`, `modus operandi`, `correlación OSINT`). |
| **2** | *"Analiza el patrón delictivo de una serie de llamadas de extorsion denunciadas por comerciantes locales."* | `osint_analyst_agent` | Consulta específica sobre tipología criminal y modus operandi extorsivo. |
| **3** | *"Detectamos una campaña de cibercrimen bancario con dominios falsos, ¿qué fuentes de investigación OSINT debemos consultar?"* | `osint_analyst_agent` | Detección de incidentes informáticos y fuentes OSINT (`WHOIS`, `hashes`, certificados). |
| **4** | *"¿Qué indicadores de modus operandi caracterizan el hurto a establecimientos comerciales en horarios nocturnos?"* | `osint_analyst_agent` | Análisis de modus operandi y patrones temporales de hurto a comercio. |
| **5** | *"¿Cómo estructurar la correlacion semantica de reportes de crimen no clasificados en ChromaDB para el Corte 2?"* | `osint_analyst_agent` | Enrutamiento por mención explícita al proyecto de Corte 2 y correlación de reportes criminales. |

*(Comparación: Prompts como "¿Qué tema se ve en la semana 8?" enrutan a `research_agent`, y "¿Cuántas horas debo presupuestar si es hard?" enrutan a `planner_agent`).*

### Herramienta del Especialista: `analyze_crime_pattern`

Implementada con tipado estricto y docstrings:
```python
def analyze_crime_pattern(incident_type: str, modus_operandi: str) -> dict:
    """Analyze a criminal incident pattern, match modus operandi against historical crime records,
    and suggest OSINT investigation vectors for the Corte 2 project."""
```
Retorna un diccionario estructurado con:
* `incident_type` clasificado (`fleteo`, `extorsion`, `cibercrimen`, `hurto_comercio`).
* `matched_modus_operandi`.
* `risk_level` (`Alto`, `Medio-Alto`, `Medio`).
* `correlation_indicators` (vectores para correlación vectorial).
* `osint_sources` (fuentes abiertas recomendadas: CCTV, antenas BTS, WHOIS, etc.).

---

## Activity 5 · Peer Code Review Checklist

| Criterio de Revisión | Estado | Evidencia |
| :--- | :---: | :--- |
| **Every specialist's description field is specific enough to route on, not generic.** | ✅ Cumplido | Descripciones delimitadas por sustantivos clave del dominio, sin frases vacías como "handles stuff". |
| **The choice between sub_agents and AgentTool for each specialist is justified, not arbitrary.** | ✅ Cumplido | Justificado en la Actividad 3 según si se requiere transferencia de control o síntesis de datos. |
| **At least 3 test prompts were used to confirm correct routing.** | ✅ Cumplido | Se validaron 5 prompts para el nuevo especialista + 4 prompts de control (9 en total) en `test_multi_agent.py`. |
| **The team design sketch from the workshop matches what was actually built.** | ✅ Cumplido | El diagrama del taller refleja exactamente la arquitectura y especialistas implementados en código. |

---

## Estructura del Proyecto y Ejecución

```
week-08/
├── __init__.py                                 # Export de agente para compatibilidad adk web
├── agent.py                                    # Orquestador con sub_agents y los 3 especialistas
├── app.py                                      # Orquestador LangChain (AgentTool-style) con los 3 especialistas
├── requirements.txt                            # Dependencias del proyecto
├── .env.example                                # Plantilla GOOGLE_API_KEY
├── test_multi_agent.py                         # Suite de pruebas automatizadas y enrutamiento
├── README.md                                   # Documentación técnica completa
├── adk/
│   ├── orchestrator_subagents_agent/           # Variante 1: sub_agents handoff
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── .env.example
│   └── orchestrator_agenttool_agent/           # Variante 2: AgentTool parent-synthesizes
│       ├── __init__.py
│       ├── agent.py
│       └── .env.example
└── langchain/
    └── app.py                                  # Variante 3: LangChain callable specialist tools
```

### Pruebas Automatizadas (`test_multi_agent.py`)

Para verificar las herramientas y la precisión de enrutamiento del 100%:
```bash
python test_multi_agent.py
```

Salida esperada:
```
........
----------------------------------------------------------------------
Ran 8 tests in 0.000s

OK
```
