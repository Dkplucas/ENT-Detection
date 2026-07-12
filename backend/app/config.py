import os
from typing import Optional
from pydantic import BaseModel, field_validator


class Settings(BaseModel):
    # Database
    database_url: str = os.getenv('DATABASE_URL', 'sqlite:///./data/app.db')

    # Data Collection - Reddit
    reddit_terms: str = os.getenv(
        'REDDIT_TERMS',
        'ear infection,hearing loss,tonsillitis,ear pain,sinus infection'
    )

    # Data Collection - YouTube
    youtube_search_terms: str = os.getenv(
        'YOUTUBE_SEARCH_TERMS',
        'pediatric ear infection,child hearing loss,ear tube surgery,tonsillitis,swollen tonsils'
    )
    youtube_api_key: Optional[str] = os.getenv('YOUTUBE_API_KEY')

    # Email Alerts
    sendgrid_api_key: Optional[str] = os.getenv('SENDGRID_API_KEY')
    sendgrid_sender: str = os.getenv('SENDGRID_SENDER', 'alerts@localhost')
    report_recipients: str = os.getenv('REPORT_RECIPIENTS', '')

    # Scheduler
    schedule_enabled: bool = os.getenv('SCHEDULE_ENABLED', 'true').lower() in ['true', '1', 'yes']

    # Logging
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')

    # API Security
    api_key: Optional[str] = os.getenv('API_KEY')
    allowed_origins: str = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000,http://localhost')

    # Rate Limiting (requests per minute, 0 = unlimited)
    rate_limit_collect: int = int(os.getenv('RATE_LIMIT_COLLECT', '10'))
    rate_limit_assess: int = int(os.getenv('RATE_LIMIT_ASSESS', '10'))
    rate_limit_items: int = int(os.getenv('RATE_LIMIT_ITEMS', '100'))
    rate_limit_alerts: int = int(os.getenv('RATE_LIMIT_ALERTS', '50'))
    rate_limit_pubmed: int = int(os.getenv('RATE_LIMIT_PUBMED', '30'))

    # PubMed API (optional - higher rate limits with key)
    pubmed_api_key: Optional[str] = os.getenv('PUBMED_API_KEY')

    # Security Settings
    cors_max_age: int = int(os.getenv('CORS_MAX_AGE', '600'))
    request_timeout: int = int(os.getenv('REQUEST_TIMEOUT', '30'))
    max_upload_size: int = int(os.getenv('MAX_UPLOAD_SIZE', '5242880'))  # 5MB

    # Feature Flags
    enable_pubmed_verification: bool = os.getenv('ENABLE_PUBMED_VERIFICATION', 'true').lower() in ['true', '1', 'yes']
    enable_email_alerts: bool = os.getenv('ENABLE_EMAIL_ALERTS', 'true').lower() in ['true', '1', 'yes']
    enable_sse_stream: bool = os.getenv('ENABLE_SSE_STREAM', 'true').lower() in ['true', '1', 'yes']

    # Environment
    environment: str = os.getenv('ENVIRONMENT', 'development')
    debug: bool = os.getenv('DEBUG', 'false').lower() in ['true', '1', 'yes']

    @field_validator('report_recipients')
    @classmethod
    def validate_recipients(cls, v: str) -> str:
        """Validate email addresses in recipients list."""
        if not v.strip():
            return v
        recipients = [r.strip() for r in v.split(',')]
        for recipient in recipients:
            if '@' not in recipient or '.' not in recipient:
                raise ValueError(f'Invalid email address: {recipient}')
        return v

    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'LOG_LEVEL must be one of {valid_levels}')
        return v.upper()

    @field_validator('rate_limit_collect', 'rate_limit_assess', 'rate_limit_items', 'rate_limit_alerts', 'rate_limit_pubmed')
    @classmethod
    def validate_rate_limits(cls, v: int) -> int:
        """Validate rate limits (must be >= 0)."""
        if v < 0:
            raise ValueError('Rate limit must be >= 0 (0 = unlimited)')
        return v

    @field_validator('cors_max_age', 'request_timeout', 'max_upload_size')
    @classmethod
    def validate_positive_int(cls, v: int) -> int:
        """Validate positive integer settings."""
        if v <= 0:
            raise ValueError('Value must be positive')
        return v

    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment setting."""
        valid_envs = ['development', 'staging', 'production']
        if v.lower() not in valid_envs:
            raise ValueError(f'ENVIRONMENT must be one of {valid_envs}')
        return v.lower()

    def to_dict(self) -> dict:
        """Convert settings to dictionary (masking sensitive values)."""
        from .security import SensitiveDataMasker
        data = {
            'database_url': self.database_url,
            'reddit_terms': self.reddit_terms,
            'youtube_search_terms': self.youtube_search_terms,
            'sendgrid_sender': self.sendgrid_sender,
            'report_recipients': self.report_recipients,
            'schedule_enabled': self.schedule_enabled,
            'log_level': self.log_level,
            'rate_limit_collect': self.rate_limit_collect,
            'rate_limit_assess': self.rate_limit_assess,
            'rate_limit_items': self.rate_limit_items,
            'rate_limit_alerts': self.rate_limit_alerts,
            'rate_limit_pubmed': self.rate_limit_pubmed,
            'cors_max_age': self.cors_max_age,
            'request_timeout': self.request_timeout,
            'max_upload_size': self.max_upload_size,
            'enable_pubmed_verification': self.enable_pubmed_verification,
            'enable_email_alerts': self.enable_email_alerts,
            'enable_sse_stream': self.enable_sse_stream,
            'environment': self.environment,
            'debug': self.debug,
        }
        return SensitiveDataMasker.mask_dict(data)


settings = Settings()
