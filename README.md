# 🚁 Agentic AI-Based UAV Path Planning with A* Optimization & Mid-Flight Self-Healing

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python" />
  <img src="https://img.shields.io/badge/LLM-OpenAI--Compatible-orange" />
  <img src="https://img.shields.io/badge/Agent%20Framework-Microsoft%20Agent%20Framework-green" />
  <img src="https://img.shields.io/badge/Frontend-Streamlit-red?logo=streamlit" />
  <img src="https://img.shields.io/badge/Algorithm-A%2A%20Search-blueviolet" />
  <img src="https://img.shields.io/badge/Visualization-Matplotlib-yellow?logo=plotly" />
</p>

---

[Live Demo](https://uav-path-planning-using-agentic-ai-kxyjxo4ma83pv47v7rfhmu.streamlit.app/) [![Open UAV Path Planner](https://img.shields.io/badge/%F0%9F%9A%80_Live_Demo-Open_UAV_Path_Planner-brightgreen?style=for-the-badge)](https://uav-path-planning-using-agentic-ai-kxyjxo4ma83pv47v7rfhmu.streamlit.app/)

---

An intelligent UAV path-planning system that combines **A* search, Agentic AI, independent safety validation, and dynamic mid-flight replanning** to navigate obstacle-filled environments.

The system plans a route from a starting point to a destination, validates the generated path, explains its measurable properties, and dynamically generates a detour when a sudden obstacle blocks the UAV's active route.

<p align="center">
  <strong>Plan → Validate → Explain → Monitor → Replan → Recover</strong>
</p>

---

## 📌 Project Overview

Traditional path-planning algorithms calculate a route based on obstacles known before a mission begins. However, during an actual mission, new obstacles may appear and make the existing route unsafe.

This project addresses that challenge through an **Agentic AI workflow** in which an AI agent coordinates specialized Python tools to plan, validate, explain, and recover a UAV mission.

The system uses deterministic algorithms for route computation and safety checks. The LLM coordinates the tools and generates explanations based on their results rather than independently inventing routes or safety metrics.

### Key Highlights

- **A* Path Planning:** Computes grid-based routes while prioritizing fewer moves and then fewer direction changes.
- **Agentic AI Orchestration:** Uses Microsoft Agent Framework to coordinate planning, validation, and explanation tools.
- **Independent Safety Validation:** Checks route coordinates, boundaries, obstacles, endpoints, and movement constraints.
- **Mid-Flight Self-Healing:** Detects a newly introduced hazard, updates the obstacle map, and calculates a detour from the UAV's current position.
- **Alternative Route Analysis:** Searches for up to three valid simple routes and compares their properties.
- **Explainable Route Planning:** Reports waypoints, moves, direction changes, movement types, and obstacle collisions.
- **Interactive Dashboard:** Visualizes the planned route, obstacles, UAV position, detected hazards, and recovery route.
- **Execution Trace:** Displays the agent's tool-calling sequence and the outcome of each operation.

---

## 🏗️ System Architecture

The architecture separates the user interface, AI orchestration, deterministic path-planning algorithms, safety validation, and route analysis.

```mermaid
flowchart TB
    U["👤 User"] --> UI["Streamlit Dashboard<br/>app.py"]

    UI --> PA["Agent Orchestration<br/>planning_agent.py"]

    PA --> AG["Microsoft Agent Framework<br/>UAV Mission Planner"]

    AG --> PP["A* Path Planner<br/>path_planner.py"]
    AG --> SV["Safety Validator<br/>safety_validator.py"]
    AG --> RE["Route Explainer &<br/>Alternative Route Analysis<br/>route_explainer.py"]

    PP --> AG
    SV --> AG
    RE --> AG

    AG --> UI

    UI --> V["Matplotlib Visualization"]
    UI --> MR["Mid-Flight Recovery Workflow"]

    MR --> RA["UAV Self-Healing Agent"]
    RA --> HC["Hazard Detection"]
    HC --> OM["Obstacle Map Update"]
    OM --> RP["A* Detour Replanning"]
    RP --> RV["Recovery Route Validation"]

    RV --> RA
    RA --> UI

    UI --> O["Validated Route /<br/>Recovery Status /<br/>Agent Execution Trace"]
```

### Architecture Components

| Component | Responsibility |
|---|---|
| `app.py` | User inputs, dashboard, visualization, mission execution, and recovery simulation |
| `planning_agent.py` | Agent creation, tool orchestration, mission planning, and recovery workflow |
| `path_planner.py` | A* search and route generation |
| `safety_validator.py` | Independent validation of generated routes |
| `route_explainer.py` | Route metrics, lower-bound comparison, and alternative-route analysis |

---

## 🔄 Mission Planning Workflow

The initial mission follows a controlled sequence. A route is not accepted by the application merely because the path planner returns one.

```mermaid
flowchart TD
    A(["Start Mission"]) --> B["Enter Start, Goal & Obstacles"]
    B --> C["Validate User Inputs"]
    C --> D{"Inputs Valid?"}

    D -- No --> E["Display Input Error"]
    E --> B

    D -- Yes --> F["Initialize UAV Mission Agent"]
    F --> G["Call A* Path Planner"]
    G --> H{"Route Found?"}

    H -- No --> I["Report No Available Route"]
    H -- Yes --> J["Independent Safety Validation"]

    J --> K{"Validation Passed?"}
    K -- No --> L["Reject Route"]
    K -- Yes --> M["Calculate Route Metrics"]

    M --> N["Analyze Alternative Routes"]
    N --> O["Generate Evidence-Based Explanation"]
    O --> P["Display Validated Route & Metrics"]
    P --> Q(["Mission Ready"])
```

### Route Optimization

The path planner uses a grid-based A* search algorithm.

Its optimization priorities are:

1. Minimize the total number of moves.
2. Among routes with the same number of moves, minimize direction changes.

The planner maintains the previous movement direction as part of its search state, allowing it to account for direction changes while exploring candidate routes.

**Movement modes:**

- Four-direction movement: up, down, left, and right.
- Eight-direction movement: four cardinal directions plus four diagonals.

| Movement mode | Heuristic |
|---|---|
| Four-direction | Manhattan distance |
| Eight-direction | Chebyshev distance |

Each move has a unit cost. The planner also restricts diagonal movement through a corner when both adjacent orthogonal cells are blocked.

---

## 🛡️ Mid-Flight Dynamic Replanning & Self-Healing

One of the main capabilities of this project is its ability to recover from a sudden obstacle appearing on the UAV's remaining route.

Instead of restarting the entire mission from the original starting point, the recovery agent calculates a new route from the UAV's current position to the original destination.

### Recovery Workflow

```mermaid
flowchart TD
    A(["UAV Following Validated Route"]) --> B["New Hazard Appears"]
    B --> C["Check Remaining Active Route"]
    C --> D{"Route Still Valid?"}

    D -- Yes --> E["No Detour Required"]
    D -- No --> F["Register Hazard in Obstacle Map"]

    F --> G["Get Current UAV Position"]
    G --> H["Run A* From Current Position"]
    H --> I{"Detour Found?"}

    I -- No --> J["Report Recovery Failure"]
    I -- Yes --> K["Independently Validate Detour"]

    K --> L{"Validation Passed?"}
    L -- No --> M["Reject Recovery Route"]
    L -- Yes --> N["Commit Validated Detour"]

    N --> O["Visualize Recovery Route"]
    O --> P(["Resume Mission Simulation"])
```

### Recovery Agent Tool Sequence

| Step | Tool | Purpose |
|---|---|---|
| 1 | `check_active_route_for_hazard` | Checks whether the remaining route is valid after introducing the new hazard |
| 2 | `update_obstacle_map` | Adds the new hazard to the obstacle set |
| 3 | `replan_from_current_position` | Calculates a new route from the UAV's current position |
| 4 | `validate_recovery_route` | Independently verifies the newly generated detour |

The recovery process also maintains an execution trace so that the user can inspect the sequence of operations and their outcomes.

---

## 📊 Route Analysis & Explainability

The system calculates route properties using Python rather than relying on the LLM to estimate them.

| Metric | Description |
|---|---|
| Waypoints | Total coordinates in the route |
| Total moves | Number of transitions between waypoints |
| Direction changes | Changes between consecutive movement vectors |
| Horizontal moves | Left/right movements |
| Vertical moves | Up/down movements |
| Diagonal moves | Diagonal transitions |
| Obstacle collisions | Route waypoints overlapping obstacles |

### Alternative Route Analysis

The project includes a separate route-analysis module that searches for up to three valid simple routes.

Routes are prioritized using:

1. Estimated total moves.
2. Moves completed so far.
3. Direction changes.

The search has a configurable expansion budget. Its result reports whether the search queue was exhausted, so the application does not incorrectly describe an incomplete candidate search as exhaustive.

### Explainable Optimization

The application compares the selected route with a theoretical lower bound:

- Manhattan lower bound for four-direction movement.
- Chebyshev lower bound for eight-direction movement.

When the route reaches the applicable lower bound, it is a shortest possible route under the selected unit-cost movement model. When it exceeds the lower bound, obstacles may require a detour, and alternative-route analysis provides additional context.

---

## 🧠 Challenges Faced & How I Solved Them

The biggest challenge was moving beyond a fragile LLM wrapper to a reliable, stateful autonomous system. Building an agent that could call tools was only the first step; making its decisions consistent, verifiable, and persistent across a complete recovery workflow required additional engineering.

### 1. Preventing LLM Coordinate Hallucinations

**Challenge:**  
An LLM can generate plausible-looking coordinates or route descriptions that are not actually valid. Relying on the model itself for pathfinding or safety decisions would make the system difficult to trust.

**How I solved it:**
- Delegated all route computation to a deterministic Python A* implementation.
- Implemented a separate safety validator to verify the generated route.
- Used Microsoft Agent Framework to coordinate these specialized tools.
- Enforced the sequence: plan → validate → explain.
- Restricted explanations to calculated tool results instead of allowing the LLM to invent coordinates or metrics.

**Outcome:**  
The LLM acts as an orchestrator rather than the authority for route computation and safety validation.

### 2. Maintaining State During Mid-Flight Recovery

**Challenge:**  
When a new obstacle appears, the system must preserve the UAV's current position, updated obstacle map, completed flight segment, and newly calculated detour. Without consistent state management, a subsequent interaction or rerun could lose recovery information or overwrite the committed route.

**How I solved it:**
- Used Streamlit's `st.session_state` to persist mission and recovery information across dashboard reruns.
- Stored newly detected hazards in persistent session state so they remain part of the obstacle map.
- Maintained the completed route segment, blocked original segment, current UAV position, and recovery detour separately.
- Added a revalidation step before switching from the recovery overlay to the unified committed route.
- Ensured that the committed detour is checked against the updated obstacle map before it is displayed as the accepted route.

**Outcome:**  
The dashboard maintains a consistent recovery state across interactions, allowing the user to inspect the completed segment and the new detour without losing the mission context.

### 3. Making Autonomous Decisions Transparent

**Challenge:**  
A system that simply displays a final route does not show whether the agent actually performed the required operations or in which order they were executed. This makes debugging and demonstrating agentic behavior difficult.

**How I solved it:**
- Implemented a tool-calling trace in the planning and recovery agents.
- Recorded each tool's name, execution status, and descriptive result.
- Added explicit success and failure states for planning, hazard detection, obstacle updates, and route validation.
- Displayed the execution trace directly in the Streamlit dashboard.

**Outcome:**  
Users can inspect the agent's execution sequence step by step and verify how the system reached its planning and recovery decisions.

### Engineering Takeaway

These challenges helped shape the project around a central design principle:

**Use the LLM for orchestration and communication, but use deterministic Python tools for decisions that require computational correctness and independent verification.**

---

## 🖥️ Interactive Dashboard

The Streamlit application provides an interactive environment for testing mission planning and recovery scenarios.

### Dashboard Capabilities

- Select the UAV's starting and destination coordinates.
- Configure obstacles through coordinate inputs.
- Enable or disable diagonal movement.
- Generate and validate a mission route.
- View the route on a two-dimensional grid.
- Inspect route metrics and agent execution traces.
- Simulate UAV progress along its route.
- Introduce a sudden hazard on the remaining route.
- Generate and validate a recovery detour.
- Visualize the completed flight segment, blocked original route, current UAV position, hazard, and recovery path.

### Visualization Legend

| Visual element | Meaning |
|---|---|
| Green cell | Starting position |
| Red cell | Destination |
| Black cell | Original obstacle |
| Blue route | Validated planned route |
| Blue diamond | Current UAV position |
| Crimson X | Newly detected hazard |
| Gray dashed line | Blocked portion of original route |
| Dark orange route | Recovery detour |
| Green route segment | Completed flight segment |

---

## 🧰 Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Path Planning | A* Search Algorithm |
| AI Agent Framework | Microsoft Agent Framework |
| LLM Integration | OpenAI-compatible Chat Completion API |
| Frontend | Streamlit |
| Visualization | Matplotlib |
| Route Validation | Custom Python validation logic |
| Route Analysis | Custom heuristic-based alternative-route search |
| Asynchronous Execution | Python `asyncio` |
| Configuration | Environment Variables / Streamlit Secrets |

---

## 📁 Project Structure

```text
UAV-Path-Planning/
│
├── app.py
│
├── planning_agent.py
│
├── path_planner.py
│
├── safety_validator.py
│
├── route_explainer.py
│
├── requirements.txt
│
├── .env.example
│
├── .gitignore
│
└── README.md
```

### File Responsibilities

| File | Responsibility |
|---|---|
| `app.py` | Streamlit dashboard, user inputs, visualization, mission execution, and recovery simulation |
| `planning_agent.py` | Agent creation, tool orchestration, mission planning, and recovery workflow |
| `path_planner.py` | A* search, movement modes, and route generation |
| `safety_validator.py` | Independent validation of generated routes |
| `route_explainer.py` | Route metrics, lower-bound comparison, and alternative-route analysis |

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/UAV-Path-Planning.git

cd UAV-Path-Planning
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

The project requires the packages used by the application, including Streamlit, Matplotlib, and Microsoft Agent Framework. Ensure the installed Agent Framework distribution supports the imports used in the source code.

### 4. Configure API Credentials

Create a `.env` file or configure Streamlit secrets.

```env
OPENAI_API_KEY=your_api_key
LLM_MODEL_ID=gpt-4o-mini
OPENAI_BASE_URL=
```

- `OPENAI_API_KEY`: API credential for the selected LLM provider.
- `LLM_MODEL_ID`: Model identifier. Defaults to `gpt-4o-mini`.
- `OPENAI_BASE_URL`: Optional endpoint for an OpenAI-compatible provider.

For Streamlit deployment, configure these values through the application's secrets settings.

**Security:** Never commit API keys, `.env` files, or private credentials to GitHub.

### 5. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access the dashboard.

---

## 🔐 Safety & Reliability Design

The project follows a separation-of-responsibilities approach:

- The A* algorithm generates candidate routes.
- The safety validator independently checks route validity.
- The agent coordinates the required tools in the intended order.
- Route metrics are computed deterministically in Python.
- The recovery route is checked before it is returned as safe.
- The dashboard performs an additional validation before accepting an initial candidate route.

The LLM is not treated as the source of truth for coordinates, route metrics, or safety decisions.

---

## ⚠️ Current Scope & Limitations

This project currently demonstrates UAV path planning in a simulated two-dimensional grid environment.

- The dashboard uses a configurable grid, with the current application configured for a 10 × 10 grid.
- Obstacles and new hazards are introduced through the simulation interface.
- The UAV's position is simulated using route waypoints.
- The system does not currently connect to a physical UAV, flight controller, GPS, camera, or live obstacle-detection sensor.
- The safety validator checks the represented grid path and movement constraints; it is not a substitute for real-world flight safety certification.
- Alternative-route analysis is bounded by its configured route and expansion limits. An incomplete search may leave additional candidate routes unexplored.

---

## 🚀 Future Improvements

- Integrate real-time obstacle detection using computer vision.
- Connect the planner to UAV telemetry and GPS data.
- Extend the grid-based environment to continuous two-dimensional or three-dimensional navigation.
- Introduce dynamic obstacle tracking and prediction.
- Explore energy-aware and time-aware route optimization.
- Incorporate battery constraints and flight endurance into mission planning.
- Evaluate the planning approach using larger maps and more complex obstacle configurations.
- Integrate a realistic UAV simulator for hardware-independent flight testing.

---

## 🎯 Project Objective

The goal is to move beyond static path planning toward an intelligent, explainable, and adaptive UAV navigation system.

By combining classical search algorithms with Agentic AI orchestration and independent safety validation, the project demonstrates how specialized AI agents can coordinate deterministic tools to support mission planning and dynamic recovery.

**The central idea: A UAV should not only find a route before takeoff; it should also be able to respond intelligently when its planned route becomes unavailable.**

---

## 👨‍💻 Author

**Sushil Kumar**

M.Tech — Operations Research & Data Analytics  
Indian Institute of Technology (IIT) Kharagpur

**Areas of Interest:** Artificial Intelligence · Machine Learning · Operations Research · Autonomous Systems · Robotics
