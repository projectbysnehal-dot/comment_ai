import React, { useState } from 'react'
import Navigation from './components/Navigation'
import Hero from './components/Hero'
import ResultsDashboard from './components/ResultsDashboard'
import AIChat from './components/AIChat'
import Footer from './components/Footer'
import { analyzeComprehensive } from './services/api'
import './App.css'

function App() {
  const [showResults, setShowResults] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysisData, setAnalysisData] = useState(null)
  const [error, setError] = useState(null)

  const handleAnalyze = async (platform, source, demoMode = false, analysisMode = 'normal') => {
    setIsAnalyzing(true)
    setError(null)
    setShowResults(false)
    
    try {
      const result = await analyzeComprehensive(platform, source, demoMode, analysisMode)
      
      if (result.success) {
        setAnalysisData(result)
        setShowResults(true)
        
        // Smooth scroll to results
        setTimeout(() => {
          const resultsSection = document.getElementById('results-section')
          if (resultsSection) {
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' })
          }
        }, 100)
      } else {
        setError(result.error || 'Analysis failed. Please try again.')
      }
    } catch (err) {
      console.error('Analysis error:', err)
      setError(err.message || 'Failed to analyze comments. Please check your connection and try again.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  return (
    <div className="App">
      <Navigation />
      <Hero 
        onAnalyze={handleAnalyze} 
        isAnalyzing={isAnalyzing}
        error={error}
      />
      {showResults && analysisData && (
        <div id="results-section">
          <ResultsDashboard analysisData={analysisData} />
          <AIChat analysisData={analysisData} />
        </div>
      )}
      <Footer />
    </div>
  )
}

export default App

