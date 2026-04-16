import React, { useState } from "react";
import { SlidersHorizontal, Cpu } from "lucide-react";
import { fetchWithAuth } from "../utils/api";

export default function SimulationPanel({
  weatherSeverity, setWeatherSeverity,
  portCongestion, setPortCongestion,
  etaDelay, setEtaDelay,
  setActiveShipmentId
}) {
  const [isDeploying, setIsDeploying] = useState(false);

  const initiateAnalysis = async () => {
    setIsDeploying(true);
    try {
      // Hardcoded shipment payload for demo
      const payload = {
        vessel_name: "EVER GIVEN",
        vessel_imo: "9811000",
        origin_port: "CNSHA",
        dest_port: "AEJEA", // Routes to Jebel Ali (has active sandstorm + strike in simulation tools)
        cargo_type: "Heavy Machinery",
        cargo_value_usd: 250000,
        eta: new Date(Date.now() + 86400000 * 5).toISOString()
      };

      const response = await fetchWithAuth("/shipments/analyze", {
        method: "POST",
        body: JSON.stringify(payload)
      });
      
      if (response.ok) {
        const data = await response.json();
        setActiveShipmentId(data.shipment_id);
      } else {
        alert("Failed to initiate analysis.");
      }
    } catch (err) {
      console.error(err);
    }
    setIsDeploying(false);
  };

  return (
    <div className="glass p-6 w-full h-full flex flex-col">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold flex items-center gap-2">
          <SlidersHorizontal size={14} /> Mission Simulation
        </h3>
        <span className="text-xs text-accent border border-accent/30 bg-accent/10 px-2 py-1 rounded glow">
          LIVE
        </span>
      </div>

      <div className="flex flex-col gap-6 flex-1 justify-center">
        <button 
            onClick={initiateAnalysis}
            disabled={isDeploying}
            className="w-full bg-accent/20 hover:bg-accent/30 text-accent border border-accent/50 py-4 rounded-lg font-bold tracking-widest uppercase transition-all glow flex justify-center items-center gap-3 disabled:opacity-50"
        >
            <Cpu size={20} className={isDeploying ? "animate-pulse" : ""} />
            {isDeploying ? "Deploying Agent..." : "Initiate AI Analysis"}
        </button>

        <SliderControl 
          label="Weather Severity Override" 
          value={weatherSeverity} 
          setValue={setWeatherSeverity} 
          min={0} max={100} 
        />
        <SliderControl 
          label="Port Congestion Override" 
          value={portCongestion} 
          setValue={setPortCongestion} 
          min={0} max={100} 
        />
      </div>
    </div>
  );
}

function SliderControl({ label, value, setValue, min, max }) {
  return (
    <div className="flex flex-col gap-2 opacity-30 pointer-events-none cursor-not-allowed">
      <div className="flex justify-between text-sm">
        <span className="text-gray-300">{label}</span>
        <span className="text-accent font-mono">{value}</span>
      </div>
      <input 
        type="range" 
        min={min} 
        max={max} 
        value={value} 
        onChange={(e) => setValue(Number(e.target.value))}
        className="w-full h-1.5 bg-[#99C2FF]/20 rounded-lg accent-[#0066FF]"
      />
    </div>
  );
}
