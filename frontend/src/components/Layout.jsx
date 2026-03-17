import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Radio, Activity, Award, Menu, Shield, Truck, Wallet, LogOut, User, Settings, AlertTriangle, Zap } from 'lucide-react';
import clsx from 'clsx';

const SidebarItem = ({ icon: Icon, label, to, active, badge }) => (
    <Link
        to={to}
        className={clsx(
            "flex items-center gap-3 px-4 py-3 rounded-xl transition-all",
            active
                ? "bg-blue-600 text-white shadow-lg shadow-blue-500/25"
                : "text-gray-400 hover:bg-white/5 hover:text-white"
        )}
    >
        <Icon size={20} />
        <span className="font-medium">{label}</span>
        {badge && (
            <span className="ml-auto text-xs px-2 py-0.5 bg-blue-500 text-white rounded-full">{badge}</span>
        )}
    </Link>
);

export default function Layout({ children }) {
    const location = useLocation();
    const navigate = useNavigate();

    // Get user from localStorage
    const user = JSON.parse(localStorage.getItem('civic_user') || '{}');

    const handleLogout = () => {
        localStorage.removeItem('civic_token');
        localStorage.removeItem('civic_user');
        navigate('/login');
    };

    return (
        <div className="min-h-screen bg-gray-900 flex text-gray-100 font-sans">
            {/* Sidebar */}
            <aside className="w-64 border-r border-gray-800 p-6 flex flex-col gap-6 fixed h-full bg-gray-900/95 backdrop-blur-sm">
                <div className="flex items-center gap-3 px-2">
                    <Shield className="text-blue-400" size={32} />
                    <div>
                        <h1 className="font-bold text-xl tracking-tight">Civic Pulse</h1>
                        <p className="text-xs text-blue-400 font-mono">V5.0 ROUND 2</p>
                    </div>
                </div>

                <nav className="flex flex-col gap-2">
                    <SidebarItem icon={Activity} label="Sentinel AI" to="/" active={location.pathname === '/'} />
                    <SidebarItem icon={Truck} label="Live Fleet Map" to="/maps/live" active={location.pathname === '/maps/live'} />
                    <SidebarItem icon={Radio} label="Beacon Nudge" to="/console" active={location.pathname === '/console'} />
                    <SidebarItem icon={LayoutDashboard} label="Impact Analytics" to="/impact" active={location.pathname === '/impact'} />
                    <SidebarItem icon={Award} label="Flywheel" to="/flywheel" active={location.pathname === '/flywheel'} />
                    <SidebarItem icon={Wallet} label="Driver Score" to="/driver/credit" active={location.pathname === '/driver/credit'} />
                    <SidebarItem icon={Menu} label="Reviews Hub" to="/reviews/accessible" active={location.pathname === '/reviews/accessible'} />

                    {/* Round 2 Features */}
                    <div className="mt-4 pt-4 border-t border-gray-800">
                        <p className="text-xs text-gray-500 px-4 mb-2 font-semibold uppercase">Round 2</p>
                        <SidebarItem icon={Settings} label="Digital Twin" to="/digital-twin" active={location.pathname === '/digital-twin'} badge="NEW" />
                        <SidebarItem icon={AlertTriangle} label="Crisis Prediction" to="/crisis" active={location.pathname === '/crisis'} badge="NEW" />
                        <SidebarItem icon={Zap} label="V2X Emergency" to="/v2x" active={location.pathname === '/v2x'} badge="NEW" />
                    </div>
                </nav>

                {/* User Info & Logout */}
                <div className="mt-auto space-y-3">
                    {user.fullName && (
                        <div className="p-3 bg-gray-800 rounded-xl border border-gray-700">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-full bg-blue-500/30 flex items-center justify-center">
                                    <User size={20} className="text-blue-400" />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm font-medium text-white truncate">{user.fullName}</p>
                                    <p className="text-xs text-gray-400 capitalize">{user.role || 'Admin'}</p>
                                </div>
                            </div>
                        </div>
                    )}

                    <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-red-400 hover:bg-red-500/10 hover:text-red-300 transition-all border border-transparent hover:border-red-500/20"
                    >
                        <LogOut size={20} />
                        <span className="font-medium">Logout</span>
                    </button>

                    <div className="p-4 bg-gradient-to-br from-gray-800 to-gray-700 rounded-xl border border-gray-600">
                        <p className="text-xs text-gray-400 mb-2">System Status</p>
                        <div className="flex items-center gap-2">
                            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                            <span className="text-sm font-medium">All Systems Nominal</span>
                        </div>
                    </div>
                </div>
            </aside>

            {/* Main Content */}
            <main className="ml-64 flex-1 p-8 overflow-y-auto">
                {children}
            </main>
        </div>
    );
}
