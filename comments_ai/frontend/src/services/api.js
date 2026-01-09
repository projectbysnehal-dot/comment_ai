/**
 * API Service Layer
 * Handles all backend API communication
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

/**
 * Extract YouTube video ID from URL
 */
export function extractYouTubeVideoId(url) {
  if (!url) return '';
  
  // If it's already a short ID (11 characters)
  if (/^[a-zA-Z0-9_-]{11}$/.test(url)) {
    return url;
  }
  
  // Extract from various URL formats
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})/,
    /youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})/,
  ];
  
  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) {
      return match[1];
    }
  }
  
  return url; // Return as-is if no pattern matches
}

/**
 * Comprehensive comment analysis
 * @param {string} platform - 'youtube', 'manual', etc.
 * @param {string|Array} source - YouTube URL/ID or array of comments
 * @param {boolean} demoMode - Use demo data
 * @returns {Promise<Object>} Analysis results
 */
export async function analyzeComprehensive(platform, source, demoMode = false, analysisMode = 'normal') {
  try {
    const response = await fetch(`${API_BASE_URL}/api/analyze-comprehensive`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        platform,
        source,
        demo_mode: demoMode,
        analysis_mode: analysisMode,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Analysis error:', error);
    throw error;
  }
}

/**
 * Chat using only computed summaries (Q&A)
 * @param {Object} analysisData - Comprehensive analysis results
 * @param {string} question - User question
 * @returns {Promise<Object>} Chat response
 */
export async function chatWithAnalysisSummaries(analysisData, question) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        sentiment: analysisData?.sentiment || null,
        most_talked_topics: analysisData?.most_talked_topics || [],
        viral_comments: analysisData?.viral_comments || [],
        repeated_questions: analysisData?.repeated_questions || [],
        final_insight: analysisData?.final_insight || null,
        question,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Chat error:', error);
    throw error;
  }
}

/**
 * Health check
 * @returns {Promise<boolean>} True if API is healthy
 */
export async function checkHealth() {
  try {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.ok;
  } catch (error) {
    console.error('Health check failed:', error);
    return false;
  }
}

