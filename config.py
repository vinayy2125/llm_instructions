import os
from dotenv import load_dotenv
import logging

# Load environment variables from .env file (for local development)
load_dotenv()

# Try to import Streamlit for cloud deployment support
try:
    import streamlit as st
    STREAMLIT_AVAILABLE = True
except ImportError:
    STREAMLIT_AVAILABLE = False

def get_config_value(key, default=''):
    """
    Get configuration value from multiple sources in order of priority:
    1. Streamlit secrets (for Streamlit Cloud)
    2. Environment variables
    3. Default value
    """
    if STREAMLIT_AVAILABLE:
        try:
            # Try to get from Streamlit secrets first
            if hasattr(st, 'secrets') and key in st.secrets:
                return st.secrets[key]
        except Exception:
            pass
    
    # Fall back to environment variables
    return os.getenv(key, default)

# Database configuration
DB_CONFIG = {
    'host': get_config_value('DB_HOST', 'localhost'),
    'port': get_config_value('DB_PORT', '5432'),
    'database': get_config_value('DB_NAME', 'postgres'),
    'user': get_config_value('DB_USER', 'postgres'),
    'password': get_config_value('DB_PASSWORD', '')
}

# Logging configuration
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'app.log')
LOG_MAX_BYTES = int(os.getenv('LOG_MAX_BYTES', 10*1024*1024))  # 10MB
LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', 5))

# Application configuration
TEXTAREA_HEIGHT = 400
MAX_RECENT_CHANGES = 10

def configure_logging():
    """Configure root logger"""
    numeric_level = getattr(logging, LOG_LEVEL.upper(), None)
    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO
        
    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
