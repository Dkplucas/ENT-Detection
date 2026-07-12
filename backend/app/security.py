"""
Security utilities and middleware.

Includes:
- Request ID generation and tracking
- Sensitive data masking in logs
- Input validation and sanitization
- Security header enforcement
"""

import logging
import uuid
import re
from typing import Any, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class RequestContext:
    """Thread-local request context for tracking."""

    _contexts: Dict[int, Dict[str, Any]] = {}

    @classmethod
    def set_request_id(cls, request_id: str) -> None:
        """Set request ID for current thread."""
        import threading
        thread_id = threading.get_ident()
        if thread_id not in cls._contexts:
            cls._contexts[thread_id] = {}
        cls._contexts[thread_id]['request_id'] = request_id

    @classmethod
    def get_request_id(cls) -> str:
        """Get request ID for current thread."""
        import threading
        thread_id = threading.get_ident()
        if thread_id in cls._contexts:
            return cls._contexts[thread_id].get('request_id', 'unknown')
        return 'unknown'

    @classmethod
    def set_user(cls, user: str) -> None:
        """Set user info for current thread."""
        import threading
        thread_id = threading.get_ident()
        if thread_id not in cls._contexts:
            cls._contexts[thread_id] = {}
        cls._contexts[thread_id]['user'] = user

    @classmethod
    def get_user(cls) -> Optional[str]:
        """Get user info for current thread."""
        import threading
        thread_id = threading.get_ident()
        if thread_id in cls._contexts:
            return cls._contexts[thread_id].get('user')
        return None


def generate_request_id() -> str:
    """Generate unique request ID."""
    return str(uuid.uuid4())[:12]


class SensitiveDataMasker:
    """Mask sensitive data in logs and responses."""

    # Patterns for sensitive data
    PATTERNS = {
        'api_key': re.compile(r'(api[_-]?key|apikey)\s*[:=]\s*[^\s,}]+', re.IGNORECASE),
        'token': re.compile(r'(token|authorization|bearer)\s*[:=]\s*[^\s,}]+', re.IGNORECASE),
        'password': re.compile(r'(password|pwd)\s*[:=]\s*[^\s,}]+', re.IGNORECASE),
        'secret': re.compile(r'(secret|private[_-]?key)\s*[:=]\s*[^\s,}]+', re.IGNORECASE),
        'email': re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
        'phone': re.compile(r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b'),
        'ssn': re.compile(r'\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b'),
    }

    MASK_CHAR = '*'

    @classmethod
    def mask(cls, text: str, data_type: str = 'all') -> str:
        """
        Mask sensitive data in text.

        Args:
            text: Text to mask
            data_type: Type to mask ('api_key', 'token', 'all', etc.)

        Returns:
            Masked text
        """
        if not isinstance(text, str):
            return text

        if data_type == 'all':
            # Mask all patterns
            for pattern_type, pattern in cls.PATTERNS.items():
                text = cls._apply_mask(text, pattern)
        elif data_type in cls.PATTERNS:
            text = cls._apply_mask(text, cls.PATTERNS[data_type])

        return text

    @classmethod
    def _apply_mask(cls, text: str, pattern: re.Pattern) -> str:
        """Apply mask pattern to text."""
        def replace_match(match):
            matched_text = match.group(0)
            # Keep first and last char visible, mask middle
            if len(matched_text) > 4:
                masked = matched_text[0] + cls.MASK_CHAR * (len(matched_text) - 2) + matched_text[-1]
            else:
                masked = cls.MASK_CHAR * len(matched_text)
            return masked

        return pattern.sub(replace_match, text)

    @classmethod
    def mask_dict(cls, data: Dict) -> Dict:
        """Mask sensitive keys in dictionary."""
        sensitive_keys = {
            'api_key', 'apikey', 'token', 'password', 'pwd', 'secret',
            'sendgrid_api_key', 'youtube_api_key', 'openai_api_key',
            'authorization', 'x-api-key', 'x_api_key'
        }

        masked = {}
        for key, value in data.items():
            if key.lower() in sensitive_keys and isinstance(value, str):
                masked[key] = cls.mask(value)
            elif isinstance(value, dict):
                masked[key] = cls.mask_dict(value)
            else:
                masked[key] = value

        return masked


class RequestLogger:
    """Enhanced request logging with context."""

    @staticmethod
    def log_request(
        method: str,
        path: str,
        status_code: Optional[int] = None,
        duration_ms: Optional[float] = None,
        error: Optional[str] = None,
        extra: Optional[Dict] = None
    ) -> None:
        """Log HTTP request with context."""
        request_id = RequestContext.get_request_id()
        user = RequestContext.get_user()

        log_data = {
            'request_id': request_id,
            'method': method,
            'path': path,
            'user': user or 'anonymous',
        }

        if status_code:
            log_data['status_code'] = status_code
        if duration_ms:
            log_data['duration_ms'] = round(duration_ms, 2)
        if error:
            log_data['error'] = error

        if extra:
            extra = SensitiveDataMasker.mask_dict(extra)
            log_data.update(extra)

        # Determine log level
        if error:
            logger.error('Request failed', extra=log_data, exc_info=False)
        elif status_code and status_code >= 400:
            logger.warning('Request error', extra=log_data)
        else:
            logger.info('Request completed', extra=log_data)


class InputValidator:
    """Input validation and sanitization."""

    @staticmethod
    def validate_limit(limit: int, max_limit: int = 1000, min_limit: int = 1) -> int:
        """Validate pagination limit."""
        if not isinstance(limit, int):
            raise ValueError('limit must be integer')
        if limit < min_limit or limit > max_limit:
            raise ValueError(f'limit must be between {min_limit} and {max_limit}')
        return limit

    @staticmethod
    def validate_offset(offset: int, max_offset: int = 1000000) -> int:
        """Validate pagination offset."""
        if not isinstance(offset, int):
            raise ValueError('offset must be integer')
        if offset < 0 or offset > max_offset:
            raise ValueError(f'offset must be between 0 and {max_offset}')
        return offset

    @staticmethod
    def sanitize_search_query(query: str, max_length: int = 500) -> str:
        """Sanitize search query."""
        if not isinstance(query, str):
            raise ValueError('query must be string')

        query = query.strip()

        if len(query) == 0:
            raise ValueError('query cannot be empty')

        if len(query) > max_length:
            raise ValueError(f'query must be <= {max_length} characters')

        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", ';', '&', '|', '$', '`']
        for char in dangerous_chars:
            if char in query:
                raise ValueError(f'query contains invalid character: {char}')

        return query

    @staticmethod
    def validate_email(email: str) -> str:
        """Validate email format."""
        # Simple email validation
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

        email = email.strip()

        if not email_pattern.match(email):
            raise ValueError(f'Invalid email format: {email}')

        if len(email) > 254:  # RFC 5321
            raise ValueError('Email too long')

        return email


class SecurityHeadersMiddleware:
    """Add security headers to all responses."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Generate request ID
        headers = dict(scope.get('headers', []))
        request_id_bytes = headers.get(b'x-request-id', None)
        request_id = request_id_bytes.decode() if request_id_bytes else generate_request_id()
        RequestContext.set_request_id(request_id)

        # Record start time
        start_time = datetime.now()
        status_code = 200

        async def send_with_headers(message):
            nonlocal status_code

            if message['type'] == 'http.response.start':
                status_code = message['status']
                headers_list = list(message.get('headers', []))

                # Add security headers
                headers_list.extend([
                    (b'x-request-id', request_id.encode()),
                    (b'x-content-type-options', b'nosniff'),
                    (b'x-frame-options', b'DENY'),
                    (b'x-xss-protection', b'1; mode=block'),
                    (b'referrer-policy', b'strict-origin-when-cross-origin'),
                ])

                message['headers'] = headers_list

            await send(message)

        # Call next middleware/endpoint
        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            # Calculate duration and log
            duration_ms = (datetime.now() - start_time).total_seconds() * 1000
            RequestLogger.log_request(
                method=scope.get('method', 'UNKNOWN'),
                path=scope.get('path', '/'),
                status_code=status_code,
                duration_ms=duration_ms
            )


class APIKeyValidator:
    """Validate and manage API keys securely."""

    @staticmethod
    def validate_key_format(api_key: str) -> bool:
        """Check if API key has valid format (min 32 chars, alphanumeric + dash/underscore)."""
        if not api_key or len(api_key) < 32:
            return False

        # Allow alphanumeric, dash, underscore
        key_pattern = re.compile(r'^[a-zA-Z0-9_-]+$')
        return bool(key_pattern.match(api_key))

    @staticmethod
    def hash_key(api_key: str) -> str:
        """Hash API key for storage (never store plaintext)."""
        import hashlib
        return hashlib.sha256(api_key.encode()).hexdigest()

    @staticmethod
    def verify_key(api_key: str, hashed_key: str) -> bool:
        """Verify API key against hash."""
        import hashlib
        return hashlib.sha256(api_key.encode()).hexdigest() == hashed_key
