# Hermes Agent on Railway - Deployment Guide

## Overview
Deploy Hermes Agent as a persistent gateway service on Railway with health checks, auto-restart, and persistent configuration storage.

## Architecture
```
┌─────────────────┐     ┌──────────────────────┐     ┌─────────────────┐
│   Railway       │────▶│  FastAPI Wrapper     │────▶│  Hermes Gateway │
│   (Health Check)│     │  (Port 8000)         │     │  (Background)   │
└─────────────────┘     └──────────────────────┘     └─────────────────┘
                                │
                                ▼
                        ┌──────────────────┐
                        │  Persistent      │
                        │  Volume: /data   │
                        │  (Hermes Config) │
                        └──────────────────┘
```

## Prerequisites
- Railway account (railway.app)
- GitHub account
- LLM API Keys: **Gemini** and/or **OpenRouter**
- Telegram Bot Token (from @BotFather) - if using Telegram gateway

## Quick Deploy (3 Steps)

### 1. Push to GitHub
```bash
# On your local machine (WSL/Windows)
cd /path/to/hermes-railway
git init
git add .
git commit -m "Hermes Agent Railway deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/hermes-agent-railway.git
git push -u origin main
```

### 2. Deploy on Railway
1. Go to [railway.app](https://railway.app) → Login with GitHub
2. Click **"New Project"** → **"Deploy from GitHub repo"**
3. Select your `hermes-agent-railway` repository
4. Railway will auto-detect the `Dockerfile`

### 3. Configure Environment Variables
In Railway Dashboard → Your Service → **Variables** tab, add:

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | From Google AI Studio |
| `OPENROUTER_API_KEY` | ✅ Yes | From OpenRouter.ai |
| `TELEGRAM_BOT_TOKEN` | ✅* | From @BotFather (*if using Telegram) |
| `PHOTON_CONFIG` | Optional | JSON config for Photon/iMessage |
| `HERMES_CMD` | Optional | Default: `hermes gateway start` |

### 4. Add Persistent Volume (CRITICAL)
1. Dashboard → Your Service → **Settings**
2. Scroll to **"Volumes"** section
3. Click **"Add Volume"**
4. **Mount Path**: `/data/hermes`
5. **Size**: 1GB (or more)
6. This persists Hermes config, logs, and session data across redeploys!

### 5. Deploy & Verify
- Click **Deploy** (or auto-deploys on push)
- Check **Logs** tab for startup messages
- Visit your Railway URL: `https://your-app.railway.app/health`
- Should return: `{"status":"ok","service":"hermes-agent","hermes_running":true}`

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | - | Google Gemini API key |
| `OPENROUTER_API_KEY` | - | OpenRouter API key |
| `TELEGRAM_BOT_TOKEN` | - | Telegram bot token |
| `PHOTON_CONFIG` | - | Photon gateway config (JSON) |
| `HERMES_CONFIG_DIR` | `/data/hermes` | Config directory |
| `HERMES_DATA_DIR` | `/data/hermes` | Data directory |
| `HERMES_CMD` | `hermes gateway start` | Hermes startup command |
| `PORT` | `8000` | HTTP port (auto-set by Railway) |

## Hermes Installation Notes

**Important**: The Dockerfile assumes `hermes-agent` is available via `pip install hermes-agent`. If not yet published to PyPI, you have two options:

### Option A: Install from Local Source (Recommended)
```dockerfile
# In Dockerfile, replace the pip install line with:
COPY ../hermes-source /tmp/hermes-source
RUN pip install /tmp/hermes-source
```

### Option B: Install from GitHub
```dockerfile
RUN pip install git+https://github.com/nousresearch/hermes-agent.git
```

Update the `Dockerfile` accordingly before deploying.

## Local Development
```bash
# Create virtual env
python -m venv venv
source venv/bin/activate

# Install deps
pip install -r requirements.txt
# pip install -e /path/to/hermes-source  # if local source

# Set env vars
export GEMINI_API_KEY=xxx
export OPENROUTER_API_KEY=xxx
export TELEGRAM_BOT_TOKEN=xxx
export HERMES_CONFIG_DIR=./data/hermes

# Run
python hermes_wrapper.py
```

## Troubleshooting

### Hermes not starting (health check fails)
1. Check **Logs** tab for error messages
2. Common issues:
   - `hermes` command not found → Fix Dockerfile installation
   - Missing API keys → Check Variables tab
   - Config dir permission → Ensure volume mounted at `/data/hermes`

### Hermes gateway crashes
- Check logs for Python tracebacks
- Verify API keys are valid and have quota
- Ensure `HERMES_CMD` matches your Hermes version

### Volume not persisting
- Verify mount path is exactly `/data/hermes` in Railway Settings
- Check `HERMES_CONFIG_DIR=/data/hermes` in Variables

## Updating
Just push to GitHub:
```bash
git add .
git commit -m "Update config"
git push
```
Railway auto-redeploys on push to main.

## Cost
- Railway Hobby Plan: **$5/month** (includes $5 usage credit)
- Typical Hermes gateway: ~$1-3/month depending on usage
- Volume storage: ~$0.10/GB/month

## Support
- Check Railway logs first
- Hermes docs: https://hermes-agent.nousresearch.com
- Railway docs: https://docs.railway.app