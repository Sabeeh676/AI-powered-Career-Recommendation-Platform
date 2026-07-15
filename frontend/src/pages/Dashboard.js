import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Layout from '../components/common/Layout';
import { profileService } from '../services/api';
import { useAuth } from '../hooks/useAuth';
import './Dashboard.css';

function StatCard({ label, value, icon, accent }) {
  return (
    <div className={`stat-card card card-blue-border ${accent ? 'accent' : ''}`}>
      <div className="stat-icon">{icon}</div>
      <div>
        <p className="label-text">{label}</p>
        <p className="stat-value">{value || '—'}</p>
      </div>
    </div>
  );
}

function RecommendationCard({ rec, rank }) {
  const [expanded, setExpanded] = useState(false);
  const rankColors = ['#f59e0b', '#94a3b8', '#cd7c2f'];
  const rankLabels = ['🥇 Top Match', '🥈 Strong Fit', '🥉 Good Fit'];

  return (
    <div className="rec-card card fade-in">
      <div className="rec-card-header">
        <div className="rec-rank-badge" style={{ color: rankColors[rank] }}>
          {rankLabels[rank]}
        </div>
        <span className="match-badge">⚡ {rec.match_score}% Match</span>
      </div>

      <h3 className="rec-career-name">{rec.career_name}</h3>
      <p className="rec-reason">{rec.reason}</p>

      <div className="rec-analyses">
        <div className="analysis-block strength">
          <span className="analysis-label">💪 Strengths</span>
          <p>{rec.strength_analysis}</p>
        </div>
        <div className="analysis-block weakness">
          <span className="analysis-label">🎯 Areas to Improve</span>
          <p>{rec.weakness_analysis}</p>
        </div>
      </div>

      <button className="roadmap-toggle" onClick={() => setExpanded(p => !p)}>
        {expanded ? 'Hide' : 'Show'} Learning Roadmap
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
          style={{ transform: expanded ? 'rotate(180deg)' : 'none', transition: '0.2s' }}>
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </button>

      {expanded && (
        <div className="roadmap fade-in">
          <p className="roadmap-description">{rec.roadmap_description}</p>
          <div className="roadmap-steps">
            {(rec.learning_roadmap || []).map((step, i) => (
              <div key={i} className="roadmap-step">
                <div className="step-num">{i + 1}</div>
                <div className="step-arrow">→</div>
                <p>{step}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SkillTag({ label }) {
  return <span className="skill-tag">{label}</span>;
}

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [activeTab, setActiveTab] = useState('recommendations');

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const [profileRes, recRes, histRes] = await Promise.allSettled([
        profileService.getProfile(),
        profileService.getLatestRecommendation(),
        profileService.getRecommendationHistory(),
      ]);
      if (profileRes.status === 'fulfilled') setProfile(profileRes.value.data);
      if (recRes.status === 'fulfilled') setRecommendations(recRes.value.data);
      if (histRes.status === 'fulfilled') setHistory(histRes.value.data);
    } finally {
      setLoading(false);
    }
  };

  const handleRegenerate = async () => {
    setRegenerating(true);
    try {
      const res = await profileService.generateRecommendation({ regenerate: true });
      setRecommendations(res.data);
      await loadDashboard();
    } catch {
      alert('Failed to regenerate. Please try again.');
    } finally {
      setRegenerating(false);
    }
  };

  const initials = user?.full_name
    ? user.full_name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
    : user?.username?.slice(0, 2).toUpperCase() || 'U';

  if (loading) return (
    <Layout>
      <div className="dashboard-loading">
        <div className="loading-spinner" />
        <p>Loading your dashboard...</p>
      </div>
    </Layout>
  );

  return (
    <Layout>
      <div className="dashboard page-enter">
        {/* Header */}
        <div className="dashboard-header">
          <div>
            <p className="label-text">DASHBOARD</p>
            <h1 className="dashboard-title">Career Overview</h1>
            <p className="dashboard-sub">Your personalized AI-generated career insights</p>
          </div>
          <div className="header-actions">
            {profile && (
              <button
                className="btn-ghost"
                onClick={handleRegenerate}
                disabled={regenerating}
              >
                {regenerating ? 'Regenerating...' : '🔄 Regenerate'}
              </button>
            )}
            <button className="btn-primary" onClick={() => navigate('/chat')}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
              {profile ? 'Continue Chat' : 'Start Chat'}
            </button>
          </div>
        </div>

        {!profile ? (
          /* Empty state */
          <div className="empty-state card">
            <div className="empty-icon">🤖</div>
            <h2>No Profile Yet</h2>
            <p>Chat with CareerBot to build your profile and get personalized career recommendations.</p>
            <button className="btn-primary" onClick={() => navigate('/chat')}>Start Career Chat</button>
          </div>
        ) : (
          <>
            {/* Stats row */}
            <div className="stats-grid">
              <StatCard
                label="COMPANY"
                value="Codefinity Solutions"
                icon={<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="7" width="20" height="14" rx="2" /><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" /></svg>}
                accent
              />
              <StatCard
                label="ACTIVE ROLE"
                value="Career Explorer"
                icon={<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>}
              />
              <StatCard
                label="DEGREE"
                value={profile.degree || 'Not specified'}
                icon={<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>}
              />
              <StatCard
                label="TOP MATCH"
                value={recommendations ? `${recommendations.recommendations[0]?.match_score}%` : 'Generate first'}
                icon={<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>}
                accent
              />
            </div>

            {/* Tabs */}
            <div className="dashboard-tabs">
              {['recommendations', 'profile', 'history'].map(tab => (
                <button
                  key={tab}
                  className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab)}
                >
                  {tab === 'recommendations' && '🎯 Recommendations'}
                  {tab === 'profile' && '👤 My Profile'}
                  {tab === 'history' && '📋 History'}
                </button>
              ))}
            </div>

            {/* Tab content */}
            {activeTab === 'recommendations' && (
              <div className="tab-content">
                {!recommendations ? (
                  <div className="empty-state card">
                    <div className="empty-icon">🎯</div>
                    <h2>No Recommendations Yet</h2>
                    <p>Complete your career chat so we can generate personalized recommendations.</p>
                    <button className="btn-primary" onClick={() => navigate('/chat')}>Continue Chat</button>
                  </div>
                ) : (
                  <div className="rec-grid">
                    {recommendations.recommendations.map((rec, i) => (
                      <RecommendationCard key={i} rec={rec} rank={i} />
                    ))}
                  </div>
                )}
              </div>
            )}

            {activeTab === 'profile' && (
              <div className="tab-content">
                <div className="profile-grid">
                  <div className="card profile-main-card">
                    <div className="profile-avatar-lg">{initials}</div>
                    <h2 className="profile-name">{profile.name || user?.full_name || user?.username}</h2>
                    <p className="profile-degree">{profile.degree || 'Degree not specified'}</p>
                    {profile.institution && <p className="profile-institution">{profile.institution}</p>}
                    {profile.location && (
                      <p className="profile-location">
                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
                        </svg>
                        {profile.location}
                      </p>
                    )}
                    <div className="profile-status-row">
                      <span className={`profile-badge ${profile.profile_complete ? 'complete' : 'incomplete'}`}>
                        {profile.profile_complete ? '✓ Profile Complete' : '⚠ Profile Incomplete'}
                      </span>
                    </div>
                  </div>

                  <div className="profile-details">
                    {profile.skills?.length > 0 && (
                      <div className="card profile-section">
                        <p className="label-text">SKILLS</p>
                        <div className="tags-row">{profile.skills.map(s => <SkillTag key={s} label={s} />)}</div>
                      </div>
                    )}
                    {profile.interests?.length > 0 && (
                      <div className="card profile-section">
                        <p className="label-text">INTERESTS</p>
                        <div className="tags-row">{profile.interests.map(s => <SkillTag key={s} label={s} />)}</div>
                      </div>
                    )}
                    {profile.strengths?.length > 0 && (
                      <div className="card profile-section">
                        <p className="label-text">STRENGTHS</p>
                        <div className="tags-row">{profile.strengths.map(s => <SkillTag key={s} label={`💪 ${s}`} />)}</div>
                      </div>
                    )}
                    {profile.weaknesses?.length > 0 && (
                      <div className="card profile-section">
                        <p className="label-text">AREAS TO IMPROVE</p>
                        <div className="tags-row">{profile.weaknesses.map(s => <SkillTag key={s} label={`🎯 ${s}`} />)}</div>
                      </div>
                    )}
                    {profile.career_goals && (
                      <div className="card profile-section">
                        <p className="label-text">CAREER GOALS</p>
                        <p className="profile-goals-text">{profile.career_goals}</p>
                      </div>
                    )}
                    {profile.work_preference && (
                      <div className="card profile-section">
                        <p className="label-text">WORK PREFERENCE</p>
                        <p className="profile-goals-text" style={{ textTransform: 'capitalize' }}>{profile.work_preference}</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'history' && (
              <div className="tab-content">
                <div className="history-list">
                  {history.length === 0 ? (
                    <div className="empty-state card">
                      <div className="empty-icon">📋</div>
                      <h2>No History</h2>
                      <p>Your recommendation history will appear here.</p>
                    </div>
                  ) : (
                    history.map((h, i) => (
                      <div key={h.id} className="history-item card">
                        <div className="history-icon">{h.is_latest ? '⭐' : '📄'}</div>
                        <div className="history-info">
                          <p className="history-title">
                            Career Report #{history.length - i}
                            {h.is_latest && <span className="latest-tag">Latest</span>}
                          </p>
                          <p className="history-date">{new Date(h.generated_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</p>
                          <div className="history-careers">
                            {(h.recommendations || []).map((r, j) => (
                              <span key={j} className="history-career-chip">{r.career_name} · {r.match_score}%</span>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </Layout>
  );
}
