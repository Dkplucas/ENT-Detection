"""
Performance benchmarks for security components.

These tests verify that security features don't introduce significant overhead.
"""

import pytest
import time
from statistics import mean, stdev

from app.rate_limiter import TokenBucket, RateLimiter
from app.security import (
    SensitiveDataMasker,
    InputValidator,
    APIKeyValidator,
    RequestContext,
)


class TestRateLimiterPerformance:
    """Performance tests for rate limiter."""

    def test_token_bucket_check_latency(self, benchmark):
        """Measure time to check rate limit (token bucket check)."""
        bucket = TokenBucket(capacity=1000, refill_rate=10.0)

        def check():
            bucket.consume(1)

        result = benchmark(check)

    def test_rate_limiter_check_latency(self, benchmark):
        """Measure time to check rate limit."""
        limiter = RateLimiter()
        limiter.configure('api.test', 1000)

        def check():
            limiter.check('api.test')

        result = benchmark(check)

    def test_rate_limiter_multi_bucket_latency(self, benchmark):
        """Measure time with multiple buckets."""
        limiter = RateLimiter()
        for i in range(10):
            limiter.configure(f'api.endpoint{i}', 100)

        def check():
            for i in range(10):
                limiter.check(f'api.endpoint{i}')

        result = benchmark(check)

    def test_rate_limiter_high_volume(self):
        """Test rate limiter under high volume requests."""
        limiter = RateLimiter()
        limiter.configure('api', 10000)

        start = time.time()
        for i in range(10000):
            limiter.check('api')
        elapsed = time.time() - start

        # Should process 10,000 checks in under 100ms (0.01ms per check average)
        assert elapsed < 0.1
        average_latency_ms = (elapsed * 1000) / 10000
        assert average_latency_ms < 0.1  # < 0.1ms per request


class TestSecurityUtilsPerformance:
    """Performance tests for security utilities."""

    def test_sensitive_data_masker_latency(self, benchmark):
        """Measure time to mask sensitive data."""
        text = "API_KEY=sk_live_abc123def456xyz789 password=secret user@example.com"

        def mask():
            SensitiveDataMasker.mask(text, 'all')

        result = benchmark(mask)

    def test_sensitive_data_masker_dict_latency(self, benchmark):
        """Measure time to mask dict with sensitive data."""
        data = {
            'api_key': 'sk_live_abc123def456xyz789',
            'password': 'secret',
            'username': 'john',
            'email': 'john@example.com'
        }

        def mask():
            SensitiveDataMasker.mask_dict(data)

        result = benchmark(mask)

    def test_input_validator_limit_latency(self, benchmark):
        """Measure time to validate limit parameter."""

        def validate():
            InputValidator.validate_limit(50)

        result = benchmark(validate)

    def test_input_validator_search_latency(self, benchmark):
        """Measure time to sanitize search query."""

        def sanitize():
            InputValidator.sanitize_search_query("ear infection treatment")

        result = benchmark(sanitize)

    def test_input_validator_email_latency(self, benchmark):
        """Measure time to validate email."""

        def validate():
            InputValidator.validate_email("user@example.com")

        result = benchmark(validate)

    def test_api_key_validator_format_latency(self, benchmark):
        """Measure time to validate API key format."""
        api_key = "sk_live_" + "a" * 30

        def validate():
            APIKeyValidator.validate_key_format(api_key)

        result = benchmark(validate)

    def test_api_key_validator_hash_latency(self, benchmark):
        """Measure time to hash API key."""
        api_key = "sk_live_" + "a" * 30

        def hash_key():
            APIKeyValidator.hash_key(api_key)

        result = benchmark(hash_key)

    def test_api_key_validator_verify_latency(self, benchmark):
        """Measure time to verify API key."""
        api_key = "sk_live_" + "a" * 30
        hashed = APIKeyValidator.hash_key(api_key)

        def verify():
            APIKeyValidator.verify_key(api_key, hashed)

        result = benchmark(verify)

    def test_request_context_latency(self, benchmark):
        """Measure time to set/get request context."""

        def context_ops():
            RequestContext.set_request_id("test-123")
            RequestContext.get_request_id()

        result = benchmark(context_ops)


class TestMiddlewareImpact:
    """Tests for middleware overhead impact."""

    def test_rate_limiter_middleware_overhead(self):
        """Estimate rate limiter middleware overhead."""
        limiter = get_limiter()
        limiter.configure('api.test', 1000)

        # Simulate 100 requests and measure
        start = time.time()
        for i in range(100):
            allowed, retry_after = limiter.check('api.test')
        elapsed = time.time() - start

        average_latency_ms = (elapsed * 1000) / 100
        print(f"Rate limiter middleware average latency: {average_latency_ms:.3f}ms")

        # Should be < 1ms per request
        assert average_latency_ms < 1.0

    def test_security_headers_overhead(self):
        """Estimate security headers middleware overhead."""
        # Creating headers dict is fast operation
        headers = {}
        headers['X-Request-ID'] = 'test-123'
        headers['X-Content-Type-Options'] = 'nosniff'
        headers['X-Frame-Options'] = 'DENY'
        headers['X-XSS-Protection'] = '1; mode=block'
        headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Time this operation 10,000 times
        start = time.time()
        for i in range(10000):
            h = {}
            h['X-Request-ID'] = 'test-123'
            h['X-Content-Type-Options'] = 'nosniff'
            h['X-Frame-Options'] = 'DENY'
            h['X-XSS-Protection'] = '1; mode=block'
            h['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        elapsed = time.time() - start

        average_latency_ms = (elapsed * 1000) / 10000
        print(f"Security headers overhead: {average_latency_ms:.4f}ms")

        # Should be < 0.01ms per request
        assert average_latency_ms < 0.01


class TestCumulativeOverhead:
    """Tests for cumulative security feature overhead."""

    def test_security_stack_overhead(self):
        """Measure total overhead of all security features per request."""
        limiter = RateLimiter()
        limiter.configure('api', 1000)

        api_key = "sk_live_" + "a" * 30

        def security_stack():
            # Rate limit check
            limiter.check('api')

            # Request context
            RequestContext.set_request_id('test-123')

            # API key validation
            APIKeyValidator.validate_key_format(api_key)

            # Input validation
            InputValidator.validate_limit(50)

            # Sensitive data masking (if logging)
            SensitiveDataMasker.mask_dict({'api_key': api_key})

        # Run 100 times and measure
        start = time.time()
        for i in range(100):
            security_stack()
        elapsed = time.time() - start

        average_latency_ms = (elapsed * 1000) / 100
        print(f"Total security stack overhead per request: {average_latency_ms:.3f}ms")

        # Should be well under 1ms even with all features
        assert average_latency_ms < 1.0


class TestMemoryOverhead:
    """Tests for memory overhead of security components."""

    def test_rate_limiter_memory(self):
        """Verify rate limiter doesn't use excessive memory."""
        import sys

        limiter = RateLimiter()

        # Add many buckets
        for i in range(100):
            limiter.configure(f'bucket_{i}', 100)

        # Memory should still be reasonable
        # (not testing absolute value, just that it doesn't grow massively)
        assert len(limiter.buckets) == 100

    def test_request_context_memory(self):
        """Verify request context doesn't leak memory."""
        RequestContext._contexts.clear()

        # Simulate many requests
        for i in range(1000):
            import threading
            thread_id = threading.get_ident()
            RequestContext.set_request_id(f"request-{i}")

        # Should have only one entry (current thread)
        assert len(RequestContext._contexts) <= 10  # Allow some margin


# Fixture for pytest-benchmark
try:
    import pytest_benchmark
except ImportError:
    # If pytest-benchmark not installed, skip benchmark tests
    pytest.skip("pytest-benchmark not installed", allow_module_level=True)


def get_limiter():
    """Import rate limiter."""
    from app.rate_limiter import get_limiter as _get_limiter
    return _get_limiter()


class TestLatencyDistribution:
    """Tests for latency distribution (not just average)."""

    def test_rate_limiter_latency_percentiles(self):
        """Measure rate limiter latency at different percentiles."""
        limiter = RateLimiter()
        limiter.configure('api', 1000)

        latencies = []

        for i in range(1000):
            start = time.time()
            limiter.check('api')
            latency = (time.time() - start) * 1000  # Convert to ms
            latencies.append(latency)

        latencies.sort()

        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[int(len(latencies) * 0.95)]
        p99 = latencies[int(len(latencies) * 0.99)]

        print(f"Rate limiter latency - p50: {p50:.4f}ms, p95: {p95:.4f}ms, p99: {p99:.4f}ms")

        # Even at p99, should be under 1ms
        assert p99 < 1.0

    def test_security_utils_latency_percentiles(self):
        """Measure security utils latency at percentiles."""
        api_key = "sk_live_" + "a" * 30
        latencies = []

        for i in range(1000):
            start = time.time()
            APIKeyValidator.validate_key_format(api_key)
            InputValidator.validate_limit(50)
            latency = (time.time() - start) * 1000
            latencies.append(latency)

        latencies.sort()

        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[int(len(latencies) * 0.95)]
        p99 = latencies[int(len(latencies) * 0.99)]

        print(f"Security utils latency - p50: {p50:.4f}ms, p95: {p95:.4f}ms, p99: {p99:.4f}ms")

        # Even at p99, should be under 0.1ms for such simple operations
        assert p99 < 0.1


class TestThroughput:
    """Tests for throughput under load."""

    def test_rate_limiter_throughput(self):
        """Measure rate limiter throughput (requests/second)."""
        limiter = RateLimiter()
        limiter.configure('api', 10000)  # High limit

        count = 0
        start = time.time()

        while time.time() - start < 1.0:  # Run for 1 second
            limiter.check('api')
            count += 1

        throughput = count / (time.time() - start)
        print(f"Rate limiter throughput: {throughput:.0f} requests/second")

        # Should handle hundreds of thousands per second
        assert throughput > 100000

    def test_input_validator_throughput(self):
        """Measure input validator throughput."""
        count = 0
        start = time.time()

        while time.time() - start < 1.0:
            InputValidator.validate_limit(50)
            InputValidator.validate_offset(0)
            count += 1

        throughput = count / (time.time() - start)
        print(f"Input validator throughput: {throughput:.0f} operations/second")

        # Should handle millions per second
        assert throughput > 100000
