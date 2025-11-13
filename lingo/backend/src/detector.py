import re
from typing import Any

# Patterns to skip
ID_PATTERNS = [
    r".*[Ii]d$",       # userId, id, postId
    r".*[Uu]uid$",     # uuid
    r"^key$",          # key
    r"^token$",        # token
]

# Keys that are enums/codes
ENUM_KEYS = {
    "status", "type", "category", "role",
    "currency", "method", "code", "lang"
}

# Common message field names
MESSAGE_KEYS = {
    "message", "description", "title", "content",
    "text", "comment", "body", "bio", "name"
}

# Regex patterns
EMAIL_REGEX = r"^[\w\.-]+@[\w\.-]+\.\w+$"
URL_REGEX = r"^https?://"
DATE_REGEX = r"^\d{4}-\d{2}-\d{2}"


def should_translate(key: str, value: Any) -> bool:
    """
    Determine if a field should be translated

    Returns True if:
    - Value is a string with multiple words OR
    - Key is a known message field

    Returns False if:
    - Not a string
    - Matches ID patterns
    - Is an enum key
    - Is email/URL/date
    - Is all caps (likely a code)
    """
    if not isinstance(value, str) or len(value) == 0:
        return False

    # Skip IDs
    if any(re.match(pattern, key, re.IGNORECASE) for pattern in ID_PATTERNS):
        return False

    # Skip enums
    if key.lower() in ENUM_KEYS:
        return False

    # Skip emails
    if re.match(EMAIL_REGEX, value):
        return False

    # Skip URLs
    if re.match(URL_REGEX, value):
        return False

    # Skip dates
    if re.match(DATE_REGEX, value):
        return False

    # Skip if all caps and short (likely a code like "ACTIVE", "SUCCESS")
    if len(value) < 20 and value.isupper():
        return False

    # Translate if known message key
    if key.lower() in MESSAGE_KEYS:
        return True

    # Translate if multiple words (natural language)
    if len(value.split()) > 1:
        return True

    return False


def test_detector():
    """Test cases for detector"""
    test_cases = [
        # (key, value, expected)
        ("userId", "123", False),
        ("id", "abc-def", False),
        ("email", "test@example.com", False),
        ("url", "https://example.com", False),
        ("status", "active", False),
        ("code", "SUCCESS", False),
        ("message", "Hello world", True),
        ("title", "Test", True),  # Message key
        ("description", "This is a test", True),
        ("name", "John Doe", True),
        ("content", "Lorem ipsum dolor sit amet", True),
    ]

    for key, value, expected in test_cases:
        result = should_translate(key, value)
        status = "✓" if result == expected else "✗"
        print(f"{status} {key}={value} -> {result} (expected {expected})")


if __name__ == "__main__":
    test_detector()
