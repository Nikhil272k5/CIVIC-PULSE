import React, { createContext, useContext, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(localStorage.getItem('token'));
    const navigate = useNavigate();

    useEffect(() => {
        // Restore session from localStorage
        const savedToken = localStorage.getItem('token');
        const savedUser = localStorage.getItem('current_user');
        if (savedToken && savedUser) {
            setToken(savedToken);
            setUser(JSON.parse(savedUser));
        }
    }, []);

    const login = async (username, password) => {
        // Check registered users in LocalStorage
        const storedUsers = JSON.parse(localStorage.getItem('registered_users') || '[]');
        const foundUser = storedUsers.find(u => u.username === username && u.password === password);

        if (foundUser) {
            const fakeToken = `civic_jwt_${foundUser.username}_${Date.now()}`;
            setToken(fakeToken);
            setUser({ username: foundUser.username, fullName: foundUser.fullName, role: 'admin' });
            localStorage.setItem('token', fakeToken);
            localStorage.setItem('current_user', JSON.stringify({ username: foundUser.username, fullName: foundUser.fullName, role: 'admin' }));
            navigate('/');
            return true;
        }

        // Fallback: hardcoded demo accounts
        if ((username === 'admin' && password === 'admin') || (username === 'driver' && password === 'driver')) {
            const fakeToken = `civic_jwt_${username}_${Date.now()}`;
            const role = username === 'driver' ? 'driver' : 'admin';
            setToken(fakeToken);
            setUser({ username, fullName: username.charAt(0).toUpperCase() + username.slice(1), role });
            localStorage.setItem('token', fakeToken);
            localStorage.setItem('current_user', JSON.stringify({ username, fullName: username, role }));
            navigate(username === 'driver' ? '/console' : '/');
            return true;
        }

        return false;
    };

    const register = async (userData) => {
        const storedUsers = JSON.parse(localStorage.getItem('registered_users') || '[]');

        // Check if username already exists
        if (storedUsers.find(u => u.username === userData.username)) {
            return false;
        }

        // Save new user
        const newUser = {
            username: userData.username,
            password: userData.password,
            fullName: userData.fullName || userData.username,
            email: userData.email || '',
            role: 'admin',
            createdAt: new Date().toISOString()
        };
        storedUsers.push(newUser);
        localStorage.setItem('registered_users', JSON.stringify(storedUsers));

        console.log('User registered:', newUser.username);
        return true;
    };

    const logout = () => {
        setToken(null);
        setUser(null);
        localStorage.removeItem('token');
        localStorage.removeItem('current_user');
        navigate('/login');
    };

    return (
        <AuthContext.Provider value={{ user, token, login, logout, register, isAuthenticated: !!token }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext);
