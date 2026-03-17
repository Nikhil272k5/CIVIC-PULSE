import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import SentinelDashboard from './pages/SentinelDashboard';
import DriverConsole from './pages/DriverConsole';
import ImpactAnalytics from './pages/ImpactAnalytics';
import FlywheelPage from './pages/FlywheelPage';
import LiveFleetMap from './pages/LiveFleetMap';
import DriverCreditScore from './pages/DriverCreditScore';
import AccessibleReviews from './pages/AccessibleReviews';
import LabelingUI from './pages/LabelingUI';
import DigitalTwin from './pages/DigitalTwin';
import CrisisPrediction from './pages/CrisisPrediction';
import V2XEmergency from './pages/V2XEmergency';
import { WebSocketProvider } from './context/WebSocketContext';

// Simple auth check
const isAuthenticated = () => {
    return !!localStorage.getItem('civic_token');
};

// Protected Route wrapper
const ProtectedRoute = ({ children }) => {
    if (!isAuthenticated()) {
        return <Navigate to="/login" replace />;
    }
    return <Layout>{children}</Layout>;
};

export default function App() {
    return (
        <WebSocketProvider>
            <Router>
                <Routes>
                    <Route path="/login" element={<LoginPage />} />

                    <Route path="/" element={
                        <ProtectedRoute>
                            <SentinelDashboard />
                        </ProtectedRoute>
                    } />

                    <Route path="/maps/live" element={
                        <ProtectedRoute>
                            <LiveFleetMap />
                        </ProtectedRoute>
                    } />

                    <Route path="/console" element={
                        <ProtectedRoute>
                            <DriverConsole />
                        </ProtectedRoute>
                    } />

                    <Route path="/impact" element={
                        <ProtectedRoute>
                            <ImpactAnalytics />
                        </ProtectedRoute>
                    } />

                    <Route path="/flywheel" element={
                        <ProtectedRoute>
                            <FlywheelPage />
                        </ProtectedRoute>
                    } />

                    <Route path="/driver/credit" element={
                        <ProtectedRoute>
                            <DriverCreditScore />
                        </ProtectedRoute>
                    } />

                    <Route path="/reviews/accessible" element={
                        <ProtectedRoute>
                            <AccessibleReviews />
                        </ProtectedRoute>
                    } />

                    <Route path="/labeling" element={
                        <ProtectedRoute>
                            <LabelingUI />
                        </ProtectedRoute>
                    } />

                    {/* New Round 2 pages */}
                    <Route path="/digital-twin" element={
                        <ProtectedRoute>
                            <DigitalTwin />
                        </ProtectedRoute>
                    } />

                    <Route path="/crisis" element={
                        <ProtectedRoute>
                            <CrisisPrediction />
                        </ProtectedRoute>
                    } />

                    <Route path="/v2x" element={
                        <ProtectedRoute>
                            <V2XEmergency />
                        </ProtectedRoute>
                    } />

                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </Router>
        </WebSocketProvider>
    );
}

