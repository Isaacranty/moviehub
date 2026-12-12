# CineSport Hub 🎬⚽🎵

CineSport Hub is a high-performance, full-stack entertainment discovery and streaming web application. It features multi-server video embedding, live football scores, music soundtracks, Luganda VJ translation hubs, offline PWA capabilities, and rich multi-database ratings.

## 🚀 Key Features
- **Multi-Server Streaming**: 7 redundant video streaming partners (VidLink, VidSrc, Embed.su, AutoEmbed, 2Embed) with adaptive quality.
- **Universal Search & Era Filters**: Live global TMDB search and dynamic decade/era filtering from the 1960s to 2026.
- **Music Hub**: Audio soundtracks, classical music, synthwave radio, and live concerts.
- **Live Football Scores**: Real-time Premier League fixtures and match scores.
- **Compliance & Privacy**: Privacy policy, Terms of use, DMCA takedown notice, account deletion, and TMDB attribution.

## 🛠️ Getting Started

### Backend (FastAPI)
1. Navigate to `backend/`:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

### Frontend
Open `index.html` in any modern web browser or deploy to GitHub Pages / Netlify / Vercel.
