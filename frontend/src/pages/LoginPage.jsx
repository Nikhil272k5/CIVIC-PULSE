import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, Lock, User, Mail, UserCircle } from 'lucide-react';

export default function LoginPage() {
    const navigate = useNavigate();
    const [isRegistering, setIsRegistering] = useState(false);
    const [formData, setFormData] = useState({
        username: '',
        password: '',
        fullName: '',
        email: ''
    });
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');

    const handleChange = (e) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
        setError('');
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setSuccess('');

        if (isRegistering) {
            // Registration
            if (!formData.fullName || !formData.username || !formData.password) {
                setError('Please fill all required fields');
                return;
            }

            const storedUsers = JSON.parse(localStorage.getItem('civic_users') || '[]');

            if (storedUsers.find(u => u.username === formData.username)) {
                setError('Username already exists');
                return;
            }

            const newUser = {
                username: formData.username,
                password: formData.password,
                fullName: formData.fullName,
                email: formData.email,
                role: 'admin',
                createdAt: new Date().toISOString()
            };

            storedUsers.push(newUser);
            localStorage.setItem('civic_users', JSON.stringify(storedUsers));

            // Auto login after registration
            localStorage.setItem('civic_token', `token_${formData.username}_${Date.now()}`);
            localStorage.setItem('civic_user', JSON.stringify(newUser));

            setSuccess('Account created! Redirecting...');
            setTimeout(() => navigate('/'), 1000);
        } else {
            // Login
            if (!formData.username || !formData.password) {
                setError('Please enter username and password');
                return;
            }

            const storedUsers = JSON.parse(localStorage.getItem('civic_users') || '[]');
            const user = storedUsers.find(u => u.username === formData.username && u.password === formData.password);

            // Also check default accounts
            if (user || (formData.username === 'admin' && formData.password === 'admin') || (formData.username === 'driver' && formData.password === 'driver')) {
                const loggedInUser = user || {
                    username: formData.username,
                    fullName: formData.username === 'admin' ? 'Administrator' : 'Driver User',
                    role: formData.username === 'admin' ? 'admin' : 'driver'
                };

                localStorage.setItem('civic_token', `token_${formData.username}_${Date.now()}`);
                localStorage.setItem('civic_user', JSON.stringify(loggedInUser));

                setSuccess('Login successful! Redirecting...');
                setTimeout(() => navigate('/'), 1000);
            } else {
                setError('Invalid credentials. Try admin/admin or create a new account.');
            }
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-4">
            <div className="w-full max-w-md bg-gray-800/50 backdrop-blur-xl p-8 rounded-2xl border border-gray-700 shadow-2xl">
                <div className="flex flex-col items-center mb-8">
                    <div className="bg-blue-500/20 p-4 rounded-full mb-4">
                        <Shield className="text-blue-400" size={48} />
                    </div>
                    <h1 className="text-3xl font-bold text-white">Civic Pulse</h1>
                    <p className="text-gray-400 mt-1">{isRegistering ? 'Create Your Account' : 'Welcome Back'}</p>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4">
                    {error && (
                        <div className="bg-red-500/10 border border-red-500/50 text-red-300 text-sm p-3 rounded-lg text-center">
                            {error}
                        </div>
                    )}

                    {success && (
                        <div className="bg-green-500/10 border border-green-500/50 text-green-300 text-sm p-3 rounded-lg text-center">
                            {success}
                        </div>
                    )}

                    {isRegistering && (
                        <>
                            <div>
                                <label className="block text-sm font-medium text-gray-400 mb-1">Full Name *</label>
                                <div className="relative">
                                    <UserCircle className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                                    <input
                                        name="fullName"
                                        type="text"
                                        className="w-full bg-gray-700/50 border border-gray-600 rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 focus:outline-none transition-all"
                                        placeholder="John Doe"
                                        value={formData.fullName}
                                        onChange={handleChange}
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-400 mb-1">Email (Optional)</label>
                                <div className="relative">
                                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                                    <input
                                        name="email"
                                        type="email"
                                        className="w-full bg-gray-700/50 border border-gray-600 rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 focus:outline-none transition-all"
                                        placeholder="john@example.com"
                                        value={formData.email}
                                        onChange={handleChange}
                                    />
                                </div>
                            </div>
                        </>
                    )}

                    <div>
                        <label className="block text-sm font-medium text-gray-400 mb-1">Username *</label>
                        <div className="relative">
                            <User className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                            <input
                                name="username"
                                type="text"
                                className="w-full bg-gray-700/50 border border-gray-600 rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 focus:outline-none transition-all"
                                placeholder="Enter username"
                                value={formData.username}
                                onChange={handleChange}
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-400 mb-1">Password *</label>
                        <div className="relative">
                            <Lock className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" size={18} />
                            <input
                                name="password"
                                type="password"
                                className="w-full bg-gray-700/50 border border-gray-600 rounded-lg pl-10 pr-4 py-3 text-white placeholder-gray-500 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 focus:outline-none transition-all"
                                placeholder="Enter password"
                                value={formData.password}
                                onChange={handleChange}
                            />
                        </div>
                    </div>

                    <button
                        type="submit"
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 rounded-xl shadow-lg shadow-blue-500/25 transition-all active:scale-[0.98]"
                    >
                        {isRegistering ? 'Create Account' : 'Sign In'}
                    </button>

                    <div className="text-center text-sm text-gray-400 pt-2">
                        {isRegistering ? 'Already have an account?' : "Don't have an account?"}
                        <button
                            type="button"
                            onClick={() => {
                                setIsRegistering(!isRegistering);
                                setError('');
                                setSuccess('');
                            }}
                            className="ml-2 text-blue-400 hover:text-blue-300 font-medium underline"
                        >
                            {isRegistering ? 'Sign In' : 'Sign Up'}
                        </button>
                    </div>

                    {!isRegistering && (
                        <div className="text-center text-xs text-gray-500 pt-2">
                            Demo: admin/admin or driver/driver
                        </div>
                    )}
                </form>
            </div>
        </div>
    );
}
