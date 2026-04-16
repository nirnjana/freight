import React, { useMemo } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function AnalyticsChart({ riskScore }) {
  // Generate a mock history curve that ends exactly at the current riskScore
  // We use useMemo but recalculate anytime riskScore changes for demonstration
  const data = useMemo(() => {
    const historical = [];
    let currentVal = Math.max(10, riskScore - 30); 
    for (let i = 0; i < 20; i++) {
        historical.push({
            time: `-${20 - i}m`,
            chance: currentVal
        });
        currentVal += (Math.random() * 10 - 4);
        if (currentVal < 5) currentVal = 5;
        if (currentVal > 95) currentVal = 95;
    }
    
    historical.push({ time: 'Now', chance: riskScore });
    return historical;
  }, [riskScore]);

  return (
    <div className="glass p-6 w-full h-full min-h-[250px] flex flex-col">
      <h3 className="text-gray-400 uppercase tracking-widest text-xs font-bold mb-4">Chance of Failure (Trend)</h3>
      <div className="flex-1 w-full relative">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
            <XAxis dataKey="time" stroke="#4b5563" fontSize={11} tickLine={false} />
            <YAxis stroke="#4b5563" fontSize={11} tickLine={false} axisLine={false} />
            <Tooltip 
              contentStyle={{ backgroundColor: '#001433', borderColor: 'rgba(0, 102, 255, 0.3)', borderRadius: '8px' }}
              itemStyle={{ color: '#0066FF' }}
            />
            <Line 
              type="monotone" 
              dataKey="chance" 
              stroke="#0066FF" 
              strokeWidth={3} 
              dot={false}
              activeDot={{ r: 6, fill: '#0066FF', borderColor: '#ffffff' }}
              style={{ filter: `drop-shadow(0 0 8px rgba(0,102,255,0.6))` }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
