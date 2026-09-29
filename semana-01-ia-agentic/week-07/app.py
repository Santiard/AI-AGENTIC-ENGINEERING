"""Week 7 — a simplified analog of the ADK study_planner_agent, in LangChain.

LangChain itself has no built-in scoped session/app/user state like ADK's ToolContext.state —
that concern formally belongs to LangGraph's checkpointer (Week 9). Here we fake the three scopes
with three plain Python dicts, so the *behavior* is comparable, but read this as a simplified
preview, not a real equivalent, of ../adk/study_planner_agent/agent.py.

Run with: python app.py
"""

import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

VALID_PACES = {"relaxed", "normal", "intense"}

# ==============================================================================
# Stand-ins for ADK's three real state scopes:
# ------------------------------------------------------------------------------
# 1. user_state:    Stands in for ADK's 'user:' scope (e.g. "user:preferred_pace").
#                   In ADK, this persists across different sessions for the same user_id.
# 2. app_state:     Stands in for ADK's 'app:' scope (e.g. "app:total_sessions_logged_all_users").
#                   In ADK, this is shared across every user and every session of the application.
# 3. session_state: Stands in for ADK's default session scope with no prefix (e.g. "session_log").
#                   In ADK, this is reset upon every new conversation/session.
# ==============================================================================
user_state: dict = {}                                      # ADK 'user:' scope stand-in
app_state: dict = {"total_sessions_logged_all_users": 0}   # ADK 'app:' scope stand-in
session_state: dict = {"session_log": []}                  # ADK session scope (no prefix) stand-in


def set_preferred_pace(pace: str) -> dict:
    """Remember the user's preferred study pace ('relaxed', 'normal', or 'intense') across sessions.
    
    ADK Scope Stand-in:
    - Modifies user_state['preferred_pace'], which stands in for ADK's 'user:' scope.
    - Persists across sessions for the same user.
    """
    pace = pace.lower().strip()
    if pace not in VALID_PACES:
        return {"error": f"Unknown pace '{pace}'. Use relaxed, normal, or intense."}
    user_state["preferred_pace"] = pace
    return {"preferred_pace": pace}


def log_study_session(topic: str, hours: float) -> dict:
    """Record a completed study session for the current session only and increment the app-wide counter.
    
    ADK Scope Stand-ins:
    - session_state['session_log']: Stands in for ADK's session scope (no prefix).
      This data is scoped only to the current conversation.
    - app_state['total_sessions_logged_all_users']: Stands in for ADK's 'app:' scope.
      This counter increments globally and is shared across all users.
    """
    session_state["session_log"].append({"topic": topic, "hours": hours})
    app_state["total_sessions_logged_all_users"] += 1
    return {"logged": True, "sessions_this_conversation": len(session_state["session_log"])}


def get_study_summary() -> dict:
    """Summarize this session's logged study time, the saved pace preference, and the app-wide total.
    
    ADK Scope Stand-ins:
    - user_state['preferred_pace'] -> ADK 'user:' scope
    - session_state['session_log'] -> ADK session scope (no prefix)
    - app_state['total_sessions_logged_all_users'] -> ADK 'app:' scope
    """
    log = session_state["session_log"]
    return {
        "preferred_pace": user_state.get("preferred_pace", "not set yet"),
        "sessions_this_conversation": len(log),
        "total_hours_this_conversation": sum(item["hours"] for item in log),
        "total_sessions_logged_all_users": app_state["total_sessions_logged_all_users"],
    }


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


def build_agent():
    llm = ChatGoogleGenerativeAI(model="gemini-flash-latest")
    return create_react_agent(
        model=llm,
        tools=[set_preferred_pace, log_study_session, get_study_summary, reset_session_log],
        prompt=(
            "You help a student log, review, and reset their study sessions. Use set_preferred_pace when they state "
            "a pace preference. Use log_study_session whenever they mention finishing studying a topic, asking "
            "for both topic and hours if missing. Use get_study_summary when asked for a recap. "
            "Use reset_session_log when asked to clear or reset the current study session log. "
            "Always report numbers from the tool results, never invent them."
        ),
    )


def main():
    if not os.environ.get("GOOGLE_API_KEY"):
        raise SystemExit("Set GOOGLE_API_KEY before running (export GOOGLE_API_KEY=...)")

    agent = build_agent()
    print("Study planner agent (LangChain/LangGraph). Type a question, or 'quit' to exit.\n")
    while True:
        user_input = input("you> ").strip()
        if user_input.lower() in {"quit", "exit"}:
            break
        result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
        print("agent>", result["messages"][-1].content, "\n")


if __name__ == "__main__":
    main()
