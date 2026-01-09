import React, { useState, useRef, useEffect } from 'react'
import { chatWithAnalysisSummaries } from '../services/api'
import './AIChat.css'

const AIChat = ({ analysisData = null }) => {
  const [messages, setMessages] = useState([
    {
      id: 1,
      type: 'ai',
      content: 'Hello! Ask me anything about the analyzed results, and I’ll answer based on the summaries.'
    }
  ])
  const [inputValue, setInputValue] = useState('')
  const [isTyping, setIsTyping] = useState(false)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async (e) => {
    e.preventDefault()
    if (!inputValue.trim() || isTyping) return

    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: inputValue.trim()
    }

    setMessages(prev => [...prev, userMessage])
    const question = inputValue.trim()
    setInputValue('')
    setIsTyping(true)

    try {
      if (!analysisData) {
        const aiResponse = {
          id: Date.now() + 1,
          type: 'ai',
          content: 'Please run the analysis first so I can answer using the computed summaries.'
        }
        setMessages(prev => [...prev, aiResponse])
        setIsTyping(false)
        return
      }

      const response = await chatWithAnalysisSummaries(analysisData, question)
      
      const aiResponse = {
        id: Date.now() + 1,
        type: 'ai',
        content: response.answer || 'On the basis of the analyzed comments... I can’t generate an answer right now. Please try again.'
      }
      setMessages(prev => [...prev, aiResponse])
    } catch (error) {
      console.error('Chat error:', error)
      const aiResponse = {
        id: Date.now() + 1,
        type: 'ai',
        content: `Sorry, I encountered an error: ${error.message}. Please try again.`
      }
      setMessages(prev => [...prev, aiResponse])
    } finally {
      setIsTyping(false)
    }
  }

  return (
    <section className="ai-chat-section fade-in">
      <div className="chat-container">
        <div className="chat-header">
          <div className="chat-badge">
            <span className="badge-icon">🤖</span>
            <span>AI answers based on analyzed summaries</span>
          </div>
          <h3 className="chat-title">AI Chat Mode</h3>
          <p className="chat-subtitle">Ask questions about the analysis results</p>
        </div>

        <div className="chat-wrapper">
          <div className="chat-messages">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`message ${message.type === 'user' ? 'user-message' : 'ai-message'}`}
              >
                <div className="message-avatar">
                  {message.type === 'user' ? '👤' : '🤖'}
                </div>
                <div className="message-content">
                  <div className="message-text">{message.content}</div>
                  <div className="message-time">
                    {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </div>
                </div>
              </div>
            ))}
            
            {isTyping && (
              <div className="message ai-message">
                <div className="message-avatar">🤖</div>
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={handleSend} className="chat-input-form">
            <div className="chat-input-wrapper">
              <input
                ref={inputRef}
                type="text"
                className="chat-input"
                placeholder="Ask a question about the analysis..."
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                disabled={isTyping}
              />
              <button
                type="submit"
                className="chat-send-button"
                disabled={!inputValue.trim() || isTyping}
              >
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="22" y1="2" x2="11" y2="13"></line>
                  <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                </svg>
              </button>
            </div>
            <p className="chat-disclaimer">
              Responses are generated only from computed summaries, not external knowledge.
            </p>
          </form>
        </div>
      </div>
    </section>
  )
}

export default AIChat

