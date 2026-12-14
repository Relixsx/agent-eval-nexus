"""Truehost / CloudLinux Passenger entry point (WSGI)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from a2wsgi import ASGIMiddleware
from nexus.api import app
application = ASGIMiddleware(app)
