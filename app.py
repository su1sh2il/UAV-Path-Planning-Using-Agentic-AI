"""
UAV Path Planning Dashboard — Agentic AI + Mid-Flight Self-Healing

1. Orchestrate planning, validation, and explanation via Microsoft Agent Framework.
2. Visualize the live Agent Tool-Calling Trace.
3. Simulate a sudden mid-flight hazard and watch the Agent autonomously
   detect the collision, update the map, replan from the UAV's current position,
   and re-validate the detour. Clicking 'Plan and Validate Route' afterward
   (without clearing saved hazards) displays the clean unified validated path
   from Start to Goal avoiding both original obstacles and the saved hazard(s).
"""

import asyncio
import os

import matplotlib.pyplot as plt
import streamlit as st

from safety_validator import validate_path
from planning_agent import (
    plan_mission_with_agent,
    replan_midflight_with_agent,
)
from route_explainer import compare_route_properties


# ==================================================
# 1. APPLICATION CONFIGURATION & SECRETS BRIDGE
# ==================================================

for key in ("OPENAI_API_KEY", "LLM_MODEL_ID", "OPENAI_BASE_URL"):
    if key in st.secrets and key not in os.environ:
        os.environ[key] = str(st.secrets[key])

GRID_SIZE = 10

st.set_page_config(
    page_title="UAV Agentic Path Planning",
    page_icon="🚁",
    layout="wide",
)

st.title("🚁 UAV Path Planning Using Agentic AI")
st.caption(
    "Agentic architecture: Microsoft Agent Framework orchestration, "
    "independent safety validation, and autonomous mid-flight self-healing."
)


# ==================================================
# 2. INITIALIZE SESSION STATE
# ==================================================

defaults = {
    "planned_route": None,
    "planned_inputs": None,
    "planning_message": "",
    "agent_summary": "",
    "explanation_facts": None,
    "agent_trace": [],
    # Persistent mid-flight hazards
    "persistent_hazards": [],
    # Mid-flight self-healing state
    "recovery_active": False,
    "recovery_current_pos": None,
    "recovery_hazard": None,
    "recovery_completed_segment": [],
    "recovery_blocked_segment": [],
    "recovery_detour_route": None,
    "recovery_trace": [],
    "recovery_summary": "",
    "recovery_message": "",
    "recovery_safe": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ==================================================
# 3. HELPERS
# ==================================================

def parse_obstacles(text):
    obstacles = []
    if not text.strip():
        return obstacles

    for item in text.split(";"):
        item = item.strip()
        if not item:
            continue
        parts = item.split(",")
        if len(parts) != 2:
            raise ValueError(
                f"Invalid obstacle '{item}'. Use x,y format, for example 2,3."
            )
        try:
            x = int(parts[0].strip())
            y = int(parts[1].strip())
        except ValueError as error:
            raise ValueError(
                f"Invalid obstacle '{item}'. Coordinates must be integers."
            ) from error
        if not (0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE):
            raise ValueError(
                f"Obstacle ({x}, {y}) is outside the {GRID_SIZE}x{GRID_SIZE} grid."
            )
        if (x, y) not in obstacles:
            obstacles.append((x, y))
    return obstacles


def clear_recovery_state():
    st.session_state.recovery_active = False
    st.session_state.recovery_current_pos = None
    st.session_state.recovery_hazard = None
    st.session_state.recovery_completed_segment = []
    st.session_state.recovery_blocked_segment = []
    st.session_state.recovery_detour_route = None
    st.session_state.recovery_trace = []
    st.session_state.recovery_summary = ""
    st.session_state.recovery_message = ""
    st.session_state.recovery_safe = False


def clear_planning_results():
    st.session_state.planned_route = None
    st.session_state.planned_inputs = None
    st.session_state.planning_message = ""
    st.session_state.agent_summary = ""
    st.session_state.explanation_facts = None
    st.session_state.agent_trace = []
    clear_recovery_state()


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ==================================================
# 4. SIDEBAR: MISSION CONFIGURATION
# ==================================================

st.sidebar.header("Mission Configuration")

st.sidebar.subheader("Start Position")
start_x = st.sidebar.slider("Start X", 0, GRID_SIZE - 1, 0)
start_y = st.sidebar.slider("Start Y", 0, GRID_SIZE - 1, 0)

st.sidebar.subheader("Goal Position")
goal_x = st.sidebar.slider("Goal X", 0, GRID_SIZE - 1, 9)
goal_y = st.sidebar.slider("Goal Y", 0, GRID_SIZE - 1, 7)

obstacle_text = st.sidebar.text_input(
    "Obstacle coordinates",
    value="2,0; 2,1; 2,2",
    help="Enter x,y coordinates separated by semicolons. Example: 2,0; 3,1; 4,2",
)

if st.session_state.persistent_hazards:
    st.sidebar.info(
        "Active mid-flight hazard(s): "
        + ", ".join(str(h) for h in st.session_state.persistent_hazards)
    )
    if st.sidebar.button("Clear Saved Hazards", use_container_width=True):
        st.session_state.persistent_hazards = []
        clear_recovery_state()
        st.rerun()

st.sidebar.subheader("Movement Rules")
allow_diagonal = st.sidebar.checkbox(
    "Allow Diagonal Movement (8-direction)",
    value=False,
    help="When enabled, the UAV can move diagonally in addition to up, down, left, and right.",
)

plan_clicked = st.sidebar.button(
    "Plan and Validate Route",
    type="primary",
    use_container_width=True,
)


# ==================================================
# 5. READ AND VALIDATE CURRENT INPUTS
# ==================================================

start = (start_x, start_y)
goal = (goal_x, goal_y)
input_error = ""

try:
    obstacles = parse_obstacles(obstacle_text)
except ValueError as error:
    obstacles = []
    input_error = str(error)

effective_obstacles = list(obstacles)
for h in st.session_state.persistent_hazards:
    if h not in effective_obstacles:
        effective_obstacles.append(h)

if not input_error and start == goal:
    input_error = "Start and goal must be different positions."
if not input_error and start in effective_obstacles:
    input_error = "The start position cannot be an obstacle."
if not input_error and goal in effective_obstacles:
    input_error = "The goal position cannot be an obstacle."

current_inputs = (
    start,
    goal,
    tuple(effective_obstacles),
    input_error,
    allow_diagonal,
)

if current_inputs != st.session_state.planned_inputs:
    clear_planning_results()


# ==================================================
# 6. AGENTIC PLANNING / VALIDATING COMMITTED ROUTE
# ==================================================

if plan_clicked:
    if input_error:
        clear_planning_results()
        st.session_state.planned_inputs = current_inputs
        st.session_state.planning_message = input_error
    elif (
        st.session_state.recovery_active
        and st.session_state.recovery_safe
        and st.session_state.planned_route is not None
    ):
        # Preserve and re-validate the exact route committed by the agent
        committed = st.session_state.planned_route
        safe, validation_message = validate_path(
            path=committed,
            start=start,
            goal=goal,
            obstacles=effective_obstacles,
            grid_size=GRID_SIZE,
            allow_diagonal=allow_diagonal,
        )
        st.session_state.planning_message = (
            f"Selected replanned route validated! Showing complete path from {start} to {goal} avoiding saved hazard(s). {validation_message}"
            if safe
            else f"Agent's replanned route failed validation: {validation_message}"
        )
        st.session_state.planned_inputs = current_inputs
        # Switch the map from split recovery overlay to the clean unified validated path
        st.session_state.recovery_active = False
        st.rerun()
    else:
        clear_recovery_state()
        try:
            with st.spinner(
                "Microsoft Agent Framework is planning, validating, and explaining the mission..."
            ):
                agent_result = run_async(
                    plan_mission_with_agent(
                        start=start,
                        goal=goal,
                        obstacles=effective_obstacles,
                        grid_size=GRID_SIZE,
                        allow_diagonal=allow_diagonal,
                    )
                )
                if not isinstance(agent_result, dict):
                    raise TypeError("The planning agent must return a dictionary.")

                candidate_route = agent_result.get("route")
                if not candidate_route:
                    result = {
                        "route": None,
                        "message": agent_result.get(
                            "message", "The planning agent did not return a route."
                        ),
                        "agent_summary": agent_result.get("agent_summary", ""),
                        "explanation_facts": None,
                        "agent_trace": agent_result.get("trace", []),
                    }
                else:
                    safe, validation_message = validate_path(
                        path=candidate_route,
                        start=start,
                        goal=goal,
                        obstacles=effective_obstacles,
                        grid_size=GRID_SIZE,
                        allow_diagonal=allow_diagonal,
                    )
                    result = {
                        "route": [tuple(p) for p in candidate_route] if safe else None,
                        "message": (
                            f"Agent route independently validated. {validation_message}"
                            if safe
                            else f"Agent route rejected by safety validation: {validation_message}"
                        ),
                        "agent_summary": agent_result.get("agent_summary", ""),
                        "explanation_facts": agent_result.get("explanation_facts"),
                        "agent_trace": agent_result.get("trace", []),
                    }

            st.session_state.planned_route = result["route"]
            st.session_state.planned_inputs = current_inputs
            st.session_state.planning_message = result["message"]
            st.session_state.agent_summary = result.get("agent_summary", "")
            st.session_state.explanation_facts = result.get("explanation_facts")
            st.session_state.agent_trace = result.get("agent_trace", [])

        except Exception as error:
            clear_planning_results()
            st.session_state.planned_inputs = current_inputs
            st.session_state.planning_message = (
                f"Planning failed: {type(error).__name__}: {error}"
            )


# ==================================================
# 7. DISPLAY STATUS
# ==================================================

if input_error:
    st.warning(input_error)
elif st.session_state.planning_message:
    if st.session_state.planned_route is not None:
        st.success(st.session_state.planning_message)
    else:
        st.warning(st.session_state.planning_message)


# ==================================================
# 8. DRAW THE LIVE 2D GRID (WITH PERSISTENT HAZARDS)
# ==================================================

fig, ax = plt.subplots(figsize=(8, 8))
ax.set_xlim(-0.5, GRID_SIZE - 0.5)
ax.set_ylim(-0.5, GRID_SIZE - 0.5)
ax.set_xticks(range(GRID_SIZE))
ax.set_yticks(range(GRID_SIZE))
ax.set_xticks([i - 0.5 for i in range(GRID_SIZE + 1)], minor=True)
ax.set_yticks([i - 0.5 for i in range(GRID_SIZE + 1)], minor=True)
ax.grid(which="minor", linestyle="-", linewidth=0.8)
ax.grid(which="major", visible=False)
ax.set_aspect("equal")
ax.set_xlabel("X Coordinate")
ax.set_ylabel("Y Coordinate")

title_suffix = " — Mid-Flight Self-Healing Active" if st.session_state.recovery_active else ""
ax.set_title(
    f"UAV 2D Grid Map ({'8-Direction' if allow_diagonal else '4-Direction'}){title_suffix}"
)

if obstacles:
    ax.scatter(
        [p[0] for p in obstacles],
        [p[1] for p in obstacles],
        color="black",
        marker="s",
        s=180,
        label="Original Obstacles",
        zorder=3,
    )

if st.session_state.persistent_hazards:
    ax.scatter(
        [p[0] for p in st.session_state.persistent_hazards],
        [p[1] for p in st.session_state.persistent_hazards],
        color="crimson",
        marker="X",
        s=320,
        label="Saved Mid-Flight Hazard(s)",
        zorder=6,
    )

route = st.session_state.planned_route

if st.session_state.recovery_active:
    completed = st.session_state.recovery_completed_segment
    blocked = st.session_state.recovery_blocked_segment
    detour = st.session_state.recovery_detour_route
    cur_pos = st.session_state.recovery_current_pos
    hazard = st.session_state.recovery_hazard

    if completed and len(completed) >= 2:
        ax.plot(
            [p[0] for p in completed],
            [p[1] for p in completed],
            color="green",
            linewidth=3,
            label="Completed Flight",
            zorder=4,
        )
    if blocked and len(blocked) >= 2:
        ax.plot(
            [p[0] for p in blocked],
            [p[1] for p in blocked],
            color="gray",
            linewidth=2,
            linestyle="--",
            label="Blocked Original Route",
            zorder=3,
        )
    if detour and len(detour) >= 2:
        ax.plot(
            [p[0] for p in detour],
            [p[1] for p in detour],
            color="darkorange",
            linewidth=3,
            marker="o",
            markersize=4,
            label="Self-Healed Detour",
            zorder=5,
        )
    if hazard and hazard not in st.session_state.persistent_hazards:
        ax.scatter(
            hazard[0],
            hazard[1],
            color="crimson",
            marker="X",
            s=320,
            label="Mid-Flight Hazard",
            zorder=6,
        )
    if cur_pos:
        ax.scatter(
            cur_pos[0],
            cur_pos[1],
            color="royalblue",
            marker="D",
            s=220,
            label="UAV Current Position",
            zorder=6,
        )
elif (
    route is not None
    and st.session_state.planned_inputs == current_inputs
    and not input_error
):
    ax.plot(
        [p[0] for p in route],
        [p[1] for p in route],
        color="blue",
        linewidth=2.5,
        marker="o",
        markersize=4,
        label="Validated Route",
        zorder=4,
    )

ax.scatter(start[0], start[1], color="green", marker="o", s=220, label="Start", zorder=5)
ax.scatter(goal[0], goal[1], color="red", marker="*", s=300, label="Goal", zorder=5)

ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0))
fig.tight_layout()
st.pyplot(fig)
plt.close(fig)


# ==================================================
# 9. MID-FLIGHT DYNAMIC RE-PLANNING & SELF-HEALING DEMO
# ==================================================

if (
    route is not None
    and len(route) >= 4
    and st.session_state.planned_inputs == current_inputs
    and not input_error
):
    st.divider()
    st.subheader("⚡ Dynamic Re-Planning & Self-Healing Mid-Flight")

    max_step = len(route) - 3
    default_step = max(1, min(len(route) // 2 - 1, max_step))

    c_sel, c_btn = st.columns([2, 1])
    with c_sel:
        step_idx = st.slider(
            "Select UAV position when sudden hazard appears ahead",
            min_value=1,
            max_value=max_step,
            value=default_step,
            help="A new obstacle will suddenly spawn directly on the next waypoint ahead of the UAV.",
        )
        preview_pos = route[step_idx]
        preview_hazard = route[step_idx + 1]
        st.caption(
            f"UAV hovering at **{preview_pos}** → sudden hazard will block next waypoint **{preview_hazard}**."
        )

    with c_btn:
        st.write("")
        st.write("")
        simulate_clicked = st.button(
            "Simulate Hazard & Self-Heal",
            type="primary",
            use_container_width=True,
        )

    if simulate_clicked:
        current_pos = route[step_idx]
        new_hazard = route[step_idx + 1]
        completed_segment = route[: step_idx + 1]
        remaining_original = route[step_idx:]

        with st.spinner(
            "Mid-flight hazard detected! Agent is checking collision, updating map, re-planning, and re-validating..."
        ):
            recovery = run_async(
                replan_midflight_with_agent(
                    current_position=current_pos,
                    goal=goal,
                    remaining_original_route=remaining_original,
                    existing_obstacles=effective_obstacles,
                    new_hazard=new_hazard,
                    grid_size=GRID_SIZE,
                    allow_diagonal=allow_diagonal,
                )
            )

        if new_hazard not in st.session_state.persistent_hazards:
            st.session_state.persistent_hazards.append(new_hazard)

        updated_effective = list(effective_obstacles)
        if new_hazard not in updated_effective:
            updated_effective.append(new_hazard)
        st.session_state.planned_inputs = (
            start,
            goal,
            tuple(updated_effective),
            input_error,
            allow_diagonal,
        )

        st.session_state.recovery_active = True
        st.session_state.recovery_current_pos = current_pos
        st.session_state.recovery_hazard = new_hazard
        st.session_state.recovery_completed_segment = completed_segment
        st.session_state.recovery_blocked_segment = remaining_original
        st.session_state.recovery_detour_route = recovery.get("route")
        st.session_state.recovery_trace = recovery.get("trace", [])
        st.session_state.recovery_summary = recovery.get("agent_summary", "")
        st.session_state.recovery_message = recovery.get("message", "")
        st.session_state.recovery_safe = recovery.get("safe", False)

        # Commit the combined agent-replanned route (completed + detour)
        if recovery.get("safe") and recovery.get("route"):
            committed_route = completed_segment + recovery["route"][1:]
            st.session_state.planned_route = [tuple(p) for p in committed_route]

        st.rerun()

    if st.session_state.recovery_active:
        if st.session_state.recovery_safe and st.session_state.recovery_detour_route:
            st.success(
                f"Self-healing succeeded! Detour from {st.session_state.recovery_current_pos} "
                f"to {goal} validated ({len(st.session_state.recovery_detour_route) - 1} moves remaining, "
                f"avoiding hazard {st.session_state.recovery_hazard}). "
                f"Click 'Plan and Validate Route' to view the clean unified path from Start to Goal."
            )
        else:
            st.error(st.session_state.recovery_message or "Mid-flight recovery failed.")

        if st.session_state.recovery_trace:
            with st.expander("Self-Healing Recovery Trace (Closed-Loop Agent Execution)", expanded=True):
                for i, entry in enumerate(st.session_state.recovery_trace, start=1):
                    status = entry["status"]
                    icon = "🚨" if status == "COLLISION_DETECTED" else ("✅" if status in ("SUCCESS", "PASSED") else "❌")
                    st.markdown(
                        f"**Step {i}: `{entry['tool']}()`** — {icon} `{status}`  \n"
                        f"{entry['detail']}"
                    )

        if st.session_state.recovery_summary:
            with st.expander("AI Agent's Recovery Incident Report", expanded=True):
                st.write(st.session_state.recovery_summary)

        if st.button("Reset to Original Route"):
            st.session_state.persistent_hazards = []
            clear_recovery_state()
            st.rerun()


# ==================================================
# 10. ACTIVE ROUTE RESULTS & TRACE
# ==================================================

if (
    route is not None
    and st.session_state.planned_inputs == current_inputs
    and not input_error
):
    st.divider()
    st.subheader("Active Route Metrics")

    selected_metrics = compare_route_properties(
        route=route,
        obstacles=effective_obstacles,
        start=start,
        goal=goal,
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Grid Size", f"{GRID_SIZE} × {GRID_SIZE}")
    col2.metric("Route Waypoints", selected_metrics["waypoints"])
    col3.metric("Total Moves", selected_metrics["moves"])
    col4.metric("Direction Changes", selected_metrics["direction_changes"])

    st.code(" → ".join(str(point) for point in route))

    if st.session_state.agent_trace:
        with st.expander("Initial Planning Agent Tool-Calling Trace", expanded=False):
            for step, entry in enumerate(st.session_state.agent_trace, start=1):
                icon = "✅" if entry["status"] in ("SUCCESS", "PASSED") else "❌"
                st.markdown(
                    f"**Step {step}: `{entry['tool']}()`** — {icon} `{entry['status']}`  \n"
                    f"{entry['detail']}"
                )

    if st.session_state.agent_summary:
        with st.expander("View AI Agent's Initial Mission Interpretation", expanded=False):
            st.write(st.session_state.agent_summary)