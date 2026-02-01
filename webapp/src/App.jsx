import React, { useState, useEffect, useRef } from 'react';
import { Scale, Hammer, Gavel, User, Search, BookOpen, AlertCircle, Play } from 'lucide-react';
import './App.css';

function App() {
    const [caseDescription, setCaseDescription] = useState('');
    const [messages, setMessages] = useState([]);
    const [status, setStatus] = useState('idle'); // idle, running, finished
    const [ws, setWs] = useState(null);
    const scrollRef = useRef(null);

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [messages]);

    const startTrial = () => {
        if (!caseDescription.trim()) return;

        const socket = new WebSocket('ws://localhost:8000/ws/trial');
        setWs(socket);
        setStatus('running');
        setMessages([]);

        socket.onopen = () => {
            socket.send(JSON.stringify({ description: caseDescription }));
        };

        socket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            setMessages((prev) => [...prev, data]);
            if (data.type === 'verdict' || data.content === 'Trial concluded.') {
                // setStatus('finished'); // Handled by system message usually
            }
        };

        socket.onclose = () => {
            setStatus('finished');
        };

        socket.onerror = (error) => {
            console.error('WebSocket Error:', error);
            setStatus('idle');
        };
    };

    const getAgentIcon = (type, agent) => {
        if (type === 'system') return <AlertCircle className="icon-system" size={18} />;
        if (type === 'argument' || type === 'rebuttal') {
            return agent.includes('Prosecutor') ? <Hammer className="icon-prosecution" size={18} /> : <Scale className="icon-defense" size={18} />;
        }
        if (type === 'deliberation' || type === 'verdict') return <Gavel className="icon-judge" size={18} />;
        return <User size={18} />;
    };

    return (
        <div className="app-container">
            <header className="glass">
                <div className="logo">
                    <Gavel size={32} color="#3b82f6" />
                    <h1>LMSCourt</h1>
                    <span className="badge">v1.0 (Alpha)</span>
                </div>
                <p className="subtitle">AI-Powered Virtual Courtroom</p>
            </header>

            <main>
                {status === 'idle' ? (
                    <section className="setup glass">
                        <h2>Initialize New Case</h2>
                        <textarea
                            placeholder="Enter case details, evidence sumary, or legal dispute..."
                            value={caseDescription}
                            onChange={(e) => setCaseDescription(e.target.value)}
                        />
                        <button className="btn-primary" onClick={startTrial}>
                            <Play size={20} /> Start Trial
                        </button>
                    </section>
                ) : (
                    <section className="courtroom">
                        <div className="sidebar glass">
                            <h3>Judiciary Panel</h3>
                            {[1, 2, 3, 4].map(i => (
                                <div key={i} className="judge-card">
                                    <Gavel size={16} /> Judge {i}
                                </div>
                            ))}
                            <div className="divider"></div>
                            <h3>Counsel</h3>
                            <div className="counsel-card prose">Prosecution Team</div>
                            <div className="counsel-card defen">Defense Team</div>
                        </div>

                        <div className="debate-stream glass" ref={scrollRef}>
                            {messages.map((msg, idx) => (
                                <div key={idx} className={`message ${msg.type}`}>
                                    <div className="message-header">
                                        {getAgentIcon(msg.type, msg.agent)}
                                        <span className="agent-name">{msg.agent}</span>
                                        <span className="msg-type">{msg.type}</span>
                                    </div>
                                    <div className="message-content">
                                        {msg.content}
                                    </div>
                                </div>
                            ))}
                            {status === 'running' && (
                                <div className="typing-indicator">Agents are deliberating...</div>
                            )}
                        </div>
                    </section>
                )}
            </main>
        </div>
    );
}

export default App;
