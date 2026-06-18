# ⬇ Autopost

Download and process images/videos from public social media accounts (Instagram, TikTok, Facebook). Add random color variations to images and background music to videos — all stored on your local machine in human-readable JSON files.

## Features

- **Multi-platform**: Instagram (instaloader), TikTok + Facebook (yt-dlp)
- **Image processing**: Random slight variations to brightness, contrast, saturation, and hue
- **Video processing**: Mix background music with original audio (volume ducking)
- **Zero database**: All state in JSON files (`backend/data/`) — editable in Notepad
- **Scheduler**: Auto-checks accounts on configurable intervals
- **Web UI**: Browse, inspect, and manage everything from a browser

## Requirements

- **Python 3.10+**
- **FFmpeg** (for video processing)

### Install FFmpeg

```bash
# Windows
winget install FFmpeg

# macOS
brew install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt install ffmpeg
```

## Quick Start

```bash
# 1. Navigate to the backend directory
cd backend

# 2. (Optional) Create a virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 5. Open the app
# http://127.0.0.1:8000
```

## How It Works

### Data Flow

```
Add Account → Scheduler checks for new posts
                    ↓
            Download metadata (PostData)
                    ↓
            Download media → storage/originals/
                    ↓
            Auto-process → storage/processed/
                    ↓
            Browse in UI (original vs processed)
```

### File Storage

All state is in `backend/data/`:

| File | Content |
|------|---------|
| `accounts.json` | Monitored accounts (platform, username, interval) |
| `posts.json` | All downloaded posts (metadata, file paths, status) |
| `jobs.jsonl` | Append-only activity log |
| `config.json` | Processing settings |

Media files go to `backend/storage/`:
- `originals/` — raw downloads
- `processed/` — modified output (color-adjusted images, videos with music)
- `audio/` — user-uploaded music tracks

## API Overview

| Endpoint | Methods |
|----------|---------|
| `/api/accounts` | GET all, POST create |
| `/api/accounts/{id}` | GET, PUT, DELETE |
| `/api/accounts/{id}/scan` | POST — trigger scan |
| `/api/posts` | GET — list with filters |
| `/api/posts/{id}` | GET, DELETE |
| `/api/posts/{id}/original` | GET — stream file |
| `/api/posts/{id}/processed` | GET — stream file |
| `/api/posts/{id}/reprocess` | POST — re-run processor |
| `/api/jobs` | GET — job history |
| `/api/settings` | GET, PUT — processing config |
| `/api/audio` | GET, POST upload, DELETE |
| `/api/health` | GET |
| `/api/stats` | GET — dashboard counts |

## Project Structure

```
Autopost/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings (env vars)
│   │   ├── store.py             # JSON file persistence
│   │   ├── schemas.py           # Pydantic validation
│   │   ├── orchestrator.py      # scan → download → process
│   │   ├── scheduler.py         # Periodic account checking
│   │   ├── routers/             # API endpoint modules
│   │   ├── downloaders/         # Instagram, TikTok, Facebook
│   │   ├── processors/          # Image (Pillow), Video (moviepy)
│   │   └── static/audio/        # Built-in royalty-free tracks
│   ├── data/                    # JSON data files (persistent state)
│   ├── storage/                 # Media files (gitignored)
│   └── requirements.txt
└── frontend/
    ├── index.html               # SPA shell
    ├── css/style.css             # Dark theme styles
    └── js/
        ├── app.js               # Hash router
        ├── api.js               # Fetch wrapper
        └── components/          # Page components
```

## Configuration

Environment variables (prefix `AUTOPOST_`):

| Variable | Default | Description |
|----------|---------|-------------|
| `AUTOPOST_HOST` | `127.0.0.1` | Bind address |
| `AUTOPOST_PORT` | `8000` | Server port |
| `AUTOPOST_DATA_DIR` | `data` | JSON files directory |
| `AUTOPOST_STORAGE_DIR` | `storage` | Media files directory |

Processing settings are managed through the UI (`/api/settings`) or by editing `data/config.json`.

## Limitations

- **Facebook**: Works best with public video pages. Facebook restricts unauthenticated access aggressively — results may vary.
- **Instagram**: Only public profiles. Instagram may rate-limit requests.
- **TikTok**: Public profiles only. yt-dlp handles extraction but may need periodic `pip install --upgrade yt-dlp`.

## License

MIT
