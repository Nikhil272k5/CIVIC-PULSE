import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';
import { DollarSign, TrendingUp, ShieldAlert } from 'lucide-react';

const roiData = [
    { name: 'Month 1', savings: 4000, cost: 2400 },
    { name: 'Month 2', savings: 3000, cost: 1398 },
    { name: 'Month 3', savings: 9800, cost: 2000 },
    { name: 'Month 4', savings: 12000, cost: 2100 },
    { name: 'Month 5', savings: 15000, cost: 1800 },
];

const frictionData = [
    { name: 'Week 1', friction: 85 },
    { name: 'Week 2', friction: 70 },
    { name: 'Week 3', friction: 65 },
    { name: 'Week 4', friction: 40 },
];

export default function ImpactAnalytics() {
    return (
        <div className="space-y-8 animate-in fade-in zoom-in-95 duration-500">
            <header>
                <h2 className="text-3xl font-display font-bold text-white mb-2">Impact Correlator</h2>
                <p className="text-gray-400">ROI & Friction Cost Analysis.</p>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <div className="glass-panel p-6 col-span-2 relative overflow-hidden">
                    <div className="flex justify-between items-center mb-6">
                        <h3 className="font-bold flex items-center gap-2"><DollarSign className="text-green-500" /> Economic ROI</h3>
                    </div>
                    <div className="h-64 sticky z-10 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={roiData}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" />
                                <XAxis dataKey="name" stroke="#9ca3af" />
                                <YAxis stroke="#9ca3af" />
                                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: 'none' }} />
                                <Bar dataKey="savings" fill="#10b981" radius={[4, 4, 0, 0]} />
                                <Bar dataKey="cost" fill="#ef4444" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                <div className="glass-panel p-6 flex flex-col justify-between relative bg-gradient-to-b from-civil-900/50 to-transparent">
                    <h3 className="font-bold flex items-center gap-2 mb-4"><ShieldAlert className="text-yellow-500" /> Friction Reduced</h3>
                    <div className="flex-1 flex items-center justify-center">
                        <div className="text-center">
                            <span className="text-6xl font-bold text-white block mb-2">42%</span>
                            <span className="text-gray-400">Decrease in High-Risk Events</span>
                        </div>
                    </div>
                    <div className="h-32 mt-4">
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={frictionData}>
                                <Line type="monotone" dataKey="friction" stroke="#fab005" strokeWidth={3} dot={{ r: 4 }} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>
        </div>
    );
}
