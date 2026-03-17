import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from 'react';

const WebSocketContext = createContext(null);

// WebSocket URLs for each service
const WS_URLS = {
    sentinel: 'ws://localhost:8001/ws/sentinel/alerts',
    scores: 'ws://localhost:8003/ws/scores',
    nudges: 'ws://localhost:8004/ws/nudges',
    telemetry: 'ws://localhost:8010/ws/telemetry/live',
    v2x: 'ws://localhost:8013/ws/v2x/live'
};

export function WebSocketProvider({ children }) {
    const [connections, setConnections] = useState({});
    const [connectionStatus, setConnectionStatus] = useState({});
    const [messageBuffer, setMessageBuffer] = useState({});
    const reconnectTimeouts = useRef({});
    const messageHandlers = useRef({});

    // Connect to a specific WebSocket service
    const connect = useCallback((service) => {
        if (!WS_URLS[service]) {
            console.error(`Unknown WebSocket service: ${service}`);
            return;
        }

        if (connections[service]?.readyState === WebSocket.OPEN) {
            return; // Already connected
        }

        setConnectionStatus(prev => ({ ...prev, [service]: 'connecting' }));

        const ws = new WebSocket(WS_URLS[service]);
        let pingInterval = null;

        ws.onopen = () => {
            console.log(`WebSocket connected: ${service}`);
            setConnectionStatus(prev => ({ ...prev, [service]: 'connected' }));
            setConnections(prev => ({ ...prev, [service]: ws }));

            // Start ping interval for keepalive
            pingInterval = setInterval(() => {
                if (ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({ type: 'ping' }));
                }
            }, 25000);

            // Replay buffered messages
            const buffer = messageBuffer[service] || [];
            buffer.forEach(msg => {
                try {
                    ws.send(JSON.stringify(msg));
                } catch (e) {
                    console.error('Failed to replay message:', e);
                }
            });
            setMessageBuffer(prev => ({ ...prev, [service]: [] }));
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);

                // Ignore pong responses
                if (data.type === 'pong' || data.type === 'ping') return;

                // Call registered handlers
                const handlers = messageHandlers.current[service] || [];
                handlers.forEach(handler => handler(data));
            } catch (e) {
                console.error('Failed to parse WebSocket message:', e);
            }
        };

        ws.onerror = (error) => {
            console.error(`WebSocket error (${service}):`, error);
            setConnectionStatus(prev => ({ ...prev, [service]: 'error' }));
        };

        ws.onclose = (event) => {
            console.log(`WebSocket closed (${service}):`, event.code);
            setConnectionStatus(prev => ({ ...prev, [service]: 'disconnected' }));

            if (pingInterval) {
                clearInterval(pingInterval);
            }

            // Exponential backoff reconnection
            const delay = Math.min(1000 * Math.pow(2, reconnectTimeouts.current[service] || 0), 30000);
            reconnectTimeouts.current[service] = (reconnectTimeouts.current[service] || 0) + 1;

            setTimeout(() => connect(service), delay);
        };

        setConnections(prev => ({ ...prev, [service]: ws }));
    }, [connections, messageBuffer]);

    // Disconnect from a service
    const disconnect = useCallback((service) => {
        const ws = connections[service];
        if (ws) {
            ws.close();
            setConnections(prev => {
                const newConns = { ...prev };
                delete newConns[service];
                return newConns;
            });
        }
    }, [connections]);

    // Send message to a service
    const send = useCallback((service, message) => {
        const ws = connections[service];

        if (ws?.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(message));
        } else {
            // Buffer message for later
            setMessageBuffer(prev => ({
                ...prev,
                [service]: [...(prev[service] || []), message]
            }));
        }
    }, [connections]);

    // Subscribe to messages from a service
    const subscribe = useCallback((service, handler) => {
        if (!messageHandlers.current[service]) {
            messageHandlers.current[service] = [];
        }
        messageHandlers.current[service].push(handler);

        // Return unsubscribe function
        return () => {
            messageHandlers.current[service] = messageHandlers.current[service].filter(h => h !== handler);
        };
    }, []);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            Object.values(connections).forEach(ws => ws?.close());
        };
    }, []);

    const value = {
        connections,
        connectionStatus,
        connect,
        disconnect,
        send,
        subscribe,
        WS_URLS
    };

    return (
        <WebSocketContext.Provider value={value}>
            {children}
        </WebSocketContext.Provider>
    );
}

export function useWebSocket() {
    const context = useContext(WebSocketContext);
    if (!context) {
        throw new Error('useWebSocket must be used within WebSocketProvider');
    }
    return context;
}

// Hook for connecting to a specific service and receiving updates
export function useServiceWebSocket(service, onMessage) {
    const { connect, subscribe, connectionStatus } = useWebSocket();

    useEffect(() => {
        connect(service);
        const unsubscribe = subscribe(service, onMessage);
        return unsubscribe;
    }, [service, onMessage, connect, subscribe]);

    return connectionStatus[service] || 'disconnected';
}

// Connection status indicator component
export function ConnectionIndicator({ service }) {
    const { connectionStatus } = useWebSocket();
    const status = connectionStatus[service] || 'disconnected';

    const colors = {
        connected: '#10b981',
        connecting: '#f59e0b',
        disconnected: '#6b7280',
        error: '#ef4444'
    };

    return (
        <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            fontSize: '12px',
            color: colors[status]
        }}>
            <span style={{
                width: '8px',
                height: '8px',
                borderRadius: '50%',
                backgroundColor: colors[status],
                animation: status === 'connecting' ? 'pulse 1s infinite' : 'none'
            }} />
            {status}
        </div>
    );
}

export default WebSocketContext;
