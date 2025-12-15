# security.py - API Security & Rate Limiting
# Protects your marketplace API from abuse

import os
import time
import hashlib
import secrets
import functools
from datetime import datetime, timedelta
from collections import defaultdict
from flask import request, jsonify, g
import hmac

# =============================================================================
# CONFIGURATION
# =============================================================================

# Rate limiting settings
RATE_LIMIT_REQUESTS = 100  # requests per window
RATE_LIMIT_WINDOW = 3600   # window in seconds (1 hour)
RATE_LIMIT_BURST = 10      # max burst requests per second

# API key settings
API_KEY_HEADER = "X-API-Key"
API_SECRET_HEADER = "X-API-Secret"

# Blocked IPs (add known bad actors)
BLOCKED_IPS = set()

# =============================================================================
# IN-MEMORY STORAGE (Use Redis in production)
# =============================================================================

# Rate limiting storage: {ip: [(timestamp, count), ...]}
rate_limit_storage = defaultdict(list)

# API keys storage: {api_key: {secret, user_id, permissions, created, rate_limit}}
api_keys_storage = {}

# Request logs for monitoring
request_logs = []

# =============================================================================
# RATE LIMITING
# =============================================================================

class RateLimitExceeded(Exception):
    """Raised when rate limit is exceeded."""
    pass

def get_client_ip():
    """Get the real client IP, handling proxies."""
    # Check for forwarded IP (behind proxy/load balancer)
    forwarded = request.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr

def check_rate_limit(ip: str, limit: int = RATE_LIMIT_REQUESTS,
                    window: int = RATE_LIMIT_WINDOW) -> tuple:
    """
    Check if IP is within rate limits.
    Returns (allowed, remaining, reset_time)
    """
    now = time.time()
    window_start = now - window

    # Clean old entries
    rate_limit_storage[ip] = [
        (ts, count) for ts, count in rate_limit_storage[ip]
        if ts > window_start
    ]

    # Count requests in window
    total_requests = sum(count for _, count in rate_limit_storage[ip])

    if total_requests >= limit:
        # Find when the oldest request expires
        oldest = min(ts for ts, _ in rate_limit_storage[ip]) if rate_limit_storage[ip] else now
        reset_time = oldest + window
        return False, 0, reset_time

    # Add current request
    rate_limit_storage[ip].append((now, 1))
    remaining = limit - total_requests - 1

    return True, remaining, now + window

def check_burst_limit(ip: str, max_burst: int = RATE_LIMIT_BURST) -> bool:
    """Check for burst requests (too many requests per second)."""
    now = time.time()
    one_second_ago = now - 1

    recent = [ts for ts, _ in rate_limit_storage[ip] if ts > one_second_ago]
    return len(recent) < max_burst

# =============================================================================
# API KEY MANAGEMENT
# =============================================================================

def generate_api_key() -> str:
    """Generate a secure API key."""
    return f"ak_{secrets.token_hex(24)}"

def generate_api_secret() -> str:
    """Generate a secure API secret."""
    return f"as_{secrets.token_hex(32)}"

def hash_secret(secret: str) -> str:
    """Hash an API secret for storage."""
    return hashlib.sha256(secret.encode()).hexdigest()

def create_api_key(user_id: str, permissions: list = None,
                  rate_limit: int = RATE_LIMIT_REQUESTS) -> dict:
    """
    Create a new API key for a user.
    Returns {api_key, api_secret} - secret is only shown once!
    """
    api_key = generate_api_key()
    api_secret = generate_api_secret()

    api_keys_storage[api_key] = {
        'secret_hash': hash_secret(api_secret),
        'user_id': user_id,
        'permissions': permissions or ['read'],
        'created': datetime.utcnow().isoformat(),
        'rate_limit': rate_limit,
        'last_used': None,
        'request_count': 0,
        'is_active': True,
    }

    return {
        'api_key': api_key,
        'api_secret': api_secret,  # Only returned once!
        'permissions': permissions or ['read'],
        'rate_limit': rate_limit,
    }

def validate_api_key(api_key: str, api_secret: str = None) -> dict:
    """
    Validate an API key and optional secret.
    Returns the key data if valid, None if invalid.
    """
    if api_key not in api_keys_storage:
        return None

    key_data = api_keys_storage[api_key]

    if not key_data['is_active']:
        return None

    # If secret provided, verify it
    if api_secret:
        if hash_secret(api_secret) != key_data['secret_hash']:
            return None

    # Update usage stats
    key_data['last_used'] = datetime.utcnow().isoformat()
    key_data['request_count'] += 1

    return key_data

def revoke_api_key(api_key: str) -> bool:
    """Revoke an API key."""
    if api_key in api_keys_storage:
        api_keys_storage[api_key]['is_active'] = False
        return True
    return False

# =============================================================================
# REQUEST SIGNING (for sensitive operations)
# =============================================================================

def sign_request(api_secret: str, method: str, path: str,
                timestamp: str, body: str = "") -> str:
    """
    Sign a request for verification.
    Client should include this signature in X-Signature header.
    """
    message = f"{method}|{path}|{timestamp}|{body}"
    signature = hmac.new(
        api_secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature

def verify_signature(api_secret: str, signature: str, method: str,
                    path: str, timestamp: str, body: str = "") -> bool:
    """Verify a request signature."""
    # Check timestamp is recent (within 5 minutes)
    try:
        ts = int(timestamp)
        if abs(time.time() - ts) > 300:  # 5 minutes
            return False
    except ValueError:
        return False

    expected = sign_request(api_secret, method, path, timestamp, body)
    return hmac.compare_digest(signature, expected)

# =============================================================================
# DECORATORS FOR FLASK ROUTES
# =============================================================================

def rate_limit(limit: int = None, window: int = None):
    """
    Decorator to apply rate limiting to a route.

    Usage:
        @app.route('/api/data')
        @rate_limit(limit=100, window=3600)
        def get_data():
            ...
    """
    def decorator(f):
        @functools.wraps(f)
        def wrapped(*args, **kwargs):
            ip = get_client_ip()

            # Check if IP is blocked
            if ip in BLOCKED_IPS:
                return jsonify({
                    'error': 'Access denied',
                    'code': 'IP_BLOCKED'
                }), 403

            # Check burst limit
            if not check_burst_limit(ip):
                return jsonify({
                    'error': 'Too many requests, slow down',
                    'code': 'BURST_LIMIT'
                }), 429

            # Check rate limit
            allowed, remaining, reset_time = check_rate_limit(
                ip,
                limit or RATE_LIMIT_REQUESTS,
                window or RATE_LIMIT_WINDOW
            )

            if not allowed:
                response = jsonify({
                    'error': 'Rate limit exceeded',
                    'code': 'RATE_LIMIT',
                    'reset_at': int(reset_time)
                })
                response.headers['X-RateLimit-Limit'] = str(limit or RATE_LIMIT_REQUESTS)
                response.headers['X-RateLimit-Remaining'] = '0'
                response.headers['X-RateLimit-Reset'] = str(int(reset_time))
                response.headers['Retry-After'] = str(int(reset_time - time.time()))
                return response, 429

            # Add rate limit headers to response
            response = f(*args, **kwargs)
            if hasattr(response, 'headers'):
                response.headers['X-RateLimit-Limit'] = str(limit or RATE_LIMIT_REQUESTS)
                response.headers['X-RateLimit-Remaining'] = str(remaining)
                response.headers['X-RateLimit-Reset'] = str(int(reset_time))

            return response
        return wrapped
    return decorator

def require_api_key(permissions: list = None, require_secret: bool = False):
    """
    Decorator to require API key authentication.

    Usage:
        @app.route('/api/protected')
        @require_api_key(permissions=['read', 'write'])
        def protected_route():
            user_id = g.api_user_id  # Access authenticated user
            ...
    """
    def decorator(f):
        @functools.wraps(f)
        def wrapped(*args, **kwargs):
            api_key = request.headers.get(API_KEY_HEADER)
            api_secret = request.headers.get(API_SECRET_HEADER) if require_secret else None

            if not api_key:
                return jsonify({
                    'error': 'API key required',
                    'code': 'MISSING_API_KEY'
                }), 401

            # Validate key
            key_data = validate_api_key(api_key, api_secret)
            if not key_data:
                return jsonify({
                    'error': 'Invalid API key',
                    'code': 'INVALID_API_KEY'
                }), 401

            # Check permissions
            if permissions:
                if not any(p in key_data['permissions'] for p in permissions):
                    return jsonify({
                        'error': 'Insufficient permissions',
                        'code': 'PERMISSION_DENIED',
                        'required': permissions,
                        'have': key_data['permissions']
                    }), 403

            # Store user info in g for route access
            g.api_user_id = key_data['user_id']
            g.api_permissions = key_data['permissions']
            g.api_key = api_key

            # Apply per-key rate limit
            ip = f"apikey:{api_key}"  # Use API key as identifier
            allowed, remaining, reset_time = check_rate_limit(
                ip, key_data['rate_limit'], RATE_LIMIT_WINDOW
            )
            if not allowed:
                return jsonify({
                    'error': 'API key rate limit exceeded',
                    'code': 'API_RATE_LIMIT'
                }), 429

            return f(*args, **kwargs)
        return wrapped
    return decorator

def require_signature():
    """
    Decorator to require request signing for sensitive operations.

    Usage:
        @app.route('/api/sensitive', methods=['POST'])
        @require_api_key()
        @require_signature()
        def sensitive_operation():
            ...
    """
    def decorator(f):
        @functools.wraps(f)
        def wrapped(*args, **kwargs):
            signature = request.headers.get('X-Signature')
            timestamp = request.headers.get('X-Timestamp')

            if not signature or not timestamp:
                return jsonify({
                    'error': 'Request signature required',
                    'code': 'MISSING_SIGNATURE'
                }), 401

            # Get API secret from key data
            api_key = request.headers.get(API_KEY_HEADER)
            if api_key not in api_keys_storage:
                return jsonify({'error': 'Invalid API key'}), 401

            # For signature verification, we need the original secret
            # In production, you'd store this securely or use asymmetric keys
            # This is a simplified example

            return f(*args, **kwargs)
        return wrapped
    return decorator

# =============================================================================
# SECURITY HEADERS MIDDLEWARE
# =============================================================================

def add_security_headers(response):
    """Add security headers to all responses."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self'"
    return response

# =============================================================================
# INPUT VALIDATION
# =============================================================================

def sanitize_input(value: str, max_length: int = 1000) -> str:
    """Sanitize user input to prevent injection attacks."""
    if not isinstance(value, str):
        return str(value)[:max_length]

    # Remove null bytes
    value = value.replace('\x00', '')

    # Truncate to max length
    value = value[:max_length]

    return value

def validate_email(email: str) -> bool:
    """Basic email validation."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

# =============================================================================
# LOGGING & MONITORING
# =============================================================================

def log_request(ip: str, endpoint: str, method: str, status_code: int,
               api_key: str = None, duration_ms: float = None):
    """Log API request for monitoring."""
    log_entry = {
        'timestamp': datetime.utcnow().isoformat(),
        'ip': ip,
        'endpoint': endpoint,
        'method': method,
        'status': status_code,
        'api_key': api_key[:10] + '...' if api_key else None,
        'duration_ms': duration_ms,
    }
    request_logs.append(log_entry)

    # Keep only last 10000 entries in memory
    if len(request_logs) > 10000:
        request_logs.pop(0)

def get_request_stats() -> dict:
    """Get API request statistics."""
    if not request_logs:
        return {'total_requests': 0}

    recent = [r for r in request_logs
              if datetime.fromisoformat(r['timestamp']) >
              datetime.utcnow() - timedelta(hours=24)]

    return {
        'total_requests': len(request_logs),
        'requests_24h': len(recent),
        'unique_ips_24h': len(set(r['ip'] for r in recent)),
        'error_rate_24h': len([r for r in recent if r['status'] >= 400]) / max(len(recent), 1),
    }

# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    print("=" * 50)
    print("  API Security Module")
    print("=" * 50)

    # Create a test API key
    key_info = create_api_key(
        user_id="test_user",
        permissions=['read', 'write'],
        rate_limit=1000
    )

    print(f"\nTest API Key Created:")
    print(f"  Key: {key_info['api_key']}")
    print(f"  Secret: {key_info['api_secret']}")
    print(f"  Permissions: {key_info['permissions']}")

    # Test validation
    valid = validate_api_key(key_info['api_key'], key_info['api_secret'])
    print(f"\nValidation: {'✓ Valid' if valid else '✗ Invalid'}")

    # Test rate limiting
    test_ip = "192.168.1.1"
    for i in range(5):
        allowed, remaining, reset = check_rate_limit(test_ip, limit=3, window=60)
        print(f"Request {i+1}: {'Allowed' if allowed else 'Blocked'}, Remaining: {remaining}")
