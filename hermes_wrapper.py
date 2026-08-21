"""
Hermes Agent Wrapper for Railway Deployment

This wrapper provides:
1. Health check endpoints for Railway
2. Starts Hermes gateway as a background process
3. Manages environment variables and config
4. Graceful shutdown handling
"""

import os
import sys
import asyncio
import subprocess
import signal
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("hermes-railway")

app = FastAPI(title="Hermes Agent on Railway", version="1.0.0")

# Global process reference
hermes_process: Optional[subprocess.Popen] = None
shutdown_event = asyncio.Event()


class HealthResponse(BaseModel):
    status: str
    service: str
    hermes_running: bool
    version: str = "1.0.0"


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - basic health check"""
    return HealthResponse(
        status="ok",
        service="hermes-agent",
        hermes_running=hermes_process is not None and hermes_process.poll() is None
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Detailed health check for Railway"""
    hermes_alive = hermes_process is not None and hermes_process.poll() is None
    return HealthResponse(
        status="ok" if hermes_alive else "degraded",
        service="hermes-agent",
        hermes_running=hermes_alive
    )


@app.get("/ready")
async def readiness_check():
    """Readiness probe - returns 200 only if Hermes is fully started"""
    hermes_alive = hermes_process is not None and hermes_process.poll() is None
    if not hermes_alive:
        raise HTTPException(status_code=503, detail="Hermes gateway not ready")
    return {"ready": True}


async def start_hermes_gateway():
    """Start Hermes gateway as a background process"""
    global hermes_process
    
    # Build command from environment
    hermes_cmd = os.environ.get("HERMES_CMD", "hermes gateway start")
    cmd_parts = hermes_cmd.split()
    
    # Prepare environment
    env = os.environ.copy()
    
    # Ensure Hermes config directory exists
    config_dir = Path(env.get("HERMES_CONFIG_DIR", "/data/hermes"))
    config_dir.mkdir(parents=True, exist_ok=True)
    
    # Set default env vars if not provided
    env.setdefault("HERMES_CONFIG_DIR", str(config_dir))
    env.setdefault("HERMES_DATA_DIR", str(config_dir))
    
    logger.info(f"Starting Hermes gateway: {' '.join(cmd_parts)}")
    logger.info(f"Config dir: {config_dir}")
    logger.info(f"Env vars set: GEMINI_API_KEY={'***' if env.get('GEMINI_API_KEY') else 'NOT SET'}, "
                f"OPENROUTER_API_KEY={'***' if env.get('OPENROUTER_API_KEY') else 'NOT SET'}, "
                f"TELEGRAM_BOT_TOKEN={'***' if env.get('TELEGRAM_BOT_TOKEN') else 'NOT SET'}")
    
    try:
        # Start Hermes process
        hermes_process = subprocess.Popen(
            cmd_parts,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            start_new_session=True  # Process group for clean shutdown
        )
        
        # Start log reader task
        asyncio.create_task(read_hermes_logs(hermes_process))
        
        # Give it a moment to start
        await asyncio.sleep(3)
        
        if hermes_process.poll() is not None:
            # Process already exited
            stdout, _ = hermes_process.communicate()
            logger.error(f"Hermes process exited early with code {hermes_process.returncode}")
            logger.error(f"Output: {stdout}")
            return False
            
        logger.info(f"Hermes gateway started successfully (PID: {hermes_process.pid})")
        return True
        
    except FileNotFoundError:
        logger.error(f"Hermes command not found: {cmd_parts[0]}. Is hermes-agent installed?")
        return False
    except Exception as e:
        logger.error(f"Failed to start Hermes gateway: {e}")
        return False


async def read_hermes_logs(process: subprocess.Popen):
    """Read and log Hermes stdout/stderr"""
    if process.stdout is None:
        return
        
    loop = asyncio.get_event_loop()
    while True:
        line = await loop.run_in_executor(None, process.stdout.readline)
        if not line:
            break
        logger.info(f"[HERMES] {line.rstrip()}")
    
    # Process ended
    return_code = process.poll()
    logger.warning(f"Hermes gateway process ended with code: {return_code}")
    global hermes_process
    hermes_process = None
    shutdown_event.set()


async def stop_hermes_gateway():
    """Gracefully stop Hermes gateway"""
    global hermes_process
    
    if hermes_process is None:
        return
        
    logger.info("Stopping Hermes gateway...")
    
    try:
        # Send SIGTERM to process group
        os.killpg(os.getpgid(hermes_process.pid), signal.SIGTERM)
        
        # Wait for graceful shutdown
        try:
            await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(None, hermes_process.wait),
                timeout=10.0
            )
        except asyncio.TimeoutError:
            logger.warning("Hermes didn't stop gracefully, forcing SIGKILL")
            os.killpg(os.getpgid(hermes_process.pid), signal.SIGKILL)
            await asyncio.get_event_loop().run_in_executor(None, hermes_process.wait)
            
    except ProcessLookupError:
        pass  # Already dead
    except Exception as e:
        logger.error(f"Error stopping Hermes: {e}")
    finally:
        hermes_process = None
        logger.info("Hermes gateway stopped")


@app.on_event("startup")
async def startup_event():
    """Application startup - start Hermes gateway"""
    logger.info("=== Hermes Railway Wrapper Starting ===")
    
    # Check for required env vars
    required_vars = ["GEMINI_API_KEY", "OPENROUTER_API_KEY"]
    missing = [v for v in required_vars if not os.environ.get(v)]
    if missing:
        logger.warning(f"Missing recommended env vars: {missing}")
    
    # Start Hermes
    success = await start_hermes_gateway()
    if not success:
        logger.error("Failed to start Hermes gateway - health checks will fail")
    else:
        logger.info("Hermes gateway startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown - stop Hermes gateway"""
    logger.info("=== Hermes Railway Wrapper Shutting Down ===")
    await stop_hermes_gateway()
    logger.info("Shutdown complete")


def main():
    """Entry point for direct execution"""
    port = int(os.environ.get("PORT", 8000))
    logger.info(f"Starting HTTP server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()