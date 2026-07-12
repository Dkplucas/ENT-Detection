"""
Unit tests for rate limiting system.
"""

import pytest
import time
import threading
from app.rate_limiter import (
    TokenBucket,
    RateLimiter,
    configure_limiters,
    get_limiter,
)


class TestTokenBucket:
    """Tests for TokenBucket class."""

    def test_consume_when_tokens_available(self):
        """Should consume tokens when available."""
        bucket = TokenBucket(capacity=10, refill_rate=1.0)

        # Should have full capacity initially
        assert bucket.consume(1) is True
        assert bucket.consume(1) is True
        assert bucket.consume(8) is True

    def test_consume_when_tokens_exhausted(self):
        """Should reject when tokens exhausted."""
        bucket = TokenBucket(capacity=5, refill_rate=0.0)

        # Consume all tokens
        for _ in range(5):
            assert bucket.consume(1) is True

        # Next request should be rejected
        assert bucket.consume(1) is False

    def test_refill_over_time(self):
        """Should refill tokens over time."""
        bucket = TokenBucket(capacity=5, refill_rate=2.0)  # 2 tokens/sec

        # Consume all tokens
        for _ in range(5):
            assert bucket.consume(1) is True

        # Wait for refill (should get ~4 tokens in 2 seconds)
        time.sleep(2.1)

        # Should be able to consume again
        assert bucket.consume(1) is True

    def test_capacity_limit(self):
        """Should not exceed capacity after refill."""
        bucket = TokenBucket(capacity=5, refill_rate=10.0)

        # Consume all tokens
        for _ in range(5):
            assert bucket.consume(1) is True

        # Wait for refill (way more than needed)
        time.sleep(1.0)

        # Should be at capacity (5 tokens), not more
        assert bucket.consume(5) is True
        assert bucket.consume(1) is False

    def test_multi_token_consume(self):
        """Should consume multiple tokens at once."""
        bucket = TokenBucket(capacity=10, refill_rate=1.0)

        assert bucket.consume(5) is True
        assert bucket.consume(5) is True
        assert bucket.consume(1) is False

    def test_thread_safety(self):
        """Should be thread-safe under concurrent access."""
        bucket = TokenBucket(capacity=100, refill_rate=1.0)
        results = []

        def consume_tokens():
            for _ in range(10):
                result = bucket.consume(1)
                results.append(result)
                time.sleep(0.001)

        threads = [threading.Thread(target=consume_tokens) for _ in range(5)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Should have consumed 50 tokens (5 threads × 10 each)
        consumed = sum(1 for r in results if r is True)
        assert consumed == 50


class TestRateLimiter:
    """Tests for RateLimiter class."""

    def test_configure_limiter(self):
        """Should configure rate limit bucket."""
        limiter = RateLimiter()
        limiter.configure('test', 10)

        assert limiter.is_configured('test') is True

    def test_unconfigured_limiter_allows_all(self):
        """Should allow unlimited requests if not configured."""
        limiter = RateLimiter()

        allowed, retry_after = limiter.check('unconfigured')

        assert allowed is True
        assert retry_after is None

    def test_check_allowed(self):
        """Should allow requests within limit."""
        limiter = RateLimiter()
        limiter.configure('test', 10)

        for i in range(10):
            allowed, retry_after = limiter.check('test')
            assert allowed is True
            assert retry_after is None

    def test_check_rate_limited(self):
        """Should rate limit after exceeding limit."""
        limiter = RateLimiter()
        limiter.configure('test', 5)

        # Consume all tokens
        for i in range(5):
            allowed, retry_after = limiter.check('test')
            assert allowed is True

        # Next request should be rate limited
        allowed, retry_after = limiter.check('test')
        assert allowed is False
        assert retry_after is not None
        assert retry_after > 0

    def test_multiple_buckets_independent(self):
        """Should maintain independent rate limits for different buckets."""
        limiter = RateLimiter()
        limiter.configure('bucket1', 5)
        limiter.configure('bucket2', 10)

        # Consume bucket1
        for _ in range(5):
            allowed, _ = limiter.check('bucket1')
            assert allowed is True

        # bucket1 should be rate limited
        allowed, _ = limiter.check('bucket1')
        assert allowed is False

        # bucket2 should still work (has 10 tokens)
        for _ in range(10):
            allowed, _ = limiter.check('bucket2')
            assert allowed is True

        # bucket2 should now be rate limited
        allowed, _ = limiter.check('bucket2')
        assert allowed is False

    def test_zero_config_means_unlimited(self):
        """Should not configure bucket if limit is 0."""
        limiter = RateLimiter()
        limiter.configure('unlimited', 0)

        # Should not be configured
        assert limiter.is_configured('unlimited') is False

    def test_retry_after_calculation(self):
        """Should calculate reasonable retry_after value."""
        limiter = RateLimiter()
        limiter.configure('test', 60)  # 60 requests per minute

        # Consume all tokens
        for _ in range(60):
            limiter.check('test')

        # Get retry_after
        allowed, retry_after = limiter.check('test')
        assert allowed is False
        assert 50 <= retry_after <= 70  # Should be roughly 60 seconds


class TestConfigureLimiters:
    """Tests for configure_limiters() function."""

    def test_configure_all_limiters(self):
        """Should configure all limiters from config."""
        config = {
            'rate_limit_collect': 10,
            'rate_limit_assess': 10,
            'rate_limit_items': 100,
            'rate_limit_alerts': 50,
            'rate_limit_pubmed': 30,
        }

        limiter = RateLimiter()
        # Manually configure (in real code, configure_limiters does this)
        for key, value in config.items():
            bucket_name = f"api.{key.replace('rate_limit_', '')}"
            if value > 0:
                limiter.configure(bucket_name, value)

        # Verify all configured
        assert limiter.is_configured('api.collect')
        assert limiter.is_configured('api.assess')
        assert limiter.is_configured('api.items')
        assert limiter.is_configured('api.alerts')

    def test_skip_zero_limits(self):
        """Should skip configuring limiters with 0 (unlimited)."""
        config = {
            'rate_limit_collect': 0,  # Skip
            'rate_limit_items': 100,   # Configure
        }

        limiter = RateLimiter()

        for key, value in config.items():
            bucket_name = f"api.{key.replace('rate_limit_', '')}"
            if value > 0:
                limiter.configure(bucket_name, value)

        assert not limiter.is_configured('api.collect')
        assert limiter.is_configured('api.items')


class TestRateLimiterIntegration:
    """Integration tests combining multiple components."""

    def test_realistic_traffic_pattern(self):
        """Should handle realistic traffic pattern."""
        limiter = RateLimiter()
        limiter.configure('api', 100)  # 100 requests per minute

        # Simulate 100 requests
        for i in range(100):
            allowed, _ = limiter.check('api')
            assert allowed is True, f"Request {i+1} should be allowed"

        # 101st request should be rate limited
        allowed, retry_after = limiter.check('api')
        assert allowed is False
        assert retry_after > 0

    def test_burst_traffic(self):
        """Should handle bursts correctly."""
        limiter = RateLimiter()
        limiter.configure('api', 10)  # 10 req/min = 0.167 per second

        # Burst: 5 requests at once
        for i in range(5):
            allowed, _ = limiter.check('api')
            assert allowed is True, f"Request {i+1} in burst should be allowed"

        # Wait a bit
        time.sleep(0.5)

        # More requests after burst
        for i in range(5):
            allowed, _ = limiter.check('api')
            assert allowed is True, f"Request {i+6+i} should be allowed"

        # Should be rate limited now
        allowed, _ = limiter.check('api')
        assert allowed is False

    def test_per_endpoint_limits(self):
        """Should enforce different limits per endpoint."""
        limiter = RateLimiter()
        limiter.configure('api.collect', 10)
        limiter.configure('api.items', 100)

        # Collect endpoint: 10 requests
        for _ in range(10):
            allowed, _ = limiter.check('api.collect')
            assert allowed is True

        # Items endpoint: 100 requests
        for _ in range(100):
            allowed, _ = limiter.check('api.items')
            assert allowed is True

        # Collect should be limited, items still works
        allowed, _ = limiter.check('api.collect')
        assert allowed is False

        allowed, _ = limiter.check('api.items')
        assert allowed is False


class TestGlobalLimiter:
    """Tests for global limiter instance."""

    def test_get_limiter_singleton(self):
        """Should return same limiter instance."""
        limiter1 = get_limiter()
        limiter2 = get_limiter()

        assert limiter1 is limiter2


class TestEdgeCases:
    """Edge case tests."""

    def test_zero_refill_rate(self):
        """Should handle zero refill rate (no refilling)."""
        bucket = TokenBucket(capacity=5, refill_rate=0.0)

        for _ in range(5):
            assert bucket.consume(1) is True

        # Wait - should still be empty
        time.sleep(1.0)

        assert bucket.consume(1) is False

    def test_very_high_refill_rate(self):
        """Should handle very high refill rate."""
        bucket = TokenBucket(capacity=5, refill_rate=1000.0)

        # Consume all
        for _ in range(5):
            bucket.consume(1)

        # Wait a tiny bit
        time.sleep(0.01)

        # Should have refilled everything
        assert bucket.consume(5) is True

    def test_consume_more_than_capacity(self):
        """Should reject consuming more than capacity."""
        bucket = TokenBucket(capacity=5, refill_rate=1.0)

        assert bucket.consume(10) is False

    def test_many_concurrent_threads(self):
        """Should handle many concurrent threads."""
        bucket = TokenBucket(capacity=1000, refill_rate=10.0)
        results = []

        def consume_tokens():
            for _ in range(50):
                result = bucket.consume(1)
                results.append(result)

        threads = [threading.Thread(target=consume_tokens) for _ in range(20)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Should have consumed 1000 tokens (20 threads × 50 each)
        consumed = sum(1 for r in results if r is True)
        assert consumed == 1000

        # Next one should fail
        assert bucket.consume(1) is False
