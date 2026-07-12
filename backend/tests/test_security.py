"""
Unit tests for security utilities.
"""

import pytest
from app.security import (
    RequestContext,
    SensitiveDataMasker,
    RequestLogger,
    InputValidator,
    APIKeyValidator,
)


class TestRequestContext:
    """Tests for RequestContext class."""

    def test_set_and_get_request_id(self):
        """Should set and retrieve request ID."""
        RequestContext.set_request_id("test-123")
        assert RequestContext.get_request_id() == "test-123"

    def test_default_request_id(self):
        """Should return 'unknown' if not set."""
        RequestContext._contexts.clear()  # Clear any existing context
        assert RequestContext.get_request_id() == "unknown"

    def test_set_and_get_user(self):
        """Should set and retrieve user info."""
        RequestContext.set_user("user@example.com")
        assert RequestContext.get_user() == "user@example.com"

    def test_get_user_when_not_set(self):
        """Should return None if user not set."""
        RequestContext._contexts.clear()
        assert RequestContext.get_user() is None


class TestSensitiveDataMasker:
    """Tests for SensitiveDataMasker class."""

    def test_mask_api_key(self):
        """Should mask API keys."""
        text = "My API key is: sk_live_abc123def456xyz789"
        masked = SensitiveDataMasker.mask(text, 'api_key')

        assert "abc123" not in masked
        assert "sk_" in masked  # Keep prefix

    def test_mask_token(self):
        """Should mask tokens."""
        text = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        masked = SensitiveDataMasker.mask(text, 'token')

        assert "eyJhbGci" not in masked
        assert "Bearer" in masked  # Keep prefix

    def test_mask_password(self):
        """Should mask passwords."""
        text = "password=mysecretpassword123"
        masked = SensitiveDataMasker.mask(text, 'password')

        assert "mysecretpassword123" not in masked
        assert "password=" in masked

    def test_mask_email(self):
        """Should mask email addresses."""
        text = "Email: user@example.com"
        masked = SensitiveDataMasker.mask(text, 'email')

        assert "user@" not in masked or "@" not in masked.split("user")[1].split("*")[0]
        assert "example" not in masked

    def test_mask_phone(self):
        """Should mask phone numbers."""
        text = "Call me at +1-555-123-4567"
        masked = SensitiveDataMasker.mask(text, 'phone')

        assert "555" not in masked or masked.count("5") < text.count("5")

    def test_mask_all_patterns(self):
        """Should mask all patterns when 'all' specified."""
        text = "API_KEY=sk_live_123 password=secret user@example.com +1-555-1234"
        masked = SensitiveDataMasker.mask(text, 'all')

        assert "sk_live_123" not in masked
        assert "secret" not in masked
        assert "example" not in masked

    def test_mask_dict(self):
        """Should mask sensitive keys in dictionary."""
        data = {
            'api_key': 'sk_live_123',
            'password': 'secret',
            'username': 'john',
            'email': 'john@example.com'
        }

        masked = SensitiveDataMasker.mask_dict(data)

        assert '*' in masked['api_key']
        assert '*' in masked['password']
        assert masked['username'] == 'john'  # Not masked
        assert '*' in masked['email']

    def test_mask_non_string_values(self):
        """Should handle non-string values gracefully."""
        result = SensitiveDataMasker.mask(12345)
        assert result == 12345

        result = SensitiveDataMasker.mask(None)
        assert result is None


class TestInputValidator:
    """Tests for InputValidator class."""

    def test_validate_limit_valid(self):
        """Should accept valid limit values."""
        assert InputValidator.validate_limit(50) == 50
        assert InputValidator.validate_limit(1) == 1
        assert InputValidator.validate_limit(1000) == 1000

    def test_validate_limit_too_low(self):
        """Should reject limit < 1."""
        with pytest.raises(ValueError):
            InputValidator.validate_limit(0)

        with pytest.raises(ValueError):
            InputValidator.validate_limit(-5)

    def test_validate_limit_too_high(self):
        """Should reject limit > max."""
        with pytest.raises(ValueError):
            InputValidator.validate_limit(2000)

    def test_validate_limit_non_integer(self):
        """Should reject non-integer values."""
        with pytest.raises(ValueError):
            InputValidator.validate_limit("50")

    def test_validate_offset_valid(self):
        """Should accept valid offset values."""
        assert InputValidator.validate_offset(0) == 0
        assert InputValidator.validate_offset(1000) == 1000
        assert InputValidator.validate_offset(1000000) == 1000000

    def test_validate_offset_negative(self):
        """Should reject negative offset."""
        with pytest.raises(ValueError):
            InputValidator.validate_offset(-1)

    def test_validate_offset_too_high(self):
        """Should reject offset > max."""
        with pytest.raises(ValueError):
            InputValidator.validate_offset(10000001)

    def test_sanitize_search_query_valid(self):
        """Should accept valid search queries."""
        assert InputValidator.sanitize_search_query("ear infection") == "ear infection"
        assert InputValidator.sanitize_search_query("  tinnitus  ") == "tinnitus"

    def test_sanitize_search_query_empty(self):
        """Should reject empty query."""
        with pytest.raises(ValueError):
            InputValidator.sanitize_search_query("")

        with pytest.raises(ValueError):
            InputValidator.sanitize_search_query("   ")

    def test_sanitize_search_query_too_long(self):
        """Should reject query > max length."""
        long_query = "a" * 501
        with pytest.raises(ValueError):
            InputValidator.sanitize_search_query(long_query)

    def test_sanitize_search_query_dangerous_chars(self):
        """Should reject queries with dangerous characters."""
        dangerous_queries = [
            "test<script>alert(1)</script>",
            "test';DROP TABLE--",
            "test|cat",
            "test&whoami",
            "test`whoami`",
        ]

        for query in dangerous_queries:
            with pytest.raises(ValueError):
                InputValidator.sanitize_search_query(query)

    def test_validate_email_valid(self):
        """Should accept valid email addresses."""
        assert InputValidator.validate_email("user@example.com") == "user@example.com"
        assert InputValidator.validate_email("  user@example.com  ") == "user@example.com"

    def test_validate_email_invalid_format(self):
        """Should reject invalid email formats."""
        invalid_emails = [
            "notanemail",
            "user@",
            "@example.com",
            "user@example",
            "user name@example.com",
        ]

        for email in invalid_emails:
            with pytest.raises(ValueError):
                InputValidator.validate_email(email)

    def test_validate_email_too_long(self):
        """Should reject email > 254 characters."""
        long_email = "a" * 250 + "@example.com"
        with pytest.raises(ValueError):
            InputValidator.validate_email(long_email)


class TestAPIKeyValidator:
    """Tests for APIKeyValidator class."""

    def test_validate_key_format_valid(self):
        """Should accept valid API key format."""
        assert APIKeyValidator.validate_key_format("a" * 32) is True
        assert APIKeyValidator.validate_key_format("a" * 50) is True
        assert APIKeyValidator.validate_key_format("sk_live_abc-123_def456") is True

    def test_validate_key_format_too_short(self):
        """Should reject key < 32 characters."""
        assert APIKeyValidator.validate_key_format("short") is False

    def test_validate_key_format_invalid_chars(self):
        """Should reject keys with invalid characters."""
        assert APIKeyValidator.validate_key_format("a" * 30 + "!@#") is False
        assert APIKeyValidator.validate_key_format("a" * 30 + " x") is False

    def test_validate_key_format_empty(self):
        """Should reject empty or None keys."""
        assert APIKeyValidator.validate_key_format("") is False
        assert APIKeyValidator.validate_key_format(None) is False

    def test_hash_key(self):
        """Should hash API key."""
        api_key = "test-api-key-" + "a" * 20
        hashed = APIKeyValidator.hash_key(api_key)

        # Hash should be different from original
        assert hashed != api_key

        # Hash should be consistent
        hashed2 = APIKeyValidator.hash_key(api_key)
        assert hashed == hashed2

        # Hash should be hex string (SHA-256 = 64 chars)
        assert len(hashed) == 64
        assert all(c in "0123456789abcdef" for c in hashed)

    def test_verify_key(self):
        """Should verify API key against hash."""
        api_key = "test-api-key-" + "a" * 20
        hashed = APIKeyValidator.hash_key(api_key)

        assert APIKeyValidator.verify_key(api_key, hashed) is True
        assert APIKeyValidator.verify_key("wrong-key", hashed) is False


class TestRequestLogger:
    """Tests for RequestLogger class."""

    def test_log_request_success(self, caplog):
        """Should log successful request."""
        RequestContext.set_request_id("test-123")

        RequestLogger.log_request(
            method="GET",
            path="/api/items",
            status_code=200,
            duration_ms=15.5
        )

        # Check that something was logged
        assert len(caplog.records) > 0

    def test_log_request_error(self, caplog):
        """Should log request error."""
        RequestContext.set_request_id("test-456")

        RequestLogger.log_request(
            method="POST",
            path="/api/collect",
            status_code=500,
            error="Database connection failed"
        )

        # Check that error was logged
        assert len(caplog.records) > 0


class TestEdgeCases:
    """Edge case tests."""

    def test_mask_empty_string(self):
        """Should handle empty strings."""
        assert SensitiveDataMasker.mask("") == ""

    def test_mask_only_special_chars(self):
        """Should handle strings with only special characters."""
        result = SensitiveDataMasker.mask("!@#$%^&*()")
        assert len(result) == 10

    def test_validate_limit_boundary_values(self):
        """Should validate boundary values correctly."""
        assert InputValidator.validate_limit(1) == 1  # Min
        assert InputValidator.validate_limit(1000) == 1000  # Max

    def test_validate_offset_boundary_values(self):
        """Should validate offset boundary values correctly."""
        assert InputValidator.validate_offset(0) == 0  # Min
        assert InputValidator.validate_offset(1000000) == 1000000  # Max

    def test_email_with_special_formats(self):
        """Should handle special but valid email formats."""
        assert InputValidator.validate_email("user+tag@example.co.uk") == "user+tag@example.co.uk"
        assert InputValidator.validate_email("first.last@example.com") == "first.last@example.com"
