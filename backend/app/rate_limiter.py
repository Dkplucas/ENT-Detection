"""
Rate limiting configuration and utilities.

Implements per-endpoint and per-external-service rate limiting.
Uses a simple in-memory token bucket for lightweight enforcement.
"""

import logging
import time
from typing import Dict, Optional, Tuple
from threading import Lock
from collections import defaultdict

logger = logging.getLogger(__name__)


class TokenBucket:
    """Simple token bucket rate limiter."""

    def __init__(self, capacity: int, refill_rate: float):
        """
        Initialize token bucket.

        Args:
            capacity: Maximum tokens (requests allowed)
            refill_rate: Tokens per second to refill
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = float(capacity)
        self.last_refill = time.time()
        self.lock = Lock()

    def consume(self, tokens: int = 1) -> bool:
        """
        Attempt to consume tokens.

        Returns:
            True if tokens available (consumed), False if rate limited
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_refill

            # Refill tokens based on elapsed time
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.refill_rate
            )
            self.last_refill = now

            # Try to consume
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False


class RateLimiter:
    """
    Multi-strategy rate limiter.

    Supports:
    - Per-endpoint limiting (API calls)
    - Per-IP limiting (client-based)
    - Per-external-service limiting (PubMed, Reddit, YouTube)
    """

    def __init__(self):
        self.buckets: Dict[str, TokenBucket] = {}
        self.lock = Lock()

    def configure(self, name: str, requests_per_minute: int) -> None:
        """Configure a rate limit bucket."""
        if requests_per_minute == 0:  # 0 = unlimited
            return

        refill_rate = requests_per_minute / 60.0
        with self.lock:
            self.buckets[name] = TokenBucket(requests_per_minute, refill_rate)

    def check(self, name: str, tokens: int = 1) -> Tuple[bool, Optional[int]]:
        """
        Check if request is allowed.

        Args:
            name: Bucket name (e.g., 'api.collect', 'pubmed.search', 'client.192.168.1.1')
            tokens: Number of tokens to consume

        Returns:
            (allowed, retry_after_seconds)
        """
        if name not in self.buckets:
            # No limit configured
            return (True, None)

        bucket = self.buckets[name]
        allowed = bucket.consume(tokens)

        if not allowed:
            # Calculate retry-after based on remaining capacity
            retry_after = int(bucket.capacity / bucket.refill_rate) if bucket.refill_rate > 0 else 60
            return (False, retry_after)

        return (True, None)

    def is_configured(self, name: str) -> bool:
        """Check if rate limit is configured for this bucket."""
        return name in self.buckets


# Global rate limiter instance
_rate_limiter = RateLimiter()


def get_limiter() -> RateLimiter:
    """Get global rate limiter instance."""
    return _rate_limiter


def configure_limiters(config: dict) -> None:
    """
    Configure all rate limiters from config dict.

    Expected keys:
    - rate_limit_collect: int (requests per minute)
    - rate_limit_assess: int
    - rate_limit_items: int
    - rate_limit_alerts: int
    - rate_limit_pubmed: int
    """
    limiter = get_limiter()

    limits = {
        'api.collect': config.get('rate_limit_collect', 10),
        'api.assess': config.get('rate_limit_assess', 10),
        'api.items': config.get('rate_limit_items', 100),
        'api.alerts': config.get('rate_limit_alerts', 50),
        'pubmed.search': config.get('rate_limit_pubmed', 30),
    }

    for name, limit in limits.items():
        if limit > 0:  # Only configure non-zero limits
            limiter.configure(name, limit)
            logger.info(f"Rate limit configured: {name} = {limit} req/min")


class RateLimitMiddleware:
    """
    Starlette middleware for per-endpoint rate limiting.

    Usage:
        app.add_middleware(RateLimitMiddleware, limiter=get_limiter())
    """

    def __init__(self, app, limiter: RateLimiter):
        self.app = app
        self.limiter = limiter

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Get path and method
        path = scope.get("path", "")
        method = scope.get("method", "")

        # Map endpoints to rate limit buckets
        endpoint_map = {
            '/api/collect': 'api.collect',
            '/api/assess': 'api.assess',
            '/api/items': 'api.items',
            '/api/alerts': 'api.alerts',
            '/api/reports': 'api.items',
        }

        limit_key = None
        for path_pattern, key in endpoint_map.items():
            if path.startswith(path_pattern):
                limit_key = key
                break

        # If no specific limit, allow through
        if not limit_key:
            await self.app(scope, receive, send)
            return

        # Check rate limit
        allowed, retry_after = self.limiter.check(limit_key)

        if not allowed:
            logger.warning(
                f"Rate limit exceeded: {limit_key}",
                extra={'path': path, 'retry_after': retry_after}
            )

            # Send 429 response
            await send({
                'type': 'http.response.start',
                'status': 429,
                'headers': [
                    [b'content-type', b'application/json'],
                    [b'retry-after', str(retry_after).encode()],
                ],
            })
            await send({
                'type': 'http.response.body',
                'body': b'{"detail":"Rate limit exceeded","retry_after":' + str(retry_after).encode() + b'}',
            })
            return

        await self.app(scope, receive, send)


class ExternalServiceLimiter:
    """Rate limiter for external service calls."""

    def __init__(self, limiter: RateLimiter):
        self.limiter = limiter

    def check_pubmed(self) -> bool:
        """Check if PubMed search is allowed. Raises HTTPException if rate limited."""
        allowed, retry_after = self.limiter.check('pubmed.search')
        if not allowed:
            from fastapi import HTTPException
            logger.warning(f"PubMed rate limit exceeded, retry after {retry_after}s")
            raise HTTPException(
                status_code=429,
                detail=f'PubMed search rate limited, retry in {retry_after}s',
                headers={'Retry-After': str(retry_after)}
            )
        return True

    def check_reddit(self) -> bool:
        """Check if Reddit collection is allowed."""
        allowed, retry_after = self.limiter.check('reddit.collect', tokens=2)
        if not allowed:
            logger.warning(f"Reddit rate limit exceeded, retry after {retry_after}s")
            return False
        return True

    def check_youtube(self) -> bool:
        """Check if YouTube collection is allowed."""
        allowed, retry_after = self.limiter.check('youtube.collect', tokens=2)
        if not allowed:
            logger.warning(f"YouTube rate limit exceeded, retry after {retry_after}s")
            return False
        return True


def get_external_limiter() -> ExternalServiceLimiter:
    """Get external service rate limiter."""
    return ExternalServiceLimiter(get_limiter())
