# Week 7 — Google ADK: Architecture, Custom Tools, State Scopes & Sessions

Este repositorio contiene la solución completa para las actividades de la **Semana 7: Google ADK (Agent Development Kit)** del curso *AI Agentic Engineering*.

---

## Índice
1. [Activity 3 · Group Workshop: Pick the Right Scope](#activity-3--group-workshop-pick-the-right-scope)
   - [Respuestas y Justificaciones](#respuestas-y-justificaciones)
   - [Tabla Resumen de Scopes en ADK](#tabla-resumen-de-scopes-en-adk)
   - [Análisis de Debate y Casos Límite](#análisis-de-debate-y-casos-límite)
2. [Activity 4 · Individual Lab: Extend the Study Planner](#activity-4--individual-lab-extend-the-study-planner)
   - [Herramienta 4: `reset_session_log`](#herramienta-4-reset_session_log)
   - [Contador Global: `app:total_sessions_logged_all_users`](#contador-global-apptotal_sessions_logged_all_users)
   - [Análogo en LangChain (`app.py` / `langchain/app.py`)](#análogo-en-langchain-apppy--langchainapppy)
3. [Activity 5 · Peer Code Review Checklist](#activity-5--peer-code-review-checklist)
4. [Estructura del Proyecto y Ejecución](#estructura-del-proyecto-y-ejecución)
   - [Ejecución de Pruebas Automatizadas](#ejecución-de-pruebas-automatizadas)

---

## Activity 3 · Group Workshop: Pick the Right Scope

**Consigna:** Para cada dato, decidir el prefijo correcto (`(none) / no prefix`, `user:`, `app:`, o `temp:`) y justificarlo en **una sola oración**.

### Respuestas y Justificaciones

#### 1. The user's preferred UI language
- **Decisión:** `user:` (ej. `user:ui_language` o `user:preferred_language`)
- **Justificación (Español):** Es una preferencia individual del usuario que debe persistir entre múltiples sesiones y conversaciones para el mismo `user_id` sin afectar a otros usuarios.
- **Justification (English):** It is a personal user preference that must persist across different sessions and conversations for that specific `user_id` without affecting other users.

#### 2. A raw API response a tool needs to pass to another tool call two steps later, within the same turn
- **Decisión:** `temp:` (ej. `temp:raw_api_response`)
- **Justificación (Español):** Es un dato efímero e intermedio requerido únicamente entre herramientas durante el turno actual, por lo que no debe contaminar el historial de la sesión ni persistir tras finalizar el turno.
- **Justification (English):** It is transient intermediate data needed only between tool executions within the current invocation/turn, so it should not pollute conversation history or persist beyond the turn.

#### 3. The number of currently active free-tier API quota units remaining today, shared by all users of your app
- **Decisión:** `app:` (ej. `app:remaining_api_quota` o `app:active_quota_units_today`)
- **Justificación (Español):** Es un recurso global a nivel de aplicación compartido por todos los usuarios y sesiones, requiriendo un contador centralizado y persistente a nivel de app.
- **Justification (English):** It is a global application-level resource shared across all users and sessions of the entire application, requiring synchronized app-wide state.

#### 4. Which documents the user uploaded in this conversation for RAG (Week 4 recap)
- **Decisión:** `no prefix` / sesión (ej. `session_uploaded_documents` o `uploaded_rag_docs`)
- **Justificación (Español):** Los documentos pertenecen exclusivamente al contexto de la conversación actual y deben descartarse al iniciar una nueva sesión para mantener limpios los futuros contextos.
- **Justification (English):** The uploaded documents belong strictly to the context of the current conversation session and should be cleared when starting a new session to keep future contexts clean.

---

### Tabla Resumen de Scopes en ADK

| Prefijo en `tool_context.state` | Alcance (Scope) | Tiempo de Vida (Lifetime) | Caso de Uso Típico |
| :--- | :--- | :--- | :--- |
| **(ninguno)** | **Session** | Vive durante la conversación actual; se reinicia al crear una nueva sesión. | Historial local, documentos subidos en el chat actual, `session_log`. |
| **`user:`** | **User** | Persiste a través de múltiples sesiones y días para el mismo `user_id`. | Preferencias individuales (idioma, ritmo de estudio `preferred_pace`, perfil). |
| **`app:`** | **App** | Compartido globalmente entre todas las sesiones de todos los usuarios. | Cuotas de API globales, configuración del sistema, contadores acumulados (`total_sessions_logged_all_users`). |
| **`temp:`** | **Turn / Invocation** | Vive solo durante la ejecución del turno actual; se descarta inmediatamente. | Payloads pesados de APIs intermedias pasados entre herramientas encadenadas. |

> **Regla de oro de ADK:** *"Pick the narrowest scope that does the job"* — Utilizar siempre el alcance más estrecho posible para evitar fugas de estado (*state leaks*) y contaminación de contexto.

---

### Análisis de Debate y Casos Límite

Durante la comparación de respuestas entre grupos, suelen surgir discrepancias interesantes:
1. **¿Por qué el idioma no debe ser `app:`?**  
   Porque si un usuario cambia el idioma a inglés, afectaría a todos los demás usuarios de la aplicación. Tampoco debe ser `no prefix` porque obligaría al usuario a configurar su idioma cada vez que abre un chat nuevo.
2. **¿Por qué la respuesta cruda de API no debe ser `no prefix` (session)?**  
   Las respuestas crudas de APIs pueden contener miles de tokens (JSONs masivos). Si se guardan en la sesión, saturarían la ventana de contexto (*context window*) en turnos futuros. `temp:` asegura su eliminación automática al terminar el turno.
3. **¿Por qué la cuota de API no debe ser `user:`?**  
   Porque el límite de cuota gratuita mencionado pertenece a la API compartida por toda la instancia del servicio, no a una cuota individual otorgada por usuario.
4. **¿Por qué los documentos de RAG no deben ser `user:`?**  
   A menos que la aplicación sea explícitamente un "segundo cerebro permanente", un chat de RAG estándar analiza documentos para resolver una consulta puntual. Guardarlos en `user:` mezclaría documentos no relacionados en conversaciones posteriores del usuario.

---

## Activity 4 · Individual Lab: Extend the Study Planner

El laboratorio requería extender el agente planificador de estudio con dos nuevas capacidades y reflejarlas tanto en ADK como en el análogo de LangChain:

### Herramienta 4: `reset_session_log`

Implementada en `agent.py`:
```python
def reset_session_log(tool_context: ToolContext) -> dict:
    """Clear only the session-scoped study log without touching user:preferred_pace or app:total_sessions_logged_all_users.
    
    Scope: (no prefix) session_log
    Only resets the current conversation's study log. The user's preferred pace
    and the app-wide counter are preserved untouched.
    """
    tool_context.state["session_log"] = []
    return {
        "reset": True,
        "message": "Session study log cleared successfully.",
        "sessions_remaining": 0,
    }
```
**Puntos clave:**
- Limpia únicamente la clave `session_log` (scope de sesión, sin prefijo).
- No altera `user:preferred_pace` ni el contador global `app:total_sessions_logged_all_users`.
- Incluye *type hints* completos: `tool_context: ToolContext` y retorno `-> dict`.

---

### Contador Global: `app:total_sessions_logged_all_users`

Implementado en `log_study_session` dentro de `agent.py`:
```python
def log_study_session(topic: str, hours: float, tool_context: ToolContext) -> dict:
    log = tool_context.state.get("session_log", [])
    log.append({"topic": topic, "hours": hours})
    tool_context.state["session_log"] = log

    # Increment app-scoped counter shared by all users of this app
    total_all_users = tool_context.state.get("app:total_sessions_logged_all_users", 0) + 1
    tool_context.state["app:total_sessions_logged_all_users"] = total_all_users

    return {"logged": True, "sessions_this_conversation": len(log)}
```
**Puntos clave:**
- Utiliza el prefijo `app:` para que el valor sea compartido y persistido globalmente en la aplicación.
- Se incrementa en cada llamada a `log_study_session`.
- Se consulta en `get_study_summary(tool_context)` bajo la clave `total_sessions_logged_all_users`.

---

### Análogo en LangChain (`app.py` / `langchain/app.py`)

LangChain no posee nativamente un diccionario particionado por scopes como el `ToolContext.state` de ADK (esto corresponde a los *checkpointers* de LangGraph en la Semana 9). Por ende, se implementaron tres diccionarios de Python para simular los tres scopes:

```python
# Stand-ins for ADK's three real state scopes:
user_state: dict = {}                                      # ADK 'user:' scope stand-in
app_state: dict = {"total_sessions_logged_all_users": 0}   # ADK 'app:' scope stand-in
session_state: dict = {"session_log": []}                  # ADK session scope (no prefix) stand-in
```

Y la herramienta `reset_session_log`:
```python
def reset_session_log() -> dict:
    """Clear only the session-scoped study log without touching user_state or app_state.
    
    ADK Scope Stand-in:
    - Clears session_state['session_log'], standing in for ADK's session scope (no prefix).
    - Crucially preserves user_state['preferred_pace'] (ADK 'user:' scope) so user
      preferences are never lost when resetting conversation history.
    - Crucially preserves app_state['total_sessions_logged_all_users'] (ADK 'app:' scope)
      so global statistics remain intact.
    """
    session_state["session_log"] = []
    return {
        "reset": True,
        "message": "Session study log cleared successfully.",
        "sessions_remaining": 0,
    }
```

Ambos agentes (`agent.py` y `app.py`) cuentan con las 4 herramientas registradas en `tools=[set_preferred_pace, log_study_session, get_study_summary, reset_session_log]`.

---

## Activity 5 · Peer Code Review Checklist

| Criterio de Evaluación | Estado | Evidencia en el Código |
| :--- | :---: | :--- |
| **Every tool parameter is type-hinted.** | ✅ Cumplido | `pace: str`, `topic: str`, `hours: float`, `tool_context: ToolContext`, retornos `-> dict`. |
| **State keys use the narrowest correct scope (no unnecessary `user:` / `app:` data).** | ✅ Cumplido | `session_log` (sesión), `user:preferred_pace` (usuario), `app:total_sessions_logged_all_users` (global). |
| **`reset_session_log` does not accidentally clear `user:`-scoped data.** | ✅ Cumplido | Únicamente limpia `tool_context.state["session_log"] = []`, verificado con tests unitarios. |
| **The agent folder is a valid `adk-web` target: `__init__.py` + `agent.py` with a module-level `root_agent`.** | ✅ Cumplido | Incluye `__init__.py` con `from . import agent`, `agent.py` expone `root_agent = Agent(...)`. |

---

## Estructura del Proyecto y Ejecución

Para máxima compatibilidad tanto con la estructura plana de evaluación como con las convenciones modulares de carpetas (`adk web` y `langchain`), el proyecto organiza los archivos de la siguiente manera:

```
week-07/
├── __init__.py                       # Exporta agent para compatibilidad adk web
├── agent.py                          # Agente ADK con las 4 herramientas y 3 scopes
├── app.py                            # Implementación análoga en LangChain/LangGraph
├── test_study_planner.py             # Suite de pruebas unitarias automatizadas
├── requirements.txt                  # Dependencias del proyecto
├── .env.example                      # Plantilla de variables de entorno (GOOGLE_API_KEY)
├── README.md                         # Este documento de respuestas y guía técnica
├── adk/
│   └── study_planner_agent/
│       ├── __init__.py
│       ├── agent.py
│       └── .env.example
└── langchain/
    └── app.py
```

### Ejecución de Pruebas Automatizadas

Se incluye un script de prueba exhaustivo (`test_study_planner.py`) que valida:
1. `set_preferred_pace`: validación de inputs y persistencia en scope de usuario.
2. `log_study_session`: registro en sesión e incremento del contador de app.
3. `get_study_summary`: lectura coordinada de los tres scopes.
4. `reset_session_log`: borrado exclusivo del log de sesión, verificando que ni el ritmo preferido ni el contador global sean modificados.

Para ejecutar los tests:
```bash
python test_study_planner.py
```

Resultado obtenido:
```
......
----------------------------------------------------------------------
Ran 6 tests in 0.006s

OK
```

### Ejecución con ADK Web

Si tienes instalado Google ADK:
```bash
adk web .
```
ADK detectará automáticamente la carpeta como un agente interactivo con interfaz web.

### Ejecución de la App LangChain

```bash
# 1. Configurar tu clave de API de Google Gemini
export GOOGLE_API_KEY="tu-api-key-aqui"  # en Linux/macOS
# $env:GOOGLE_API_KEY="tu-api-key-aqui"  # en Windows PowerShell

# 2. Ejecutar la consola interactiva
python app.py
```
