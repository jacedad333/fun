"""
Configuration loader for blog poster automation.
"""
import json
import os
from typing import Dict, List, Optional
from dotenv import load_dotenv


class Config:
    """Configuration manager for the blog poster."""

    def __init__(self, config_file: str = "config.json"):
        """
        Initialize configuration.

        Args:
            config_file: Path to the configuration JSON file
        """
        load_dotenv()
        self.config_file = config_file
        self.config_data = self._load_config()

    def _load_config(self) -> Dict:
        """Load configuration from JSON file."""
        if not os.path.exists(self.config_file):
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_file}\n"
                f"Please copy config.json.example to config.json and configure your clients."
            )

        with open(self.config_file, 'r') as f:
            return json.load(f)

    def get_clients(self) -> List[Dict]:
        """Get list of all configured clients."""
        return self.config_data.get('clients', [])

    def get_client(self, client_name: str) -> Optional[Dict]:
        """
        Get configuration for a specific client.

        Args:
            client_name: Name of the client

        Returns:
            Client configuration dictionary or None if not found
        """
        for client in self.get_clients():
            if client['name'].lower() == client_name.lower():
                return client
        return None

    def get_google_credentials_file(self) -> str:
        """Get path to Google credentials file."""
        return os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')

    def get_log_level(self) -> str:
        """Get logging level from environment."""
        return os.getenv('LOG_LEVEL', 'INFO')

    def get_log_file(self) -> str:
        """Get log file path from environment."""
        return os.getenv('LOG_FILE', 'blog_poster.log')
