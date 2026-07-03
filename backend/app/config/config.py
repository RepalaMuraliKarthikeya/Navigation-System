from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or .env file.
    Validates types and provides sensible defaults for production and local environments.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Server Configuration
    HOST: str = Field(default="127.0.0.1", description="Host address the application will bind to")
    PORT: int = Field(default=8000, description="Port the application will listen on")
    DEBUG: bool = Field(default=True, description="Enable or disable FastAPI debug mode")
    LOG_LEVEL: str = Field(default="INFO", description="Logging output threshold level")

    # OpenAI Configuration
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key for GPT models and embeddings")
    OPENAI_MODEL_NAME: str = Field(default="gpt-4o", description="OpenAI LLM to use for conversational reasoning")
    OPENAI_EMBEDDING_MODEL: str = Field(default="text-embedding-3-small", description="OpenAI embedding model for RAG")

    # Deepgram Configuration
    DEEPGRAM_API_KEY: str = Field(default="", description="Deepgram API key for speech-to-text transcription")

    # ElevenLabs Configuration
    ELEVENLABS_API_KEY: str = Field(default="", description="ElevenLabs API key for text-to-speech synthesis")
    ELEVENLABS_VOICE_ID: str = Field(default="21m00Tcm4TlvDq8ikWAM", description="ElevenLabs Voice ID (default: Rachel)")

    # RAG Settings
    VECTOR_DB_DIR: str = Field(default="r:/Voice/backend/data/vector_db", description="FAISS vector storage directory")
    CHUNK_SIZE: int = Field(default=1000, description="Character chunk size for document splitting")
    CHUNK_OVERLAP: int = Field(default=200, description="Chunk overlap size for split documents")

    @property
    def has_openai_credentials(self) -> bool:
        return bool(self.OPENAI_API_KEY and not self.OPENAI_API_KEY.startswith("your-"))

    @property
    def has_deepgram_credentials(self) -> bool:
        return bool(self.DEEPGRAM_API_KEY and not self.DEEPGRAM_API_KEY.startswith("your-"))

    @property
    def has_elevenlabs_credentials(self) -> bool:
        return bool(self.ELEVENLABS_API_KEY and not self.ELEVENLABS_API_KEY.startswith("your-"))

@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached instance of the settings.
    Using LRU cache prevents re-reading environment variables or .env on every lookup.
    """
    return Settings()
