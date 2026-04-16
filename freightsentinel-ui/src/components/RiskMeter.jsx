import React from "react";
import { CircularProgressbar, buildStyles } from "react-circular-progressbar";
import "react-circular-progressbar/dist/styles.css";

export default function RiskMeter({ score }) {
  const getRiskColor = () => {
    if (score <= 40) return "#22c55e"; // Green
    if (score <= 65) return "#eab308"; // Yellow
    if (score <= 80) return "#f97316"; // Orange
    return "#ef4444"; // Red
  };

  const getRiskLabel = () => {
    if (score <= 40) return "LOW RISK";
    if (score <= 65) return "MODERATE RISK";
    if (score <= 80) return "ELEVATED RISK";
    return "HIGH RISK";
  };

  const color = getRiskColor();

  return (
    <div className="flex flex-col items-center justify-center p-6 glass relative w-full h-full min-h-[300px]">
      <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold absolute top-6 left-6">
        Current Risk Level
      </h3>
      
      <div 
        className="w-48 h-48 transition-all duration-500 ease-out"
        style={{ filter: `drop-shadow(0 0 10px ${color}40)` }}
      >
        <CircularProgressbar
          value={score}
          text={`${Math.round(score)}`}
          strokeWidth={8}
          styles={buildStyles({
            pathColor: color,
            textColor: 'white',
            trailColor: 'rgba(255,255,255,0.05)',
            pathTransitionDuration: 0.5,
          })}
        />
      </div>

      <div className="mt-8 text-center animate-pulse-slow">
        <p className="text-xl font-bold tracking-widest" style={{ color }}>
          {getRiskLabel()}
        </p>
      </div>
    </div>
  );
}
