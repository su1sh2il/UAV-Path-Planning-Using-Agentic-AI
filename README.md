<div align="center">

# 🚁 Autonomous UAV Path Planning Using Agentic AI

**Closed-Loop Autonomy • Mid-Flight Self-Healing • Zero-Hallucination Safety Validation**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Live_Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Microsoft Agent Framework](https://img.shields.io/badge/Microsoft_Agent_Framework-Agentic_AI-00A4EF?style=for-the-badge&logo=microsoft&logoColor=white)](https://github.com/microsoft/agent-framework)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-2D_Simulation-11557C?style=for-the-badge)](https://matplotlib.org/)

*An autonomous UAV mission-planning system that goes beyond static pathfinding—combining an AI agent orchestration layer with deterministic Python safety verification to detect mid-flight hazards, self-heal in real time, and explain every decision transparently.*

</div>

---

## ✨ What Makes This Project Stand Out?

Most path-planning projects stop at *"compute a line from A to B."* I designed this system to solve the **real-world autonomy gap**: what happens *after* takeoff when the environment changes, the drone is already mid-flight, and an LLM must never be trusted to guess coordinates?

| Capability | Static Pathfinding Script | My Agentic AI UAV System |
| :--- | :---: | :---: |
| **Route Computation** | ✅ Single static pass | ✅ Tool-delegated deterministic routing |
| **Independent Safety Gate** | ❌ Implicit | ✅ Separate `safety_validator.py` check |
| **Mid-Flight Hazard Reaction** | ❌ Crashes / stops | ✅ Autonomous 4-step self-healing loop |
| **Replanning from Current UAV Position** | ❌ Manual restart from `(0,0)` | ✅ Preserves completed flight & detours |
| **Persistent Hazard Memory** | ❌ Wiped on re-run | ✅ Saved across planning & validation runs |
| **Decision Transparency** | ❌ Black-box output | ✅ Live step-by-step **Tool-Calling Trace** |
| **Incident Reporting** | ❌ None | ✅ Verified natural-language recovery summary |

---

## 🏗️ Interactive System Architecture

Every arrow below represents a strict separation of responsibility: **the LLM orchestrates and explains; Python computes and verifies.**

```mermaid
flowchart TB
    subgraph L1["🖥️ 1. Interactive Control & Visualization Layer (app.py)"]
        direction LR
        U1["🎛️ Mission Controls<br/>Start • Goal • Obstacles<br/>4-Dir / 8-Dir Movement"]
        U2["🗺️ Live 2D Grid Map<br/>Green: Flown • Gray: Blocked<br/>Orange: Detour • Red X: Hazard"]
        U3["📋 Live Agent Trace<br/>Tool Calls • Status Badges<br/>Recovery Incident Report"]
    end

    subgraph L2["🧠 2. Agentic Orchestration Layer (planning_agent.py)"]
        direction LR
        A0["⚡ OpenAIChatCompletionClient<br/>(Microsoft Agent Framework)"]
        A1["🧭 UAVMissionPlanner<br/>Initial Plan → Validate → Explain"]
        A2["🛡️ UAVSelfHealingAgent<br/>Detect → Map → Replan → Verify"]
        A0 --> A1
        A0 --> A2
    end

    subgraph L3["⚙️ 3. Deterministic Verification & Tool Layer"]
        direction LR
        T1["📐 path_planner.py<br/>find_path()<br/>No LLM math"]
        T2["✅ safety_validator.py<br/>validate_path()<br/>Independent collision gate"]
        T3["📊 route_explainer.py<br/>compare_route_properties()<br/>analyze_alternative_routes()"]
    end

    U1 ==>|"Mission Inputs &<br/>Hazard Simulation Trigger"| A0
    A1 ==>|"Tool Call"| T1 & T2 & T3
    A2 ==>|"Closed-Loop Recovery"| T1 & T2
    T1 & T2 & T3 -.->|"Verified Coordinates<br/>& Safety Proof"| A0
    A0 ==>|"Committed Route + Trace<br/>+ Incident Summary"| U2 & U3

    classDef ui fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef agent fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,color:#e65100
    classDef tool fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    class U1,U2,U3 ui
    class A0,A1,A2 agent
    class T1,T2,T3 tool
```

---

## 🔄 End-to-End Autonomous Workflows

### Phase A: Initial Mission Planning

```mermaid
sequenceDiagram
    autonumber
    actor Operator
    participant UI as 🖥️ app.py (Streamlit)
    participant Agent as 🧭 UAVMissionPlanner
    participant Plan as 📐 path_planner.py
    participant Safe as ✅ safety_validator.py
    participant Exp as 📊 route_explainer.py

    Operator->>UI: Set Start, Goal & Obstacles → Click "Plan and Validate"
    UI->>Agent: plan_mission_with_agent()
    Agent->>Plan: plan_uav_route()
    Plan-->>Agent: Candidate (x, y) waypoints
    Agent->>Safe: validate_uav_route()
    Safe-->>Agent: PASSED / FAILED + diagnostics
    Agent->>Exp: explain_uav_route()
    Exp-->>Agent: Moves, turns & alternative routes
    Agent-->>UI: Validated Route + Live Trace + Summary
    UI-->>Operator: Renders solid blue route on 2D grid
```

### Phase B: Mid-Flight Hazard & Closed-Loop Self-Healing

```mermaid
flowchart LR
    S(["🚁 UAV Flying<br/>Active Route"]) ==> H["🚨 Sudden Hazard<br/>Spawns on Next Waypoint"]
    H ==> C1["1️⃣ check_active_route_for_hazard()<br/>Status: COLLISION_DETECTED"]
    C1 ==> C2["2️⃣ update_obstacle_map()<br/>Status: SUCCESS"]
    C2 ==> C3["3️⃣ replan_from_current_position()<br/>Detour: Current Pos → Goal"]
    C3 ==> C4["4️⃣ validate_recovery_route()<br/>Status: PASSED"]
    C4 ==> F["🎯 Commit Combined Route<br/>(Completed + Detour)<br/>& Save Hazard in State"]

    style S fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    style H fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#b71c1c
    style C1 fill:#fff8e1,stroke:#f9a825,stroke-width:2px,color:#e65100
    style C2 fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    style C3 fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,color:#4a148c
    style C4 fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    style F fill:#c8e6c9,stroke:#1b5e20,stroke-width:3px,color:#1b5e20
```

### 🗺️ Route State Transitions (What Happens in the UI)

```mermaid
stateDiagram-v2
    [*] --> Ready: Configure Start, Goal & Obstacles
    Ready --> ValidatedRoute: Click "Plan and Validate Route"
    ValidatedRoute --> RecoveryActive: Click "Simulate Hazard & Self-Heal"
    note right of RecoveryActive
        Shows live split incident view:
        • Green = completed flight
        • Gray dashed = blocked path
        • Red X = sudden hazard
        • Orange = self-healed detour
    end note
    RecoveryActive --> UnifiedFinalRoute: Click "Plan and Validate Route" (keeps saved hazard)
    note right of UnifiedFinalRoute
        Switches to clean solid blue line
        from Start → Goal weaving around
        all original obstacles + red X hazard
    end note
    UnifiedFinalRoute --> Ready: Click "Clear Saved Hazards" / "Reset"
```

---

## 💡 Challenges I Faced & How I Solved Them

Building this project taught me that the hardest part of Agentic AI isn't calling an LLM—it's making the system **reliable, stateful, and genuinely better than a deterministic script.** Here are the real challenges I encountered and how I engineered my way through each one:

1. **Preventing LLM Coordinate Hallucinations**
   - *Challenge I faced:* Language models can easily invent invalid grid coordinates, fly through obstacles, or claim a broken route is safe.
   - *How I solved it:* I stripped all pathfinding math away from the LLM. The agent is strictly an orchestrator that invokes deterministic Python tools (`path_planner.py` for route generation and `safety_validator.py` as an independent safety gate) before any route can appear on the map.

2. **Resolving Framework & API Client Errors (`model_id` and `include`)**
   - *Challenge I faced:* While integrating the Microsoft Agent Framework with OpenAI-compatible endpoints, I ran into initialization and field errors around `model_id` and `include`.
   - *How I solved it:* I refactored `planning_agent.py` to use `OpenAIChatCompletionClient` cleanly, making the entire app plug-and-play with OpenAI, Groq, Gemini, or any OpenAI-compatible API via environment variables / Streamlit secrets.

3. **Proving *Why* an Agent Is Needed (Not Just a Wrapper)**
   - *Challenge I faced:* Early on, having a separate manual/fast pathfinding mode made the agent feel optional—if a user enters exact coordinates, a static solver can already compute the path.
   - *How I solved it:* I removed Fast Mode entirely and built the **Mid-Flight Self-Healing Recovery Loop** (`UAVSelfHealingAgent`) paired with a live **Agent Tool-Calling Trace**. Now every user immediately sees autonomous collision detection, map updating, mid-flight replanning, and independent re-validation happening step by step.

4. **Lost Hazards & Inconsistent Routes After Replanning**
   - *Challenge I faced:* After the agent replanned a detour around a sudden mid-flight hazard, clicking *"Plan and Validate Route"* again wiped the hazard and computed a completely different route from `(0, 0)` instead of honoring the agent's committed path.
   - *How I solved it:* I added `persistent_hazards` and committed the combined flight path (`completed_segment + detour[1:]`) directly into `st.session_state`. When you click *"Plan and Validate Route"* afterward—without clearing saved hazards—it re-validates that exact route and transitions the map cleanly from the split recovery view to a single unified blue path avoiding both the original obstacles and the saved red `X` hazard.

5. **Explaining Why a Mid-Flight Detour Can Look Longer**
   - *Challenge I faced:* A mid-flight replanned path can be longer than a fresh route computed before takeoff, which looked confusing at first glance.
   - *How I solved it:* I realized the drone is already hovering mid-flight and cannot teleport back to `(0, 0)`. By visually separating the **already-flown green segment** from the **orange detour**, the dashboard makes the real-world kinematic constraint immediately clear.

---

## 📁 Project Structure

The entire project is cleanly organized into just **6 files**:

```text
├── app.py                 # Streamlit UI, 2D Matplotlib visualization & persistent state
├── planning_agent.py      # Microsoft Agent Framework agents & closed-loop recovery tools
├── path_planner.py        # Deterministic grid pathfinding (4-direction / 8-direction)
├── safety_validator.py    # Independent safety & collision verification gate
├── route_explainer.py     # Verified route metrics & alternative-route analysis
└── requirements.txt       # Minimal deployment dependencies
```

---

## 🚀 Run Locally

```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install -r requirements.txt
streamlit run app.py
```

`requirements.txt`:
```text
streamlit
matplotlib
agent-framework-openai
```

Configure your API credentials via environment variables or `.streamlit/secrets.toml` (never commit secrets to GitHub):

```toml
OPENAI_API_KEY = "your_api_key_here"
LLM_MODEL_ID = "gpt-4o-mini"          # or your Groq / Gemini model ID
OPENAI_BASE_URL = "https://..."       # optional, for OpenAI-compatible endpoints
```

---

## 🎮 Try the Self-Healing Demo

1. Choose **Start**, **Goal**, and **Obstacle coordinates** in the sidebar and click **`Plan and Validate Route`**.
2. Scroll to **`Dynamic Re-Planning & Self-Healing Mid-Flight`**.
3. Slide to pick the UAV's mid-flight position where a sudden hazard will spawn on the very next waypoint ahead.
4. Click **`Simulate Hazard & Self-Heal`** and watch the **4-step closed-loop recovery trace** execute live while the map plots the completed flight (green), blocked path (gray dashed), sudden hazard (red `X`), and self-healed detour (orange).
5. Click **`Plan and Validate Route`** again *(without clearing saved hazards)* to view the clean, unified **solid blue validated route** from Start to Goal weaving around every obstacle and saved hazard.

---

## ☁️ One-Click Cloud Deployment

Push the 6 files above to GitHub, connect the repo on [Streamlit Community Cloud](https://share.streamlit.io/), set the main file to `app.py`, and add `OPENAI_API_KEY`, `LLM_MODEL_ID`, and (optionally) `OPENAI_BASE_URL` under **App Settings → Secrets**.