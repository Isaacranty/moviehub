# CineSport Hub & MovieBay — Complete API Inventory

This document lists all the APIs, endpoints, and data providers integrated into the application to power movies, TV series, live football scores, and streaming sources.

---

## 1. TMDB API (The Movie Database)
Used for discovering movies, TV shows, cast details, posters, backdrops, and seasonal metadata.
- **Base URL:** `https://api.themoviedb.org/3`
- **Image CDN:** `https://image.tmdb.org/t/p/w500` (or `w780`, `w1280`, `original`)
- **Key Endpoints:**
  - Trending Movies: `/trending/movie/day`
  - Popular TV Series: `/tv/popular`
  - Search: `/search/multi?query={query}`
  - TV Seasons/Episodes: `/tv/{tv_id}/season/{season_number}`

---

## 2. ESPN Live Soccer Scoreboard API
Used for real-time live football scores, fixtures, match clocks, statuses, and venues.
- **Base Endpoint:** `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard`
- **Supported Leagues (`league` param):**
  - Premier League: `eng.1`
  - UEFA Champions League: `uefa.champions`
  - La Liga: `esp.1`
  - Serie A: `ita.1`
  - Bundesliga: `ger.1`
  - Ligue 1: `fra.1`
  - MLS: `usa.1`

---

## 3. Internet Archive Search & Metadata APIs
Used for public-domain cinema, classic films, and archive video playback.
- **Advanced Search API:** `https://archive.org/advancedsearch.php?q={query}&output=json`
- **Metadata API:** `https://archive.org/metadata/{identifier}`
- **File Download/Stream URL:** `https://archive.org/download/{identifier}/{file_name}`

---

## 4. Multi-Server Video Embed APIs
Used for multi-server movie and TV episode streaming playback.
- **Vidsrc:**
  - Movie: `https://vidsrc.me/embed/movie/{tmdb_id}`
  - TV Episode: `https://vidsrc.me/embed/tv/{tmdb_id}/{season}/{episode}`
- **AutoEmbed:**
  - Movie: `https://autoembed.co/movie/tmdb/{tmdb_id}`
  - TV Episode: `https://autoembed.co/tv/tmdb/{tmdb_id}/{season}/{episode}`
- **2Embed:**
  - Movie: `https://www.2embed.cc/embed/{tmdb_id}`
  - TV Episode: `https://www.2embed.cc/embedtv/{tmdb_id}&s={season}&e={episode}`

---

## 5. P2P WebTorrent & Torrent Indexer Directories
Used for decentralized torrent streaming and torrent search directory links.
- **WebTorrent Trackers (BitTorrent DHT / WebRTC WebSockets):**
  - `wss://tracker.openwebtorrent.com`
  - `wss://tracker.btorrent.xyz`
  - `wss://tracker.fastcast.nz`
- **Torrent Search Indexer Hubs:** 1337x, YTS, Torlock, LimeTorrents, BTDB, Zooqle.
