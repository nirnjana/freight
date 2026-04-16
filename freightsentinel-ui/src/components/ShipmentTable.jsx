import React, { useState } from "react";
import { Filter, ChevronDown, RefreshCw } from "lucide-react";
import { fetchWithAuth } from "../utils/api";

export default function ShipmentTable({ shipments, isLoading, activeShipmentId, setActiveShipmentId, setRiskScore, setRecommendations }) {
  const [filterHighRisk, setFilterHighRisk] = useState(false);

  const handleRowClick = async (shipment) => {
      setActiveShipmentId(shipment.id);
      
      // If we are selecting a shipment that already has a risk_score in the db, we can visualize it immediately
      if (shipment.risk > 0) {
          setRiskScore(shipment.risk);
      }
      
      // We also trigger a rerun immediately so the Agent Trace begins natively.
      try {
          // Send rerun trigger safely (Trace Panel will render the stream)
          await fetchWithAuth(`/analyze/${shipment.id}/rerun`, { method: "POST" });
      } catch (err) {
          console.error(err);
      }
  };

  const getRiskColor = (risk) => {
    if (risk <= 40) return "bg-green-500/20 text-green-400 border border-green-500/50";
    if (risk <= 65) return "bg-yellow-500/20 text-yellow-400 border border-yellow-500/50";
    if (risk <= 80) return "bg-orange-500/20 text-orange-400 border border-orange-500/50";
    return "bg-red-500/20 text-red-400 border border-red-500/50 glow";
  };

  const filteredShipments = filterHighRisk 
    ? shipments.filter(s => s.risk >= 70)
    : shipments;

  return (
    <div className="glass p-6 w-full h-full flex flex-col">
      <div className="flex justify-between items-center mb-6">
        <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold flex items-center gap-3">
            Live Shipments {isLoading && <RefreshCw size={12} className="animate-spin text-accent" />}
        </h3>
        <button 
          onClick={() => setFilterHighRisk(!filterHighRisk)}
          className={`flex items-center gap-2 text-xs px-3 py-1.5 rounded-full transition-colors border ${
            filterHighRisk ? "bg-accent/20 text-accent border-accent/50 glow" : "bg-white/5 text-gray-300 border-white/10 hover:bg-white/10"
          }`}
        >
          <Filter size={14} />
          High Risk Only
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm whitespace-nowrap">
          <thead className="text-gray-500 font-medium border-b border-white/10">
            <tr>
              <th className="pb-3 pl-2">Vessel</th>
              <th className="pb-3">Route</th>
              <th className="pb-3">ETA</th>
              <th className="pb-3">Risk Score</th>
              <th className="pb-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5 text-gray-200">
            {filteredShipments.map((shipment) => (
              <tr 
                key={shipment.id} 
                onClick={() => handleRowClick(shipment)}
                className={`transition-colors cursor-pointer group border-b border-white/5 ${
                    activeShipmentId === shipment.id ? 'bg-accent/20 border-l-2 border-l-accent' : 'hover:bg-white/5'
                }`}
              >
                <td className="py-3 pl-2">
                  <span className="block font-medium">{shipment.vessel}</span>
                  <span className="text-xs text-gray-500">{shipment.id.substring(0, 8)}...</span>
                </td>
                <td className="py-3 text-gray-400">{shipment.route}</td>
                <td className="py-3">{shipment.eta}</td>
                <td className="py-3">
                  <span className={`px-2.5 py-1 rounded-md text-xs font-bold w-12 text-center inline-block ${getRiskColor(shipment.risk)}`}>
                    {shipment.risk}
                  </span>
                </td>
                <td className="py-3">
                  <span className="flex items-center gap-2">
                    <span className={`w-1.5 h-1.5 rounded-full ${shipment.risk >= 70 ? 'bg-red-500 animate-pulse' : 'bg-gray-400'}`}></span>
                    {shipment.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
