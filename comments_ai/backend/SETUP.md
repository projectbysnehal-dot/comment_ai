# Comment AI - Setup Guide

## Quick Start

### 1. Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd comment_ai
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   - ✅ **Already configured!** The `.env` file has been created with your API keys.
   - If you need to update keys, edit the `.env` file directly or run:
     ```bash
     python setup_env.py
     ```
   - The `.env` file contains:
     ```
     OPENROUTER_API_KEY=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
     YOUTUBE_API_KEY=AIzaSyCboJ7LIVxamnVhfl0eRLRkHWhzizn7mR8
     ```

4. **Get OpenRouter API Key:**
   - Visit: https://openrouter.ai/keys
   - Sign up and create an API key
   - Free tier models are available (e.g., `google/gemini-flash-1.5`)

5. **Run the backend:**
   ```bash
   uvicorn main:app --reload --port 8000
   ```

   The API will be available at: `http://localhost:8000`

### 2. Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd UI
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Configure API URL (optional):**
   - Create a `.env` file in the `UI` directory
   - Add: `VITE_API_BASE_URL=http://localhost:8000`
   - (Default is already set to `http://localhost:8000`)

4. **Run the frontend:**
   ```bash
   npm run dev
   ```

   The frontend will be available at: `http://localhost:5173` (or similar)

## Usage

### Demo Mode
1. Open the frontend
2. Check "Demo Mode" checkbox
3. Click "Analyze Comments"
4. View sample analysis results

### Real Analysis
1. Open the frontend
2. Paste a YouTube video URL (or video ID)
3. Click "Analyze Comments"
4. Wait for analysis to complete
5. View comprehensive results:
   - Sentiment distribution
   - Top topics
   - Viral comments
   - Repeated questions
   - Final AI insight

### AI Chat
- After analysis, use the AI Chat section
- Ask questions about the analyzed comments
- AI responds based only on the comment data

## API Endpoints

### Main Endpoint
- **POST** `/api/analyze-comprehensive`
  - Request body:
    ```json
    {
      "platform": "youtube",
      "source": "VIDEO_ID_OR_URL",
      "demo_mode": false
    }
    ```
  - Response: Complete analysis object

### Other Endpoints
- **POST** `/api/sentiment-only` - Sentiment analysis only
- **POST** `/api/topics-only` - Topics extraction only
- **POST** `/api/viral-comments` - Viral comment detection
- **POST** `/api/repeated-questions` - Question detection
- **POST** `/api/chat` - Q&A with comments
- **GET** `/health` - Health check

## Troubleshooting

### Backend Issues
- **OpenRouter API Error**: Check your API key in `.env`
- **YouTube API Error**: Ensure YouTube API key is set if using YouTube
- **Import Errors**: Make sure all dependencies are installed

### Frontend Issues
- **API Connection Error**: Check that backend is running on port 8000
- **CORS Error**: Backend CORS is configured for `*`, should work
- **Build Errors**: Run `npm install` again

## Model Configuration

Default model: `google/gemini-flash-1.5` (free on OpenRouter)

To change model, edit `gpt_service.py`:
```python
DEFAULT_MODEL = "your-preferred-model"
```

Free models available on OpenRouter:
- `google/gemini-flash-1.5`
- `meta-llama/llama-3.2-3b-instruct:free`
- `microsoft/phi-3-mini-128k-instruct:free`

## Notes

- Demo mode uses static sample data (no API calls)
- Real analysis requires OpenRouter API key
- YouTube analysis requires YouTube API key
- Analysis may take 30-60 seconds depending on comment volume

