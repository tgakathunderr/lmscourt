import React, { useState, useEffect, useRef } from 'react';
import { Gavel, Command, Zap, Target, BookOpen, Shield, Hammer, Trophy, Users } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import './App.css';

const Typewriter = ({ text = '', onComplete }) => {
    const [displayedText, setDisplayedText] = useState('');
    const [index, setIndex] = useState(0);
    const CHUNK_SIZE = 10;
    const INTERVAL = 5;

    useEffect(() => {
        if (!text) return;
        if (index < text.length) {
            const timeout = setTimeout(() => {
                setDisplayedText(text.slice(0, index + CHUNK_SIZE));
                setIndex((prev) => prev + CHUNK_SIZE);
            }, INTERVAL);
            return () => clearTimeout(timeout);
        } else if (onComplete) {
            onComplete();
        }
    }, [index, text, onComplete]);

    if (!text) return null;
    return (
        <div className="markdown-content">
            <ReactMarkdown>{displayedText || ' '}</ReactMarkdown>
        </div>
    );
};

function App() {
    const [caseInput, setCaseInput] = useState('');
    const [ledger, setLedger] = useState([]);
    const [appState, setAppState] = useState('DORMANT');
    const [activeTeam, setActiveTeam] = useState(null);
    const [socket, setSocket] = useState(null);
    const ledgerEndRef = useRef(null);

    useEffect(() => {
        ledgerEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [ledger]);

    const initiateSession = () => {
        if (!caseInput.trim()) return;
        const ws = new WebSocket('ws://localhost:8000/ws/trial');
        setSocket(ws);
        setAppState('ACTIVE');
        setLedger([]);

        ws.onopen = () => ws.send(JSON.stringify({ description: caseInput }));
        ws.onmessage = (e) => {
            try {
                const data = JSON.parse(e.data);
                if (data.agent) setActiveTeam(data.agent.toLowerCase());
                if (data.type === 'verdict') setAppState('CONCLUDED');
                if (data.content?.includes("DELIBERATION STARTS")) setAppState('DELIBERATING');

                setLedger(prev => [...prev, {
                    ...data,
                    timestamp: new Date().toLocaleTimeString(),
                    id: Date.now() + Math.random()
                }]);
            } catch (err) { console.error(err); }
        };
        ws.onclose = () => setAppState('CONCLUDED');
    };

    const strikeGavel = () => {
        if (socket && socket.readyState === WebSocket.OPEN) {
            socket.send(JSON.stringify({ command: 'STOP_AND_DELIBERATE' }));
            setAppState('DELIBERATING');
        }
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

                {appState === 'ACTIVE' && (
                    <button className="gavel-btn" onClick={strikeGavel}>
                        <Gavel size={14} /> STRIKE GAVEL: START JUDGEMENT
                    </button>
                )}
            </nav>

            <main className="ledger-main">
                {appState === 'DORMANT' ? (
                    <div className="initiation-container">
                        <header className="hero-text">
                            <h1 className="title-font reveal-text">The LLM's<br />Virtual <span>Judiciary</span></h1>
                            <p>Consecutive adversarial arguing. Infinite multi-agent warfare.</p>
                        </header>

                        <div className="protocol-input">
                            <textarea
                                className="mono-font"
                                placeholder="PROMPT: Enter a problem or complex case for the agents to fight over..."
                                value={caseInput}
                                onChange={(e) => setCaseInput(e.target.value)}
                            />
                            <button className="init-btn" onClick={initiateSession}>
                                START THE FIGHT <Zap size={16} />
                            </button>
                        </div>

                        <div className="capabilities-grid">
                            <div className="cap-card">
                                <Target size={20} className="accent-gold" />
                                <h4>Unbounded Conflict</h4>
                                <p>Agents will not stop until the Gavel is struck.</p>
                            </div>
                            <div className="cap-card">
                                <BookOpen size={20} className="accent-gold" />
                                <h4>Internal Deliberation</h4>
                                <p>Judges will debate and vote to declare a definitive winner.</p>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="proceedings-layout">
                        <div className="timeline-container">
                            {ledger.map((entry, i) => (
                                <div key={entry.id || i} className={`ledger-entry ${entry.type} ${entry.team} reveal-text`}>
                                    <div className="entry-meta mono-font">
                                        <span className="entry-time">{entry.timestamp}</span>
                                        <span className="entry-actor">{entry.agent}</span>
                                        {entry.team && <span className={`team-tag ${entry.team}`}>{entry.team}</span>}
                                    </div>
                                    <div className="entry-content">
                                        {entry.type === 'verdict' && <Trophy className="winning-icon" size={32} />}
                                        <Typewriter text={entry.content} />
                                    </div>
                                    <div className="entry-footer"><div className="line-dec" /></div>
                                </div>
                            ))}
                            <div ref={ledgerEndRef} />
                        </div>

                        <aside className="status-monitor">
                            <div className="monitor-card glass">
                                <h4 className="mono-font">REGISTERS</h4>
                                <div className="register-item">
                                    <Hammer size={12} /> <span>TEAM RED</span>
                                    <div className={`active-flag red ${activeTeam?.includes('prosecutor') ? 'on' : ''}`} />
                                </div>
                                <div className="register-item">
                                    <Shield size={12} /> <span>TEAM BLUE</span>
                                    <div className={`active-flag blue ${activeTeam?.includes('defender') ? 'on' : ''}`} />
                                </div>
                                <div className="register-item">
                                    <Gavel size={12} /> <span>JUDICIARY</span>
                                    <div className={`active-flag gold ${appState === 'ACTIVE' || appState === 'DELIBERATING' ? 'on' : ''}`} />
                                </div>
                            </div>

                            <div className="control-stats glass">
                                <h4 className="mono-font">ARENA_LOG</h4>
                                <div className="stat-row"><span>MESSAGES</span><span className="mono-font">{ledger.length}</span></div>
                                <div className="stat-row"><span>STATUS</span><span className="mono-font accent-gold">{appState}</span></div>
                            </div>
                        </aside>
                    </div>
                )}
            </main>
        </div>
    );
}

export default App;
