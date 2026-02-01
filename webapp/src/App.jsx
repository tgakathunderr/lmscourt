import React, { useState, useEffect, useRef } from 'react';
import { Gavel, Search, Shield, Hammer, Info, Command, ArrowRight, Zap, Target, BookOpen } from 'lucide-react';
import './App.css';

function App() {
    const [caseInput, setCaseInput] = useState('');
    const [ledger, setLedger] = useState([]);
    const [appState, setAppState] = useState('DORMANT'); // DORMANT, ACTIVE, CONCLUDED
    const [activeTeam, setActiveTeam] = useState(null);
    const ledgerEndRef = useRef(null);

    useEffect(() => {
        ledgerEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [ledger]);

    const initiateSession = () => {
        if (!caseInput.trim()) return;
        const socket = new WebSocket('ws://localhost:8000/ws/trial');
        setAppState('ACTIVE');
        setLedger([]);

        socket.onopen = () => socket.send(JSON.stringify({ description: caseInput }));
        socket.onmessage = (e) => {
            const data = JSON.parse(e.data);
            if (data.agent) setActiveTeam(data.agent.toLowerCase());
            setLedger(prev => [...prev, { ...data, timestamp: new Date().toLocaleTimeString() }]);
        };
        socket.onclose = () => {
            setAppState('CONCLUDED');
            setActiveTeam(null);
        };
    };

    return (
        <div className="ledger-app">
            <div className="cyber-grid" />

            <nav className="ledger-nav">
                <div className="branding">
                    <Command size={20} className="accent-gold" />
                    <h2 className="title-font">LMS<span className="accent-gold">COURT</span></h2>
                    <div className="sys-status">
                        <span className={`pulse-dot ${appState}`}></span>
                        <span className="mono-font">{appState} ENGINE</span>
                    </div>
                </div>
                <div className="trial-info mono-font">
                    SESSION_ID: {Math.random().toString(36).substr(2, 9).toUpperCase()}
                </div>
            </nav>

            <main className="ledger-main">
                {appState === 'DORMANT' ? (
                    <div className="initiation-container">
                        <header className="hero-text">
                            <h1 className="title-font reveal-text">The Neural <br />Judiciary <span>Protocol</span></h1>
                            <p>Autonomous multi-agent adjudication. High-fidelity legal simulation.</p>
                        </header>

                        <div className="protocol-input">
                            <textarea
                                className="mono-font"
                                placeholder="PROMPT: Describe the legal dispute or factual conflict..."
                                value={caseInput}
                                onChange={(e) => setCaseInput(e.target.value)}
                            />
                            <button className="init-btn" onClick={initiateSession}>
                                EXECUTE PROTOCOL <Zap size={16} />
                            </button>
                        </div>

                        <div className="capabilities-grid">
                            <div className="cap-card">
                                <Target size={20} className="accent-gold" />
                                <h4>Systematic Logic</h4>
                                <p>Filtered, non-technical humanized output.</p>
                            </div>
                            <div className="cap-card">
                                <BookOpen size={20} className="accent-gold" />
                                <h4>Evidence Synthesizer</h4>
                                <p>Web-augmented real-time research.</p>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="proceedings-layout">
                        <div className="timeline-container">
                            {ledger.map((entry, i) => (
                                <div key={i} className={`ledger-entry ${entry.type} reveal-text`}>
                                    <div className="entry-meta mono-font">
                                        <span className="entry-time">{entry.timestamp}</span>
                                        <span className="entry-actor">{entry.agent}</span>
                                    </div>
                                    <div className="entry-content">
                                        {entry.type === 'system' ? (
                                            <div className="system-notice title-font italic">
                                                {entry.content}
                                            </div>
                                        ) : (
                                            <p>{entry.content}</p>
                                        )}
                                    </div>
                                    <div className="entry-footer">
                                        <div className="line-dec" />
                                    </div>
                                </div>
                            ))}
                            <div ref={ledgerEndRef} />
                        </div>

                        <aside className="status-monitor">
                            <div className="monitor-card glass">
                                <h4 className="mono-font">REGISTERS</h4>
                                <div className="register-item">
                                    <Hammer size={14} className={activeTeam?.includes('prosecutor') ? 'glow-pro' : ''} />
                                    <span>PROSECUTION</span>
                                    <div className={`active-flag ${activeTeam?.includes('prosecutor') ? 'on' : ''}`} />
                                </div>
                                <div className="register-item">
                                    <Shield size={14} className={activeTeam?.includes('defense') ? 'glow-def' : ''} />
                                    <span>DEFENSE</span>
                                    <div className={`active-flag ${activeTeam?.includes('defense') ? 'on' : ''}`} />
                                </div>
                                <div className="register-item">
                                    <Gavel size={14} />
                                    <span>JUDICIARY</span>
                                    <div className={`active-flag ${appState === 'ACTIVE' && !activeTeam ? 'on' : ''}`} />
                                </div>
                            </div>

                            <div className="case-brief glass">
                                <h4 className="mono-font">BRIEF</h4>
                                <p>{caseInput.substring(0, 150)}...</p>
                            </div>
                        </aside>
                    </div>
                )}
            </main>
        </div>
    );
}

export default App;
