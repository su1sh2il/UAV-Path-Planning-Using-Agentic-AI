"""
planning_agent.py

Microsoft Agent Framework UAV agent using an API-based LLM
(OpenAI or any OpenAI-compatible endpoint such as Groq or Gemini).

Supports:
1. Standard mission planning (plan -> validate -> explain)
2. Mid-flight dynamic re-planning & self-healing when a sudden
   obstacle blocks the active route.
"""

import json
import os

from agent_framework import Agent
from agent_framework.openai import OpenAIChatCompletionClient

from path_planner import find_path
from safety_validator import validate_path
from route_explainer import (
    analyze_alternative_routes,
    compare_route_properties,
)


def _get_client_config():
    """Read API credentials from environment variables."""
    api_key = os.getenv("OPENAI_API_KEY")
    model_id = os.getenv("LLM_MODEL_ID", "gpt-4o-mini")
    base_url = os.getenv("OPENAI_BASE_URL")
    return api_key, model_id, base_url


def _build_client(api_key, model_id, base_url):
    client_kwargs = {"model": model_id, "api_key": api_key}
    if base_url:
        client_kwargs["base_url"] = base_url
    return OpenAIChatCompletionClient(**client_kwargs)


async def plan_mission_with_agent(
    start,
    goal,
    obstacles,
    grid_size=10,
    allow_diagonal=False,
):
    """Plan, validate, and explain a UAV mission using an API-based LLM."""
    api_key, model_id, base_url = _get_client_config()

    if not api_key:
        return {
            "route": None,
            "safe": False,
            "message": (
                "OPENAI_API_KEY is not configured. Add it to your environment "
                "or Streamlit secrets (.streamlit/secrets.toml)."
            ),
            "agent_summary": "",
            "explanation_facts": None,
            "trace": [],
        }

    state = {
        "route": None,
        "planning_called": False,
        "validation_called": False,
        "explanation_called": False,
        "safe": False,
        "message": "Mission not completed.",
        "explanation_facts": None,
        "trace": [],
    }

    start = tuple(start)
    goal = tuple(goal)
    obstacles = {tuple(cell) for cell in obstacles}

    movement_rule = (
        "Eight directions (cardinal + diagonal); one cell per move."
        if allow_diagonal
        else "Four directions only; one cell per move."
    )

    def plan_uav_route() -> str:
        """Calculate a route with A*. Call this first."""
        state["planning_called"] = True

        route = find_path(
            start=start,
            goal=goal,
            obstacles=obstacles,
            grid_size=grid_size,
            allow_diagonal=allow_diagonal,
        )

        if not route:
            state["route"] = None
            state["safe"] = False
            state["message"] = "No route exists for the supplied mission."
            state["trace"].append({
                "tool": "plan_uav_route",
                "status": "FAILED",
                "detail": "No valid route exists for the supplied mission.",
            })
            return json.dumps({
                "success": False,
                "message": state["message"],
                "route": None,
            })

        state["route"] = [tuple(point) for point in route]
        state["message"] = "A* found a candidate route."
        state["trace"].append({
            "tool": "plan_uav_route",
            "status": "SUCCESS",
            "detail": (
                f"Found candidate route with {len(route) - 1} moves "
                f"({'8-direction / diagonal' if allow_diagonal else '4-direction'})."
            ),
        })
        return json.dumps({
            "success": True,
            "route": state["route"],
            "moves": len(route) - 1,
            "allow_diagonal": allow_diagonal,
            "message": "Route found. Call validate_uav_route next.",
        })

    def validate_uav_route() -> str:
        """Validate the planned route before approval."""
        state["validation_called"] = True
        route = state["route"]

        if not route:
            state["safe"] = False
            state["message"] = "Cannot validate because no route exists."
            state["trace"].append({
                "tool": "validate_uav_route",
                "status": "FAILED",
                "detail": "Skipped validation because no route exists.",
            })
            return json.dumps({"safe": False, "message": state["message"]})

        safe, message = validate_path(
            path=route,
            start=start,
            goal=goal,
            obstacles=obstacles,
            grid_size=grid_size,
            allow_diagonal=allow_diagonal,
        )

        state["safe"] = bool(safe)
        state["message"] = message
        state["trace"].append({
            "tool": "validate_uav_route",
            "status": "PASSED" if safe else "FAILED",
            "detail": message,
        })
        return json.dumps({
            "safe": bool(safe),
            "message": message,
            "instruction": "Call explain_uav_route next.",
        })

    def explain_uav_route() -> str:
        """Calculate evidence for explaining why the route works."""
        if not state["route"]:
            return json.dumps({
                "available": False,
                "reason": "No route exists to explain.",
            })

        if not state["validation_called"] or not state["safe"]:
            return json.dumps({
                "available": False,
                "reason": "The route has not passed safety validation.",
            })

        state["explanation_called"] = True
        route = state["route"]
        metrics = compare_route_properties(route, obstacles, start, goal)

        dx = abs(goal[0] - start[0])
        dy = abs(goal[1] - start[1])
        lower_bound = max(dx, dy) if allow_diagonal else dx + dy
        bound_name = "Chebyshev" if allow_diagonal else "Manhattan"

        alternative_analysis = analyze_alternative_routes(
            start=start,
            goal=goal,
            obstacles=obstacles,
            grid_size=grid_size,
            max_routes=3,
            allow_diagonal=allow_diagonal,
        )

        facts = {
            "available": True,
            "start": start,
            "goal": goal,
            "grid_size": grid_size,
            "allow_diagonal": allow_diagonal,
            "obstacle_count": len(obstacles),
            "obstacles": sorted(obstacles),
            "route": route,
            "waypoint_count": metrics["waypoints"],
            "move_count": metrics["moves"],
            "direction_changes": metrics["direction_changes"],
            "horizontal_moves": metrics["horizontal_moves"],
            "vertical_moves": metrics["vertical_moves"],
            "diagonal_moves": metrics["diagonal_moves"],
            "obstacle_collisions": metrics["obstacle_collisions"],
            "lower_bound_name": bound_name,
            "lower_bound": lower_bound,
            "matches_lower_bound": metrics["moves"] == lower_bound,
            "extra_moves_over_lower_bound": metrics["moves"] - lower_bound,
            "safety_validated": state["safe"],
            "safety_message": state["message"],
            "movement_rule": movement_rule,
            "alternative_analysis": alternative_analysis,
            "alternative_routes": alternative_analysis["routes"],
            "alternative_search_complete": alternative_analysis["complete"],
            "alternative_search_message": alternative_analysis["message"],
            "alternative_paths_expanded": alternative_analysis["expanded_paths"],
        }

        state["explanation_facts"] = facts
        state["trace"].append({
            "tool": "explain_uav_route",
            "status": "SUCCESS",
            "detail": (
                f"Computed metrics ({metrics['moves']} moves, "
                f"{metrics['direction_changes']} turns, "
                f"{len(alternative_analysis['routes'])} alternative route(s) analyzed)."
            ),
        })
        return json.dumps(facts)

    client = _build_client(api_key, model_id, base_url)
    uav_agent = Agent(
        client=client,
        name="UAVMissionPlanner",
        instructions=(
            "You coordinate a UAV grid-planning mission.\n"
            "Rules:\n"
            "1. Always call plan_uav_route first.\n"
            "2. If a route exists, call validate_uav_route.\n"
            "3. Only after validation succeeds, call explain_uav_route.\n"
            "4. Explain why the route works using only the tool results.\n"
            "5. Never invent coordinates, metrics, or safety results.\n"
            "Keep the final explanation clear and concise."
        ),
        tools=[plan_uav_route, validate_uav_route, explain_uav_route],
    )

    mission = f"""
    Plan, validate, and explain this UAV mission.

    Grid: {grid_size} x {grid_size}
    Start: {start}
    Goal: {goal}
    Obstacles: {sorted(obstacles)}
    Movement: {movement_rule}
    """

    response = await uav_agent.run(mission)
    agent_summary = response.text or ""

    if not state["planning_called"]:
        return {
            "route": None,
            "safe": False,
            "message": "Agent did not call the planning tool.",
            "agent_summary": agent_summary,
            "explanation_facts": None,
            "trace": state["trace"],
        }

    if not state["route"]:
        return {
            "route": None,
            "safe": False,
            "message": state["message"],
            "agent_summary": agent_summary,
            "explanation_facts": None,
            "trace": state["trace"],
        }

    if not state["validation_called"] or not state["safe"]:
        return {
            "route": None,
            "safe": False,
            "message": "Route was not approved by the safety validator.",
            "agent_summary": agent_summary,
            "explanation_facts": None,
            "trace": state["trace"],
        }

    if not state["explanation_called"]:
        explain_uav_route()

    return {
        "route": state["route"],
        "safe": True,
        "message": state["message"],
        "agent_summary": agent_summary,
        "explanation_facts": state["explanation_facts"],
        "trace": state["trace"],
    }


async def replan_midflight_with_agent(
    current_position,
    goal,
    remaining_original_route,
    existing_obstacles,
    new_hazard,
    grid_size=10,
    allow_diagonal=False,
):
    """
    Closed-loop self-healing recovery when a sudden hazard appears
    directly on the UAV's active flight path.
    """
    api_key, model_id, base_url = _get_client_config()

    if not api_key:
        return {
            "route": None,
            "safe": False,
            "message": "OPENAI_API_KEY is not configured.",
            "agent_summary": "",
            "trace": [],
            "updated_obstacles": sorted({tuple(c) for c in existing_obstacles}),
        }

    current_position = tuple(current_position)
    goal = tuple(goal)
    new_hazard = tuple(new_hazard)
    base_obstacles = {tuple(cell) for cell in existing_obstacles}

    state = {
        "obstacles": set(base_obstacles),
        "hazard_added": False,
        "initial_check_done": False,
        "replanned_route": None,
        "safe": False,
        "message": "Recovery not completed.",
        "trace": [],
    }

    def check_active_route_for_hazard() -> str:
        """Check if the remaining active route collides with the new hazard. Call first."""
        state["initial_check_done"] = True
        updated = state["obstacles"] | {new_hazard}
        safe, msg = validate_path(
            path=remaining_original_route,
            start=current_position,
            goal=goal,
            obstacles=updated,
            grid_size=grid_size,
            allow_diagonal=allow_diagonal,
        )
        state["trace"].append({
            "tool": "check_active_route_for_hazard",
            "status": "COLLISION_DETECTED" if not safe else "CLEAR",
            "detail": (
                f"Checked remaining route from {current_position} against sudden hazard {new_hazard}: {msg}"
            ),
        })
        return json.dumps({
            "collision_detected": not safe,
            "validation_message": msg,
            "next_step": "Call update_obstacle_map then replan_from_current_position." if not safe else "Route is clear.",
        })

    def update_obstacle_map() -> str:
        """Register the newly detected mid-flight hazard in the UAV's map."""
        state["obstacles"].add(new_hazard)
        state["hazard_added"] = True
        state["trace"].append({
            "tool": "update_obstacle_map",
            "status": "SUCCESS",
            "detail": f"Added mid-flight hazard {new_hazard} to active map ({len(state['obstacles'])} total obstacles).",
        })
        return json.dumps({
            "hazard_registered": new_hazard,
            "total_obstacles": len(state["obstacles"]),
            "next_step": "Call replan_from_current_position.",
        })

    def replan_from_current_position() -> str:
        """Compute a new detour route from the UAV's current mid-flight position to the goal."""
        if not state["hazard_added"]:
            state["obstacles"].add(new_hazard)
            state["hazard_added"] = True

        detour = find_path(
            start=current_position,
            goal=goal,
            obstacles=state["obstacles"],
            grid_size=grid_size,
            allow_diagonal=allow_diagonal,
        )

        if not detour:
            state["replanned_route"] = None
            state["safe"] = False
            state["message"] = (
                f"Recovery failed: no safe detour exists from {current_position} to {goal} "
                f"after hazard {new_hazard} appeared."
            )
            state["trace"].append({
                "tool": "replan_from_current_position",
                "status": "FAILED",
                "detail": state["message"],
            })
            return json.dumps({"success": False, "message": state["message"]})

        state["replanned_route"] = [tuple(p) for p in detour]
        state["trace"].append({
            "tool": "replan_from_current_position",
            "status": "SUCCESS",
            "detail": (
                f"Generated detour from {current_position} to {goal} in {len(detour) - 1} moves "
                f"(avoiding {new_hazard})."
            ),
        })
        return json.dumps({
            "success": True,
            "detour_route": state["replanned_route"],
            "detour_moves": len(detour) - 1,
            "next_step": "Call validate_recovery_route.",
        })

    def validate_recovery_route() -> str:
        """Independently validate the newly planned mid-flight recovery route."""
        route = state["replanned_route"]
        if not route:
            state["safe"] = False
            state["message"] = "Cannot validate: no recovery route exists."
            state["trace"].append({
                "tool": "validate_recovery_route",
                "status": "FAILED",
                "detail": state["message"],
            })
            return json.dumps({"safe": False, "message": state["message"]})

        safe, msg = validate_path(
            path=route,
            start=current_position,
            goal=goal,
            obstacles=state["obstacles"],
            grid_size=grid_size,
            allow_diagonal=allow_diagonal,
        )
        state["safe"] = bool(safe)
        state["message"] = msg
        state["trace"].append({
            "tool": "validate_recovery_route",
            "status": "PASSED" if safe else "FAILED",
            "detail": msg,
        })
        return json.dumps({"safe": bool(safe), "message": msg})

    client = _build_client(api_key, model_id, base_url)
    recovery_agent = Agent(
        client=client,
        name="UAVSelfHealingAgent",
        instructions=(
            "You are an autonomous UAV mid-flight recovery agent.\n"
            "A sudden obstacle has appeared on the drone's active path.\n"
            "Execute this exact recovery loop:\n"
            "1. Call check_active_route_for_hazard to confirm the collision risk.\n"
            "2. Call update_obstacle_map to lock the hazard into the map.\n"
            "3. Call replan_from_current_position to compute a safe detour from the current UAV position.\n"
            "4. Call validate_recovery_route to independently verify the detour before resuming flight.\n"
            "5. Summarize the incident, the hazard coordinate, how many moves remain on the new detour, "
            "and confirm whether it passed safety validation."
        ),
        tools=[
            check_active_route_for_hazard,
            update_obstacle_map,
            replan_from_current_position,
            validate_recovery_route,
        ],
    )

    prompt = (
        f"ALERT: Mid-flight hazard detected at {new_hazard} while UAV is hovering at {current_position}.\n"
        f"Goal: {goal}\n"
        f"Original remaining route: {remaining_original_route}\n"
        f"Existing obstacles: {sorted(base_obstacles)}\n"
        f"Diagonal allowed: {allow_diagonal}\n"
        "Execute the self-healing recovery loop immediately."
    )

    response = await recovery_agent.run(prompt)
    agent_summary = response.text or ""

    # Safety fallback: verify Python actually completed the critical steps
    if state["replanned_route"] and not state["safe"]:
        validate_recovery_route()

    return {
        "route": state["replanned_route"] if state["safe"] else None,
        "safe": state["safe"],
        "message": state["message"],
        "agent_summary": agent_summary,
        "trace": state["trace"],
        "updated_obstacles": sorted(state["obstacles"]),
    }