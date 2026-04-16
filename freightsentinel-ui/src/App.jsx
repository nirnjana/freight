import React, { useState, useEffect } from "react";
import DashboardLayout from "./components/layout/DashboardLayout";
import Globe from "./components/Globe";
import RiskMeter from "./components/RiskMeter";
import ShipmentTable from "./components/ShipmentTable";
import AnalyticsChart from "./components/AnalyticsChart";
import AgentTracePanel from "./components/AgentTracePanel";
import RecommendationPanel from "./components/RecommendationPanel";
import SimulationPanel from "./components/SimulationPanel";
import { ErrorBoundary } from "./components/ErrorBoundary";
import Login from "./components/Login";
import { fetchWithAuth } from "./utils/api";
import { motion } from "framer-motion";

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [weatherSeverity, setWeatherSeverity] = useState(20);
  const [portCongestion, setPortCongestion] = useState(40);
  const [etaDelay, setEtaDelay] = useState(1);
  const [riskScore, setRiskScore] = useState(0);
  const [activeShipmentId, setActiveShipmentId] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [shipments, setShipments] = useState([]);
  const [isShipmentsLoading, setIsShipmentsLoading] = useState(true);

  const loadShipments = async () => {
      try {
        const res = await fetchWithAuth("/shipments");
        if (res.ok) {
            const data = await res.json();
            const formatted = data.map(s => ({
                id: s.id,
                vessel: s.vessel_name,
                origin_port: s.origin_port,
                dest_port: s.dest_port,
                route: `${s.origin_port} -> ${s.dest_port}`,
                eta: new Date(s.eta).toLocaleDateString(),
                risk: s.risk_score || 0,
                status: s.status || "Pending"
            }));
            setShipments(formatted);
        }
      } catch (err) {
          console.error("Failed to fetch shipments:", err);
      } finally {
          setIsShipmentsLoading(false);
      }
  };

  useEffect(() => {
    if (isAuthenticated) {
        loadShipments();
        const interval = setInterval(loadShipments, 5000);
        return () => clearInterval(interval);
    }
  }, [isAuthenticated]);

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: { 
      opacity: 1,
      transition: { staggerChildren: 0.1 }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.5 } }
  };

  if (!isAuthenticated) {
    return <Login setAuth={setIsAuthenticated} />;
  }

  return (
    <div className="relative text-white font-sans selection:bg-accent selection:text-black h-screen overflow-hidden flex flex-col">
      <div className="stars"></div>
      
      <DashboardLayout>
        <motion.div 
          className="grid grid-cols-1 md:grid-cols-12 gap-6"
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          <motion.div className="md:col-span-8 lg:col-span-9 h-[400px] glass relative overflow-hidden flex flex-col pt-4" variants={itemVariants}>
             <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold absolute top-6 left-6 z-10 font-mono">
               Global Visibility
             </h3>
             <ErrorBoundary name="Globe">
               <Globe riskScore={riskScore} shipments={shipments} activeShipmentId={activeShipmentId} />
             </ErrorBoundary>
          </motion.div>
          
          <motion.div className="md:col-span-4 lg:col-span-3 h-[400px]" variants={itemVariants}>
            <ErrorBoundary name="RiskMeter">
              <RiskMeter score={riskScore} />
            </ErrorBoundary>
          </motion.div>

          <motion.div className="md:col-span-4 lg:col-span-4 min-h-[300px]" variants={itemVariants}>
            <ErrorBoundary name="SimulationPanel">
              <SimulationPanel 
                weatherSeverity={weatherSeverity} setWeatherSeverity={setWeatherSeverity}
                portCongestion={portCongestion} setPortCongestion={setPortCongestion}
                etaDelay={etaDelay} setEtaDelay={setEtaDelay}
                setActiveShipmentId={setActiveShipmentId}
              />
            </ErrorBoundary>
          </motion.div>

          <motion.div className="md:col-span-4 lg:col-span-4 min-h-[300px]" variants={itemVariants}>
            <ErrorBoundary name="AnalyticsChart">
              <AnalyticsChart riskScore={riskScore} />
            </ErrorBoundary>
          </motion.div>

          <motion.div className="md:col-span-4 lg:col-span-4 min-h-[300px]" variants={itemVariants}>
            <ErrorBoundary name="RecommendationPanel">
              <RecommendationPanel recommendations={recommendations} />
            </ErrorBoundary>
          </motion.div>

          <motion.div className="md:col-span-5 lg:col-span-4 h-[400px] min-h-0" variants={itemVariants}>
             <ErrorBoundary name="AgentTracePanel">
               <AgentTracePanel activeShipmentId={activeShipmentId} setRiskScore={setRiskScore} setRecommendations={setRecommendations} />
             </ErrorBoundary>
          </motion.div>

          <motion.div className="md:col-span-7 lg:col-span-8 h-[400px] min-h-0" variants={itemVariants}>
             <ErrorBoundary name="ShipmentTable">
               <ShipmentTable 
                 shipments={shipments} 
                 isLoading={isShipmentsLoading} 
                 activeShipmentId={activeShipmentId}
                 setActiveShipmentId={setActiveShipmentId} 
                 setRiskScore={setRiskScore}
                 setRecommendations={setRecommendations}
               />
             </ErrorBoundary>
          </motion.div>

        </motion.div>
      </DashboardLayout>
    </div>
  );
}

export default App;
