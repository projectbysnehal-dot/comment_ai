# CommentAI - YouTube Comments Analyzer

A modern, demo-ready web UI for analyzing YouTube video comments and providing AI-powered insights.

## Features

- **Sentiment Analysis**: Visual breakdown of positive, neutral, and negative comments
- **Topic Extraction**: Identifies most discussed topics from comments
- **Question Clustering**: Groups similar questions asked by viewers
- **AI Chat Mode**: Ask questions about comments and get AI responses based solely on comment data

## Tech Stack

- React 18
- Vite (build tool)
- Modern CSS with custom properties
- No backend required (demo mode with mock data)

## Getting Started

### Prerequisites

- Node.js (v16 or higher)
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm run dev
```

3. Open your browser and navigate to `http://localhost:5173`

### Build for Production

```bash
npm run build
```

The built files will be in the `dist` directory.

## Project Structure

```
├── src/
│   ├── components/          # React components
│   │   ├── Navigation.jsx   # Top navigation bar
│   │   ├── Hero.jsx         # Landing page with URL input
│   │   ├── ResultsDashboard.jsx  # Analysis results display
│   │   ├── AIChat.jsx       # AI chat interface
│   │   └── Footer.jsx       # Footer component
│   ├── data/
│   │   └── demoData.js      # Mock data for demo
│   ├── App.jsx              # Main app component
│   ├── main.jsx             # Entry point
│   └── index.css            # Global styles
├── index.html
├── package.json
└── vite.config.js
```

## Usage

1. **Enter a YouTube URL**: Paste any YouTube video URL in the input field (demo mode accepts any URL)
2. **Click "Analyze Comments"**: The app will simulate analysis and show results
3. **View Results**: See sentiment breakdown, topics, and common questions
4. **Try AI Chat**: Ask questions about the comments in the chat interface

## Demo Features

- Smooth animations and transitions
- Loading states with spinners
- Responsive design (mobile-friendly)
- Professional UI with modern design patterns
- No external API calls required

## Notes

This is an academic project demo. All data is pre-configured for demonstration purposes.

## License

Built for educational purposes.

