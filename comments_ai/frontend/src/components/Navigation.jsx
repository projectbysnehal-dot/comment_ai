import React from 'react'
import './Navigation.css'

const Navigation = () => {
  return (
    <nav className="navigation">
      <div className="nav-container">
        <div className="logo">
          <span className="logo-icon">💬</span>
          <span className="logo-text">CommentAI</span>
        </div>
        <ul className="nav-menu">
          <li><a href="#home" className="active">Home</a></li>
          <li><a href="#features">Features</a></li>
          <li><a href="#demo">Demo</a></li>
          <li><a href="#about">About</a></li>
        </ul>
      </div>
    </nav>
  )
}

export default Navigation

