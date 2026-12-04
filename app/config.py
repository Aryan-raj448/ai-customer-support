from dotenv import load_dotenv
from pydantic_settings import BaseSettings
import os

load_dotenv()
CLASSIFIER = os.getenv("CLASSIFIER_MODEL")
AGENT = os.getenv("AGENT_MODEL")

class Settings(BaseSettings):
    google_client_id: str
    google_client_secret: str
    google_refresh_token: str
    database_url: str
    classifier_model: str = CLASSIFIER
    agent_model: str = AGENT
    poll_interval_seconds: int = 60
    dashboard_username: str = "admin"
    dashboard_password: str = ""

settings = Settings()