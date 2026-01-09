import React, { useState, useMemo } from 'react'
import './ResultsDashboard.css'

const ResultsDashboard = ({ analysisData }) => {
  const [searchQuery, setSearchQuery] = useState('')
  const [sortBy, setSortBy] = useState('comments') // 'comments', 'percentage', 'alphabetical'
  const [showAll, setShowAll] = useState(false)

  if (!analysisData) {
    return (
      <section className="results-dashboard">
        <div className="dashboard-container">
          <p>No analysis data available.</p>
        </div>
      </section>
    )
  }

  const {
    sentiment,
    topics,
    most_talked_topics,
    viral_comments,
    repeated_questions,
    final_insight,
    total_comments_analyzed,
    demo_mode
  } = analysisData

  // Filter and sort topics
  const filteredAndSortedTopics = useMemo(() => {
    if (!most_talked_topics || most_talked_topics.length === 0) return []

    let filtered = most_talked_topics

    // Apply search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase()
      filtered = filtered.filter(topic =>
        topic.topic.toLowerCase().includes(query) ||
        topic.explanation.toLowerCase().includes(query)
      )
    }

    // Apply sorting
    const sorted = [...filtered].sort((a, b) => {
      switch (sortBy) {
        case 'comments':
          return b.comment_count - a.comment_count
        case 'percentage':
          return b.percentage - a.percentage
        case 'alphabetical':
          return a.topic.localeCompare(b.topic)
        default:
          return 0
      }
    })

    return sorted
  }, [most_talked_topics, searchQuery, sortBy])

  // Limit display to top 10 initially
  const displayedTopics = showAll ? filteredAndSortedTopics : filteredAndSortedTopics.slice(0, 10)
  const hasMoreTopics = filteredAndSortedTopics.length > 10

  // Get topic icon based on topic name
  const getTopicIcon = (topicName) => {
    const name = topicName.toLowerCase()
    if (name.includes('ai') || name.includes('tech') || name.includes('technology')) return '🤖'
    if (name.includes('learn') || name.includes('education') || name.includes('tutorial')) return '📚'
    if (name.includes('health') || name.includes('fitness')) return '💪'
    if (name.includes('entertainment') || name.includes('music') || name.includes('video')) return '🎬'
    if (name.includes('praise') || name.includes('feedback') || name.includes('good')) return '👍'
    if (name.includes('criticism') || name.includes('issue') || name.includes('problem')) return '⚠️'
    return '💬'
  }

  return (
    <section className="results-dashboard fade-in">
      <div className="dashboard-container">
        <div className="dashboard-header">
          <h2>Analysis Results</h2>
          <p className="subtitle">
            {demo_mode 
              ? 'Demo Mode - Sample Analysis' 
              : `Analyzed from ${total_comments_analyzed || 0} comments • ${
                  analysisData?.analysis_mode === 'deep'
                    ? 'Deep Analysis (1000 comments)'
                    : analysisData?.analysis_mode === 'full'
                      ? 'Full Analysis (all comments)'
                      : 'Fast Analysis (300 comments)'
                }`}
          </p>
        </div>

        {/* Sentiment Analysis Section */}
        <div className="section sentiment-section">
          <h3 className="section-title">📊 Sentiment Analysis</h3>
          <div className="sentiment-cards">
            <div className="sentiment-card positive">
              <div className="sentiment-icon">😊</div>
              <div className="sentiment-info">
                <div className="sentiment-label">Positive</div>
                <div className="sentiment-percentage">{sentiment?.positive || 0}%</div>
              </div>
              <div className="sentiment-bar">
                <div 
                  className="sentiment-fill positive-fill"
                  style={{ width: `${sentiment?.positive || 0}%` }}
                ></div>
              </div>
            </div>
            
            <div className="sentiment-card neutral">
              <div className="sentiment-icon">😐</div>
              <div className="sentiment-info">
                <div className="sentiment-label">Neutral</div>
                <div className="sentiment-percentage">{sentiment?.neutral || 0}%</div>
              </div>
              <div className="sentiment-bar">
                <div 
                  className="sentiment-fill neutral-fill"
                  style={{ width: `${sentiment?.neutral || 0}%` }}
                ></div>
              </div>
            </div>
            
            <div className="sentiment-card negative">
              <div className="sentiment-icon">😠</div>
              <div className="sentiment-info">
                <div className="sentiment-label">Negative</div>
                <div className="sentiment-percentage">{sentiment?.negative || 0}%</div>
              </div>
              <div className="sentiment-bar">
                <div 
                  className="sentiment-fill negative-fill"
                  style={{ width: `${sentiment?.negative || 0}%` }}
                ></div>
              </div>
            </div>
          </div>
          <p className="section-caption">Based on {sentiment?.total || 0} analyzed comments</p>
        </div>

        {/* Most Talked Topics Section - Modern Card Design */}
        <div className="section topics-section">
          <div className="topics-section-header">
            <h3 className="section-title">🗂️ Most Talked Topics</h3>
            <p className="section-subtitle">AI-powered semantic topic analysis</p>
          </div>

          {most_talked_topics && most_talked_topics.length > 0 ? (
            <>
              {/* Search and Sort Controls */}
              <div className="topics-controls">
                <div className="search-container">
                  <input
                    type="text"
                    className="topics-search"
                    placeholder="🔍 Search topics..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
                <div className="sort-container">
                  <label htmlFor="sort-select">Sort by:</label>
                  <select
                    id="sort-select"
                    className="sort-select"
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                  >
                    <option value="comments">Most Comments</option>
                    <option value="percentage">Highest Percentage</option>
                    <option value="alphabetical">Alphabetical</option>
                  </select>
                </div>
              </div>

              {/* Topics Grid */}
              <div className="topics-grid">
                {displayedTopics.map((topic, index) => (
                  <div key={index} className="topic-card">
                    <div className="topic-card-header">
                      <div className="topic-icon">{getTopicIcon(topic.topic)}</div>
                      <div className="topic-title-wrapper">
                        <h4 className="topic-title">{topic.topic}</h4>
                        <span className="topic-rank">#{index + 1}</span>
                      </div>
                    </div>
                    
                    <div className="topic-stats">
                      <div className="topic-stat-item">
                        <span className="stat-label">Comments</span>
                        <span className="stat-value">{topic.comment_count}</span>
                      </div>
                      <div className="topic-stat-item">
                        <span className="stat-label">Share</span>
                        <span className="stat-value">{topic.percentage}%</span>
                      </div>
                    </div>

                    <div className="topic-progress">
                      <div className="progress-bar">
                        <div 
                          className="progress-fill"
                          style={{ width: `${topic.percentage}%` }}
                        ></div>
                      </div>
                    </div>

                    <p className="topic-insight">{topic.explanation}</p>
                  </div>
                ))}
              </div>

              {/* View More Button */}
              {hasMoreTopics && !showAll && (
                <div className="view-more-container">
                  <button 
                    className="view-more-btn"
                    onClick={() => setShowAll(true)}
                  >
                    View All {filteredAndSortedTopics.length} Topics →
                  </button>
                </div>
              )}

              {showAll && hasMoreTopics && (
                <div className="view-more-container">
                  <button 
                    className="view-more-btn"
                    onClick={() => setShowAll(false)}
                  >
                    Show Less ↑
                  </button>
                </div>
              )}

              <p className="section-caption">
                {filteredAndSortedTopics.length} topic{filteredAndSortedTopics.length !== 1 ? 's' : ''} identified through GPT semantic analysis
              </p>
            </>
          ) : (
            <p className="section-caption">No topics identified</p>
          )}
        </div>

        {/* Viral Comments Section */}
        <div className="section viral-section">
          <h3 className="section-title">🔥 Most Viral / Impactful Comments</h3>
          {viral_comments && viral_comments.length > 0 ? (
            <>
              <div className="viral-comments-list">
                {viral_comments.map((item, index) => (
                  <div key={index} className="viral-comment-item">
                    <div className="viral-comment-header">
                      <span className="viral-score">Impact Score: {item.score ? Math.round(item.score) : 0}</span>
                      {item.engagement && (
                        <div className="engagement-metrics">
                          <span title="Likes" className="metric-item">❤️ {item.engagement.likes || 0}</span>
                          <span title="Replies" className="metric-item">💬 {item.engagement.replies || 0}</span>
                          <span title="Shares" className="metric-item">🔁 {item.engagement.shares || 0}</span>
                        </div>
                      )}
                    </div>
                    <p className="viral-comment-text">"{item.comment}"</p>
                    <p className="viral-reason">{item.reason}</p>
                  </div>
                ))}
              </div>
              <p className="section-caption">Comments ranked by engagement metrics & AI analysis</p>
            </>
          ) : (
            <p className="section-caption">No viral comments identified</p>
          )}
        </div>

        {/* Questions Section */}
        <div className="section questions-section">
          <h3 className="section-title">❓ Repeatedly Asked Questions</h3>
          {repeated_questions && repeated_questions.length > 0 ? (
            <>
              <div className="questions-table">
                <div className="questions-header">
                  <div className="question-col">Question</div>
                  <div className="count-col">Mentions</div>
                </div>
                {repeated_questions.map((item, index) => (
                  <div key={index} className="question-row">
                    <div className="question-col">
                      <div className="question-text">{item.question_text && item.question_text.trim() ? item.question_text : "Question text unavailable"}</div>
                      {item.variations && item.variations.length > 0 && (
                        <div className="question-variations">
                          <small>Variations: {item.variations.join(', ')}</small>
                        </div>
                      )}
                    </div>
                    <div className="count-col">
                      <span className="count-badge">Asked {(item.repetition_count ?? item.count ?? 0)} times</span>
                    </div>
                  </div>
                ))}
              </div>
              <p className="section-caption">AI-clustered questions from comments</p>
            </>
          ) : (
            <p className="section-caption">No repeated questions found</p>
          )}
        </div>

        {/* Final Insight Section */}
        {final_insight && (
          <div className="section insight-section">
            <h3 className="section-title">💡 Final AI Insight</h3>
            <div className="insight-content">
              {final_insight.summary && (
                <div className="insight-summary">
                  <h4>Executive Summary</h4>
                  <p>{final_insight.summary}</p>
                </div>
              )}
              
              {final_insight.key_findings && final_insight.key_findings.length > 0 && (
                <div className="insight-findings">
                  <h4>Key Findings</h4>
                  <ul>
                    {final_insight.key_findings.map((finding, index) => (
                      <li key={index}>{finding}</li>
                    ))}
                  </ul>
                </div>
              )}
              
              {final_insight.patterns && final_insight.patterns.length > 0 && (
                <div className="insight-patterns">
                  <h4>Notable Patterns</h4>
                  <ul>
                    {final_insight.patterns.map((pattern, index) => (
                      <li key={index}>{pattern}</li>
                    ))}
                  </ul>
                </div>
              )}
              
              {final_insight.insights && final_insight.insights.length > 0 && (
                <div className="insight-recommendations">
                  <h4>Actionable Insights</h4>
                  <ul>
                    {final_insight.insights.map((insight, index) => (
                      <li key={index}>{insight}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
            <p className="section-caption">AI-generated analytical summary</p>
          </div>
        )}
      </div>
    </section>
  )
}

export default ResultsDashboard
