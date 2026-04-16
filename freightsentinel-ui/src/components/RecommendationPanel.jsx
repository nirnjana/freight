import React from "react";
import { Navigation, Clock, MessageSquareWarning, ShieldCheck } from "lucide-react";

export default function RecommendationPanel({ recommendations = [] }) {
  const getIcon = (type) => {
    switch (type) {
        case "REROUTE": return <Navigation size={20} />;
        case "EXPEDITE": return <Clock size={20} />;
        case "NOTIFY_CUSTOMER": return <MessageSquareWarning size={20} />;
        default: return <ShieldCheck size={20} />;
    }
  };

  const getColor = (type) => {
      switch (type) {
        case "REROUTE": return "text-accent";
        case "EXPEDITE": return "text-green-400";
        case "NOTIFY_CUSTOMER": return "text-yellow-400";
        default: return "text-white";
      }
  };

  return (
    <div className="glass p-6 w-full h-full">
      <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold mb-4">AI Recommendations</h3>
      <div className="flex flex-col gap-4">
        {recommendations.length === 0 ? (
            <div className="text-center text-sm text-gray-500 py-6 italic border border-white/5 rounded-lg">
                Waiting for AI mitigation strategies...
            </div>
        ) : recommendations.map((rec, i) => (
          <div key={i} className="bg-white/5 border border-white/10 p-4 rounded-lg flex items-center justify-between hover:bg-white/10 transition-colors shadow-lg cursor-pointer group">
            <div className="flex items-center gap-4">
              <div className={`p-2 rounded-full bg-white/5 border border-white/10 group-hover:scale-110 transition-transform ${getColor(rec.action_type)}`}>
                {getIcon(rec.action_type)}
              </div>
              <div>
                <h4 className="text-sm font-semibold text-white">{rec.action_type.replace('_', ' ')}</h4>
                <p className="text-xs text-gray-400 mt-1">{rec.reason}</p>
                {rec.cost_delta_usd > 0 && (
                    <p className="text-xs text-red-400 mt-1 mt-1 font-mono">Cost: ${rec.cost_delta_usd.toLocaleString()}</p>
                )}
              </div>
            </div>
            <button className="text-xs px-4 py-2 border border-accent/30 text-accent rounded hover:bg-accent/10 hover:border-accent/60 transition-colors hidden sm:block shrink-0 glow">
              Execute
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
