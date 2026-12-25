# 🚁 Autonomous UAV Path Planning Using Agentic AI

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Microsoft Agent Framework](https://img.shields.io/badge/Microsoft_Agent_Framework-Orchestration-00A4EF?style=for-the-badge&logo=microsoft&logoColor=white)](https://github.com/microsoft/agent-framework)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-2D_Grid_Viz-11557C?style=for-the-badge)](https://matplotlib.org/)

An autonomous UAV mission-planning dashboard built with **Microsoft Agent Framework**, **Streamlit**, and **Matplotlib**. Unlike static point-to-point pathfinders, this system pairs an **AI Agent orchestration layer** with **deterministic Python verification tools** to deliver closed-loop mid-flight hazard detection, autonomous self-healing replanning, persistent obstacle memory, and a live tool-calling execution trace.

---

## 🎯 Why Agentic AI? (Static Solvers vs. Autonomous Mission Layer)

| Capability | Traditional Static Solver | Our Agentic AI System |
| :--- | :---: | :---: |
| **Point-to-Point Route Generation** | ✅ Yes | ✅ Yes (via deterministic tool) |
| **Independent Safety Validation** | ❌ Usually coupled | ✅ Separate tool-verified gate |
| **Mid-Flight Hazard Detection** | ❌ Fails / stops | ✅ Autonomous collision check |
| **Self-Healing Detour from Current Position** | ❌ Manual re-run | ✅ Closed-loop autonomous recovery |
| **Persistent Hazard State Memory** | ❌ Resets every run | ✅ Saved across planning cycles |
| **Live Decision & Tool-Calling Trace** | ❌ Black-box output | ✅ Full step-by-step UI trace |
| **Human-Readable Incident Reports** | ❌ None | ✅ Grounded in verified metrics |

---

## 🏗️ System Architecture

The core design principle is **Zero-Hallucination Hybrid Autonomy**: the LLM acts strictly as the *orchestrator, state manager, and explainer*, while deterministic Python modules handle all pathfinding math and safety validation.

```mermaid
flowchart TB
    subgraph UI["🖥️ Presentation Layer (app.py — Streamlit)"]
        A["Mission Config & Grid Inputs<br/>(Start, Goal, Obstacles, 4/8-Dir)"]
        B["2D Matplotlib Grid Map<br/>(Completed, Blocked, Detour, Hazards)"]
        C["Live Agent Tool-Calling Trace<br/>& Incident Report"]
    end

    subgraph AGENT["🧠 Agentic Orchestration Layer (planning_agent.py)"]
        D["Microsoft Agent Framework<br/>(OpenAIChatCompletionClient)"]
        E["UAVMissionPlanner Agent<br/>(Initial Mission)"]
        F["UAVSelfHealingAgent<br/>(Mid-Flight Recovery)"]
    end

    subgraph TOOLS["⚙️ Deterministic Python Tool Layer"]
        G["path_planner.py<br/>find_path()"]
        H["safety_validator.py<br/>validate_path()"]
        I["route_explainer.py<br/>compare_route_properties()<br/>analyze_alternative_routes()"]
    end

    A --> D
    D --> E
    D --> F
    E --> G & H & I
    F --> G & H
    G & H & I -->|"Verified Coordinates & Metrics"| D
    D --> B & C

    style UI fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    style AGENT fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,color:#e65100
    style TOOLS fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
```

---

## 🔄 Closed-Loop Workflows

### 1. Standard Mission Planning Workflow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI (app.py)
    participant Agent as UAVMissionPlanner
    participant Planner as path_planner.py
    participant Validator as safety_validator.py
    participant Explainer as route_explainer.py

    User->>UI: Configure Start, Goal & Obstacles
    UI->>Agent: plan_mission_with_agent()
    Agent->>Planner: 1. plan_uav_route()
    Planner-->>Agent: Candidate Route (x,y coordinates)
    Agent->>Validator: 2. validate_uav_route()
    Validator-->>Agent: Safety Status (PASSED / FAILED)
    Agent->>Explainer: 3. explain_uav_route()
    Explainer-->>Agent: Verified Metrics & Alternatives
    Agent-->>UI: Route + Tool Trace + Mission Summary
    UI-->>User: Render Validated Blue Route on 2D Grid
```

### 2. Mid-Flight Self-Healing Recovery Workflow

When a sudden obstacle spawns directly ahead of the hovering UAV, the agent executes a **4-step closed-loop recovery pipeline** without crashing or restarting from `(0, 0)`:

```mermaid
flowchart LR
    H["🚨 Sudden Hazard<br/>Spawns Ahead"] --> T1["Step 1:<br/>check_active_route_for_hazard()<br/>COLLISION_DETECTED"]
    T1 --> T2["Step 2:<br/>update_obstacle_map()<br/>Hazard Registered"]
    T2 --> T3["Step 3:<br/>replan_from_current_position()<br/>Detour Computed"]
    T3 --> T4["Step 4:<br/>validate_recovery_route()<br/>Safety PASSED"]
    T4 --> C["✅ Commit Combined Route<br/>(Completed + Detour)<br/>& Persist Hazard"]

    style H fill:#ffebee,stroke:#c62828,stroke-width:2px,color:#b71c1c
    style T1 fill:#fff8e1,stroke:#f9a825,stroke-width:2px,color:#f57f17
    style T2 fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    style T3 fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,color:#4a148c
    style T4 fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    style C fill:#c8e6c9,stroke:#1b5e20,stroke-width:2px,color:#1b5e20
```

---

## 🛠️ Engineering Challenges Faced & How We Solved Them

| # | Challenge / Problem | Root Cause | Solution Implemented |
| :-: | :--- | :--- | :--- |
| **1** | **LLM Coordinate Hallucinations** | Language models can invent invalid coordinates, skip obstacles, or claim an unsafe path is valid. | Adopted a **tool-delegated architecture**: the LLM only orchestrates tool calls, while deterministic Python (`path_planner.py` + `safety_validator.py`) computes and independently verifies every route before display. |
| **2** | **Framework Compatibility (`model_id` & `include` errors)** | Newer OpenAI-compatible client interfaces rejected legacy `model_id` and `include` parameters during initialization. | Migrated cleanly to `OpenAIChatCompletionClient` from `agent_framework.openai`, enabling seamless compatibility with OpenAI, Groq, Gemini, and other OpenAI-compatible APIs. |
| **3** | **Black-Box Agent Execution** | Recruiters and reviewers couldn't see *what* the agent actually did behind the scenes compared to a normal script. | Built a live **Agent Tool-Calling Trace** expander in Streamlit that records every tool call, status badge (`COLLISION_DETECTED`, `SUCCESS`, `PASSED`, `FAILED`), and exact diagnostic detail. |
| **4** | **Lost Hazards & Mismatched Routes After Replanning** | Clicking *"Plan and Validate Route"* after a mid-flight detour wiped the simulated hazard and recomputed a completely different path from `(0, 0)`. | Introduced `persistent_hazards` and route commitment (`completed_segment + detour[1:]`) in `st.session_state`. Re-validating preserves the exact committed path and transitions cleanly from the split recovery view to a single unified validated route avoiding all saved hazards. |
| **5** | **Mid-Flight vs. Pre-Flight Path Length Trade-off** | A mid-flight detour can be longer than a fresh pre-flight path because the UAV cannot teleport back to the start position. | Explicitly decoupled the **already-flown green segment** from the **orange self-healed detour** on the 2D grid, clearly illustrating real-world UAV kinematic constraints. |

---

## 📁 Project Structure

Only **6 files** are required to run and deploy this project:

```text
├── app.py                 # Streamlit dashboard, 2D Matplotlib grid, state management & UI
├── planning_agent.py      # Microsoft Agent Framework agents & closed-loop recovery tools
├── path_planner.py        # Deterministic grid pathfinding (4-dir / 8-dir diagonal)
├── safety_validator.py    # Independent route safety & collision verification
├── route_explainer.py     # Route metrics & alternative-route analysis
└── requirements.txt       # Minimal deployment dependencies
```

---

## 🚀 Getting Started

### 1. Clone & Install Dependencies
```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install -r requirements.txt
```

`requirements.txt`:
```text
streamlit
matplotlib
agent-framework-openai
```

### 2. Configure API Credentials
Set your OpenAI-compatible API keys as environment variables or inside `.streamlit/secrets.toml` (never commit secrets to GitHub):

```toml
OPENAI_API_KEY = "your_api_key_here"
LLM_MODEL_ID = "gpt-4o-mini"          # or your Groq / Gemini model ID
OPENAI_BASE_URL = "https://..."       # optional, for OpenAI-compatible endpoints
```

### 3. Run Locally
```bash
streamlit run app.py
```

---

## 🎮 How to Run the Self-Healing Demo

1. Set your **Start**, **Goal**, and **Obstacle coordinates** in the sidebar, then click **`Plan and Validate Route`**.
2. Scroll to **`Dynamic Re-Planning & Self-Healing Mid-Flight`**.
3. Move the slider to select the UAV's mid-flight position when a sudden hazard spawns on the very next waypoint ahead.
4. Click **`Simulate Hazard & Self-Heal`**.
   - **Map view:** Green solid (completed flight), blue diamond (current UAV position), gray dashed (blocked original path), red `X` (sudden hazard), orange solid (self-healed detour).
   - **Trace view:** Expand **`Self-Healing Recovery Trace`** to inspect the 4-step closed-loop execution.
5. Click **`Plan and Validate Route`** again *(without clearing saved hazards)* to switch cleanly to the **single unified solid blue `Validated Route`** from Start to Goal weaving around all obstacles and saved hazards.

---

## ☁️ Deployment (Streamlit Community Cloud)

1. Push the 6 project files above to a GitHub repository.
2. Connect the repository on [Streamlit Community Cloud](https://share.streamlit.io/).
3. Set the main file path to `app.py`.
4. Add `OPENAI_API_KEY`, `LLM_MODEL_ID`, and (optionally) `OPENAI_BASE_URL` in **App Settings → Secrets**.