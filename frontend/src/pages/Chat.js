import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import Layout from '../components/common/Layout';
import { chatService, profileService } from '../services/api';
import './Chat.css';

function TypingIndicator() {
  return (
    <div className="msg-row bot">
      <div className="bot-avatar">AI</div>
      <div className="msg-bubble bot-bubble typing">
        <span className="typing-dot" />
        <span className="typing-dot" />
        <span className="typing-dot" />
      </div>
    </div>
  );
}

// ── In-chat recommendation cards ────────────────────────────────────────────
function InChatRecommendations({ recommendations, onViewDashboard }) {
  if (!recommendations || recommendations.length === 0) return null;
  const medals = ['🥇', '🥈', '🥉'];

  return (
    <div className="inchat-recs fade-in">
      <p className="inchat-recs-title">🎯 Your Career Recommendations</p>
      {recommendations.slice(0, 3).map((rec, i) => (
        <div key={i} className="inchat-rec-card">
          <div className="inchat-rec-header">
            <span className="inchat-medal">{medals[i] || `#${i + 1}`}</span>
            <span className="inchat-career-name">{rec.career_name}</span>
            <span className="inchat-score">{rec.match_score}% Match</span>
          </div>
          <p className="inchat-reason">{rec.reason}</p>
          {rec.learning_roadmap && rec.learning_roadmap.length > 0 && (
            <div className="inchat-roadmap">
              <span className="inchat-roadmap-label">📍 Roadmap: </span>
              {rec.learning_roadmap.slice(0, 5).join(' → ')}
            </div>
          )}
        </div>
      ))}
      <button className="btn-primary inchat-dashboard-btn" onClick={onViewDashboard}>
        View Full Analysis on Dashboard →
      </button>
    </div>
  );
}

// ── Renders a single message bubble ─────────────────────────────────────────
function Message({ msg, inChatRecs, onViewDashboard }) {
  const isBot = msg.role === 'assistant';

  // Strip the formatted text recommendation section from the bubble
  // (we render it as cards below instead)
  let displayContent = msg.content || '';
  if (isBot && inChatRecs) {
    const separatorIdx = displayContent.indexOf('\n\n---\n');
    if (separatorIdx !== -1) {
      displayContent = displayContent.substring(0, separatorIdx).trim();
    }
  }

  return (
    <div className={`msg-row ${isBot ? 'bot' : 'user'} fade-in`}>
      {isBot && <div className="bot-avatar">AI</div>}
      <div className="msg-col">
        <div className={`msg-bubble ${isBot ? 'bot-bubble' : 'user-bubble'}`}>
          <p style={{ whiteSpace: 'pre-wrap' }}>{displayContent}</p>
          <span className="msg-time">
            {new Date(msg.created_at || Date.now()).toLocaleTimeString([], {
              hour: '2-digit', minute: '2-digit',
            })}
          </span>
        </div>
        {isBot && inChatRecs && (
          <InChatRecommendations
            recommendations={inChatRecs}
            onViewDashboard={onViewDashboard}
          />
        )}
      </div>
      {!isBot && <div className="user-avatar-dot" />}
    </div>
  );
}

// ── Main Chat page ───────────────────────────────────────────────────────────
export default function Chat() {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [isTyping, setIsTyping] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [showSidebar, setShowSidebar] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [profileReady, setProfileReady] = useState(false);
  // Map of messageId -> recommendations array for in-chat display
  const [recsByMsgId, setRecsByMsgId] = useState({});
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  const WELCOME = {
    id: 'welcome',
    role: 'assistant',
    content: "👋 Hi! I'm CareerBot, your AI career counselor. I'm here to help you discover the perfect career path through our conversation.\n\nLet's start — what's your name?",
    created_at: new Date().toISOString(),
  };

  useEffect(() => {
    loadSessions();
    setMessages([WELCOME]);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const loadSessions = async () => {
    try {
      const res = await chatService.getSessions();
      setSessions(res.data);
    } catch {}
  };

  const loadSession = async (sid) => {
    try {
      const res = await chatService.getHistory(sid);
      setSessionId(sid);
      const msgs = res.data.messages;
      setMessages(msgs.length ? msgs : [WELCOME]);
      setProfileReady(res.data.session.profile_extracted);
    } catch {}
  };

  const newChat = () => {
    setSessionId(null);
    setMessages([WELCOME]);
    setProfileReady(false);
    setRecsByMsgId({});
    inputRef.current?.focus();
  };

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || isTyping) return;
    setInput('');

    const userMsg = {
      id: Date.now(),
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev.filter(m => m.id !== 'welcome'), userMsg]);
    setIsTyping(true);

    try {
      const res = await chatService.sendMessage({ content: text, session_id: sessionId });
      const { session_id, bot_reply, profile_complete, recommendations } = res.data;

      if (!sessionId) {
        setSessionId(session_id);
        loadSessions();
      }

      const botMsgId = Date.now() + 1;
      const botMsg = {
        id: botMsgId,
        role: 'assistant',
        content: bot_reply,
        created_at: new Date().toISOString(),
      };
      setMessages(prev => [...prev, botMsg]);

      // If the backend auto-generated recs, store them keyed by this message id
      if (recommendations && recommendations.length > 0) {
        setRecsByMsgId(prev => ({ ...prev, [botMsgId]: recommendations }));
        setProfileReady(true);
      }

      if (profile_complete) setProfileReady(true);

      // Keyword fallback to show the manual button
      const lower = bot_reply.toLowerCase();
      if (
        lower.includes('career recommendation') ||
        lower.includes('great picture') ||
        lower.includes('generate') ||
        lower.includes('personalized recommendation') ||
        lower.includes('enough information')
      ) {
        setProfileReady(true);
      }
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: "I'm having trouble connecting right now. Please try again in a moment.",
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Manual "Get Recommendations" button flow (fallback / regenerate)
  const handleExtractAndRecommend = async () => {
    setExtracting(true);
    try {
      // Try extract first — if it fails, generate-recommendation will auto-extract
      try {
        await profileService.extractProfile({ session_id: sessionId });
      } catch (extractErr) {
        console.warn('Extract step failed, continuing to generate:', extractErr?.response?.data?.detail);
      }

      setGenerating(true);
      await profileService.generateRecommendation({ session_id: sessionId });
      navigate('/dashboard');
    } catch (err) {
      const detail = err?.response?.data?.detail || '';
      if (detail.includes('chat') || detail.includes('profile')) {
        alert('Please chat a bit more so CareerBot can learn about your skills and goals first.');
      } else {
        alert('Something went wrong generating recommendations. Please try again.');
      }
    } finally {
      setExtracting(false);
      setGenerating(false);
    }
  };

  const userMsgCount = messages.filter(m => m.role === 'user').length;

  return (
    <Layout>
      <div className="chat-page">

        {/* Sessions sidebar */}
        <div className={`chat-sessions-panel ${showSidebar ? 'open' : ''}`}>
          <div className="sessions-header">
            <h3>Chat History</h3>
            <button className="btn-ghost new-chat-btn" onClick={newChat}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              New Chat
            </button>
          </div>
          <div className="sessions-list">
            {sessions.length === 0 && <p className="no-sessions">No previous chats yet.</p>}
            {sessions.map(s => (
              <button
                key={s.id}
                className={`session-item ${s.id === sessionId ? 'active' : ''}`}
                onClick={() => loadSession(s.id)}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
                <div className="session-info">
                  <p className="session-title">{s.title || 'Career Chat'}</p>
                  <p className="session-meta">{s.message_count} messages</p>
                </div>
                {s.profile_extracted && <span className="extracted-dot" title="Profile extracted" />}
              </button>
            ))}
          </div>
        </div>

        {/* Main chat area */}
        <div className="chat-main">
          {/* Top bar */}
          <div className="chat-topbar">
            <button className="sidebar-toggle" onClick={() => setShowSidebar(p => !p)}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="3" y1="6" x2="21" y2="6" /><line x1="3" y1="12" x2="21" y2="12" /><line x1="3" y1="18" x2="21" y2="18" />
              </svg>
            </button>
            <div className="chat-topbar-info">
              <div className="bot-status-dot" />
              <span>CareerBot</span>
              <span className="topbar-sub">Powered by Gemini AI</span>
            </div>
            {profileReady && (
              <button
                className="btn-primary generate-btn"
                onClick={handleExtractAndRecommend}
                disabled={extracting || generating}
              >
                {extracting ? 'Analyzing...' : generating ? 'Generating...' : '✨ View on Dashboard'}
              </button>
            )}
          </div>

          {/* Messages */}
          <div className="chat-messages">
            {messages.map((msg, i) => (
              <Message
                key={msg.id || i}
                msg={msg}
                inChatRecs={recsByMsgId[msg.id] || null}
                onViewDashboard={() => navigate('/dashboard')}
              />
            ))}
            {isTyping && <TypingIndicator />}
            <div ref={bottomRef} />
          </div>

          {/* Starter prompt chips */}
          {userMsgCount === 0 && (
            <div className="prompt-suggestions">
              {["Tell me about your degree", "I'm a CS student", "I love coding and problem solving"].map(s => (
                <button
                  key={s}
                  className="prompt-chip"
                  onClick={() => { setInput(s); inputRef.current?.focus(); }}
                >
                  {s}
                </button>
              ))}
            </div>
          )}

          {/* Manual generate banner (shows after 8 user messages if recs not yet generated) */}
          {!profileReady && userMsgCount >= 8 && (
            <div className="ready-banner">
              <span>Looks like we have enough info!</span>
              <button
                className="btn-primary"
                onClick={handleExtractAndRecommend}
                disabled={extracting || generating}
              >
                {extracting || generating ? 'Processing...' : '✨ Generate My Career Report'}
              </button>
            </div>
          )}

          {/* Input */}
          <div className="chat-input-area">
            <textarea
              ref={inputRef}
              className="chat-input"
              placeholder="Tell CareerBot about yourself..."
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
              disabled={isTyping}
            />
            <button
              className="send-btn"
              onClick={sendMessage}
              disabled={!input.trim() || isTyping}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
              </svg>
            </button>
          </div>
          <p className="chat-hint">Press Enter to send · Shift+Enter for new line</p>
        </div>
      </div>
    </Layout>
  );
}
