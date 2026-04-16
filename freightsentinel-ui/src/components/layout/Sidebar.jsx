import { Home, Compass, Activity, Package, Settings, LogOut } from "lucide-react";

export default function Sidebar() {
  return (
    <aside className="w-20 lg:w-64 glass flex flex-col justify-between h-full py-6 transition-all duration-300 z-20 sticky top-0">
      <div className="flex flex-col items-center lg:items-start lg:px-8 space-y-10">
        <div className="text-accent font-bold text-sm lg:text-base tracking-wider uppercase mb-4 flex items-center gap-2">
          <Activity size={20} className="shrink-0" />
          <span className="hidden lg:block text-white">Freight<span className="text-accent">Sentinel</span></span>
        </div>

        <nav className="flex flex-col space-y-6 w-full">
          <NavItem icon={<Home size={24} />} label="Dashboard" active />
          <NavItem icon={<Compass size={24} />} label="Global Routes" />
          <NavItem icon={<Package size={24} />} label="Shipments" />
          <NavItem icon={<Activity size={24} />} label="Analytics" />
        </nav>
      </div>

      <div className="flex flex-col items-center lg:items-start lg:px-8 space-y-6 w-full">
        <NavItem icon={<Settings size={24} />} label="Settings" />
        <NavItem icon={<LogOut size={24} />} label="Log Out" />
      </div>
    </aside>
  );
}

function NavItem({ icon, label, active }) {
  return (
    <div
      className={`flex items-center gap-4 p-3 rounded-lg cursor-pointer transition-all duration-300 w-full hover:bg-white/10 ${
        active ? "bg-white/10 text-accent glow border border-accent/30" : "text-gray-400"
      }`}
    >
      <div className="flex justify-center w-8">{icon}</div>
      <span className="hidden lg:block font-medium">{label}</span>
    </div>
  );
}
