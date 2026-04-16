import { Search, Bell, User } from "lucide-react";

export default function Topbar() {
  return (
    <header className="glass px-6 py-4 flex justify-between items-center z-10 relative gap-6">
      <div className="flex items-center bg-black/40 rounded-full px-4 py-2 border border-white/10 flex-1 max-w-2xl transition-all focus-within:border-accent">
        <Search size={18} className="text-gray-400 mr-2" />
        <input
          type="text"
          placeholder="Search vessel, port, or tracking ID..."
          className="bg-transparent text-sm text-white placeholder-gray-500 outline-none w-full"
        />
      </div>

      <div className="flex items-center gap-6">
        <button className="relative text-gray-300 hover:text-white transition-colors">
          <Bell size={24} />
          <span className="absolute top-0 right-0 w-2.5 h-2.5 bg-red-500 rounded-full animate-pulse blur-[1px]"></span>
          <span className="absolute top-0 right-0 w-2 h-2 bg-red-500 rounded-full"></span>
        </button>
        <div className="flex items-center gap-3 bg-white/5 rounded-full pl-2 pr-4 py-1.5 border border-white/10 cursor-pointer hover:bg-white/10 transition-colors">
          <div className="bg-gray-700 p-1 rounded-full">
            <User size={20} className="text-white" />
          </div>
          <span className="text-sm font-medium hidden sm:block">Admin</span>
        </div>
      </div>
    </header>
  );
}
