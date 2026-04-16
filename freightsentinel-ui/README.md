# 🌍 FreightSentinel: AI Shipment Risk Intelligence

FreightSentinel is a proactive AI-powered logistics intelligence system that predicts shipment delays before they happen and explains them in real-time within a premium "Mission Control" visualization interface.

## ❗ Problem Statement
Traditional logistics tracking systems are fundamentally **reactive**. They only inform supply chain operators about a delay *after* it has already happened. Shippers lose billions annually due to unforeseen weather anomalies, sudden port congestion, and route disruptions because they lack granular, predictive visibility into their supply chains. 

## 💡 Solution
FreightSentinel flips the script from reactive tracking to **proactive intelligence**. By monitoring overlapping streams of constraints—such as global weather severity and port congestion queues—our AI platform calculates a dynamic "Chance of Failure".

The dashboard serves as an interactive "War Room", featuring:
- **Global 3D Visibility**: A live rotating view of global logistics.
- **Actionable AI Recommendations**: Pre-calculated alternative routes and actions.
- **Real-Time Risk Meter**: A live aggregate of all delay factors consolidated into a 0-100 gauge.
- **Agent Trace Logs**: Complete transparency into the decisions the AI is taking behind the scenes.

## 🛠️ Tech Stack
- **Core Framework**: React 18, utilizing Vite for lightning-fast HMR and building.
- **Styling Architecture**: Tailwind CSS (glassmorphism UI, custom palettes), Framer Motion for sequential animations.
- **3D Rendering**: Three.js, `@react-three/fiber`, and `@react-three/drei` for the interactive Earth globe.
- **Data Visualization**: Recharts for dynamic time-series analytics and `react-circular-progressbar` for gauges.
- **Iconography**: Lucide React.

## 🚀 How to Run Locally

You need Node.js installed on your machine.

1. **Clone/Navigate** to the project directory:
   ```bash
   cd freightsentinel-ui
   ```
2. **Install Dependencies**:
   ```bash
   npm install
   ```
3. **Start the Development Server**:
   ```bash
   npm run dev
   ```
4. **Access the App**:
   Open `http://localhost:5173/` in your browser. (Click the *Initiate Link* auth button to enter the main dashboard).

## 🏗️ Model-View-Control (MVC) Architecture inside React

While React itself is essentially a "View" library, FreightSentinel implements an MVC-like logical separation to keep the code modular and scalable:

### 1. View (The Presentation Layer)
The UI comprises stateless, modular presentation components that blindly render the props passed to them and animate on layout changes.
- `Globe.jsx` (3D Data Representation)
- `RiskMeter.jsx` (Gauge Metrics)
- `AgentTracePanel.jsx` (Log execution)
- `ShipmentTable.jsx` (List representation)

### 2. Controller (The Logic Layer)
In modern React, controllers are modeled using Hooks and container components. The root `App.jsx` handles core logic:
- `App.jsx` stores the simulation bindings and listens to the interactive `SimulationPanel.jsx` (acting as user control inputs).
- `useEffect` blocks within the components handle side effects, such as streaming the mock AI Agent text nodes or generating real-time charting coordinates.

### 3. Model (The State & Data Layer)
- **Local Application State**: The simulated variables (`weatherSeverity`, `portCongestion`, `etaDelay`) represent the mutable system model.
- **Derived Model Logic**: A central mathematical model translates these distinct variables into the single, weighted `riskScore` output, ensuring a single source of truth across the entire platform. 
- **Mock Data Layer**: Static references like `DUMMY_SHIPMENTS` simulate an eventual remote database/backend JSON model integration.
