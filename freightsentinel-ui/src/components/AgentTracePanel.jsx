import React, { useState, useEffect, useRef } from "react";
import { Terminal } from "lucide-react";
import { fetchWithAuth, API_BASE_URL } from "../utils/api";

export default function AgentTracePanel({ activeShipmentId, setRiskScore, setRecommendations }) {
  const [logs, setLogs] = useState(["Waiting for agent activation..."]);
  const logEndRef = useRef(null);

  useEffect(() => {
    if (logEndRef.current) {
        logEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  useEffect(() => {
    if (!activeShipmentId) return;

    setLogs(["Connecting to Agent Stream..."]);
    let isMounted = true;
    let reader = null;

    async function connectStream() {
      try {
        const response = await fetchWithAuth(`/analyze/${activeShipmentId}/stream`);
        if (!response.body) throw new Error("No readable stream available.");
        
        reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        let buffer = "";
        while (isMounted) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          
          // Parse Server-Sent Events (NDJSON)
          let eolIndex;
          while ((eolIndex = buffer.indexOf('\n\n')) >= 0) {
            const chunk = buffer.slice(0, eolIndex).trim();
            buffer = buffer.slice(eolIndex + 2);
            
            if (chunk.startsWith("data:")) {
               try {
                 const data = JSON.parse(chunk.substring(5).trim());
                 if (data.type === "START") {
                    setLogs(prev => [...prev, "System: " + data.message]);
                 } else if (data.type === "TRACE_STEP") {
                    setLogs(prev => [...prev, `[${data.step_type}] ${data.content}`]);
                 } else if (data.type === "FINAL") {
                    setLogs(prev => [...prev, "System: " + data.message]);
                    if (data.risk_score !== undefined && setRiskScore) {
                        setRiskScore(data.risk_score);
                        setLogs(prev => [...prev, `Final Risk Multiplier updated to ${data.risk_score}`]);
                    }
                    if (data.recommendations && setRecommendations) {
                        setRecommendations(data.recommendations);
                    }
                 } else if (data.type === "ERROR") {
                    setLogs(prev => [...prev, "[ERROR] " + data.error]);
                 }
               } catch (e) {
                 console.error("SSE parse error", e, chunk);
               }
            }
          }
        }
      } catch (err) {
        console.error("Stream disconnect:", err);
        if (isMounted) setLogs(prev => [...prev, "Stream connection lost."]);
      }
    }

    connectStream();

    return () => {
      isMounted = false;
      if (reader) reader.cancel();
    };
  }, [activeShipmentId, setRiskScore]);

  return (
    <div className="glass p-6 w-full h-full min-h-[300px] flex flex-col font-mono overflow-hidden">
      <div className="flex items-center gap-2 mb-4 text-accent border-b border-white/10 pb-2 shrink-0">
        <Terminal size={16} />
        <h3 className="uppercase tracking-widest text-xs font-bold">AI Trace Feed</h3>
      </div>
      
      <div className="flex-1 overflow-y-auto min-h-0 w-full space-y-2 pr-2 text-sm text-gray-400 custom-scrollbar">
        {logs.filter(Boolean).map((log, index) => (
          <div key={index} className="animate-fade-in flex">
             <span className="text-gray-600 mr-3 shrink-0">{`>`}</span>
             <span className={
                 log?.includes?.('ERROR') || log?.includes?.('increased') ? 'text-orange-400' :
                 log?.includes?.('System:') || log?.includes?.('Final') ? 'text-accent glow' : 'text-green-400'
             }>
                 {log}
             </span>
          </div>
        ))}
        {logs.length > 1 && !logs[logs.length-1]?.includes("Final") && !logs[logs.length-1]?.includes("ERROR") && (
            <div className="flex animate-pulse">
                <span className="text-gray-600 mr-3">{`>`}</span>
                <div className="w-2 h-4 bg-accent/70 mt-1"></div>
            </div>
        )}
        <div ref={logEndRef} />
      </div>
    </div>
  );
}
