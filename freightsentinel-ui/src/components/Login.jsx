import React, { useState } from "react";
import { Activity, Lock, Mail, User, ArrowRight } from "lucide-react";
import { motion } from "framer-motion";

export default function Login({ setAuth }) {
  const [isRegister, setIsRegister] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
        const payload = {
            email: e.target[isRegister ? 1 : 0].value,
            password: e.target[isRegister ? 2 : 1].value
        };
        const response = await fetch("http://localhost:8000/api/v1/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (response.ok) {
            const data = await response.json();
            localStorage.setItem("fs_auth_token", data.access_token);
            setAuth(true);
        } else {
            console.error(await response.text());
            alert("Authentication failed! Verify credentials.");
        }
    } catch (err) {
        console.error("Login Error:", err);
    }
  };

  return (
    <div className="relative min-h-screen text-white flex justify-center items-center overflow-hidden font-sans">
      <div className="stars"></div>
      
      <motion.div 
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5 }}
        className="glass w-full max-w-md p-8 md:p-10 relative z-10 mx-4"
      >
        <div className="flex flex-col items-center mb-10">
          <div className="p-3 bg-white/5 rounded-2xl border border-white/10 glow mb-6">
            <Activity size={32} className="text-accent" />
          </div>
          <h2 className="text-2xl tracking-widest uppercase font-bold text-center">
             Freight<span className="text-accent">Sentinel</span>
          </h2>
          <p className="text-center text-gray-400 text-sm mt-2">
             AI-Powered Logistics Intelligence
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {isRegister && (
             <div className="flex items-center bg-black/40 rounded-lg px-4 py-3 border border-white/10 transition-all focus-within:border-accent">
               <User size={18} className="text-gray-500 mr-3 shrink-0" />
               <input
                 type="text"
                 placeholder="Full Name"
                 required
                 className="bg-transparent text-sm w-full outline-none text-white placeholder-gray-600"
               />
             </div>
          )}

          <div className="flex items-center bg-black/40 rounded-lg px-4 py-3 border border-white/10 transition-all focus-within:border-accent">
            <Mail size={18} className="text-gray-500 mr-3 shrink-0" />
            <input
              type="email"
              placeholder="Corporate Email"
              required
              className="bg-transparent text-sm w-full outline-none text-white placeholder-gray-600"
            />
          </div>

          <div className="flex items-center bg-black/40 rounded-lg px-4 py-3 border border-white/10 transition-all focus-within:border-accent">
            <Lock size={18} className="text-gray-500 mr-3 shrink-0" />
            <input
              type="password"
              placeholder="Password"
              required
              className="bg-transparent text-sm w-full outline-none text-white placeholder-gray-600"
            />
          </div>

          <button 
            type="submit"
            className="w-full bg-accent/20 hover:bg-accent/30 text-accent border border-accent/50 py-3 rounded-lg font-medium tracking-wide transition-all glow group flex justify-center items-center gap-2"
          >
            {isRegister ? "AUTHORIZE REGISTRATION" : "INITIATE LINK"}
            <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
          </button>
        </form>

        <div className="mt-8 text-center border-t border-white/10 pt-6">
          <p className="text-gray-400 text-sm">
            {isRegister ? "Already have access clearance?" : "Need network access?"}
            <button 
              onClick={() => setIsRegister(!isRegister)}
              className="ml-2 text-white hover:text-accent font-medium transition-colors border-b border-transparent hover:border-accent"
            >
              {isRegister ? "Sign In" : "Register"}
            </button>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
