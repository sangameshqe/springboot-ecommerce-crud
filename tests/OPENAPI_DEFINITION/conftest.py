# conftest.py
import os
import re
from pathlib import Path
from typing import Any, Dict

import pytest
import requests
import yaml

# --------------------------
# Configuration loader
# --------------------------


def _substitute_env_vars(obj: Any) -> Any:
    """
    Recursively substitute ${VAR} placeholders in strings with environment variables.
    If a variable is not set, leave the placeholder as-is.
    """
    env_var_pattern = re.compile(r"\$\{(?P<var_name>[A-Za-z_][A-Za-z0-9_]*)\}")

    def _subst(value: Any) -> Any:
        if isinstance(value, str):
            return env_var_pattern.sub(lambda m: os.environ.get(m.group("var_name"), m.group(0)), value)
        if isinstance(value, dict):
            return {k: _subst(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_subst(item) for item in value]
        return value

    return _subst(obj)


def load_config(config_path: Path) -> Dict[str, Any]:
    if not config_path.is_file():
        raise FileNotFoundError(f"Config file not found at: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Allow environment variable substitution like ${VAR}
    # Example in YAML: host: ${OPENAPI_DEFINITION_API_HOST}
    substituted = _substitute_env_vars(content)
    config = yaml.safe_load(substituted) or {}

    return config


def find_config() -> Path:
    """
    Find config.yml in the same directory as this conftest.py file.
    Uses pathlib to locate the file, ensuring cross-platform compatibility.
    """
    conftest_dir = Path(__file__).parent.resolve()
    config_file = Path(os.path.join(str(conftest_dir), "config.yml"))
    return config_file


# --------------------------
# API Helper and Client
# --------------------------

class APIHelper:
    def __init__(self, config: Dict[str, Any]):
        self._config = config
        api = config.get("api", {})
        self._api_key = api.get("key")  # may be None if not provided
        self._oauth2_token = api.get("token")  # may be None if not provided
        self._host = (api.get("host") or "").strip() if api.get("host") else ""

        # Normalize base URL: strip spaces and trailing slash
        if self._host:
            self._base_url = self._host.rstrip("/")
        else:
            self._base_url = ""

    @property
    def base_url(self) -> str:
        return self._base_url

    def _merge_headers(self, headers: Dict[str, str] | None) -> Dict[str, str]:
        headers = dict(headers or {})
        if self._api_key:
            headers.setdefault("X-API-Key", str(self._api_key))
        if self._oauth2_token:
            headers.setdefault("Authorization", f"Bearer {self._oauth2_token}")
        headers.setdefault("Content-Type", "application/json")
        return headers

    def make_request(
        self,
        endpoint: str,
        params: Dict[str, Any] | None = None,
        headers: Dict[str, str] | None = None,
        method: str = "GET",
        **kwargs,
    ) -> requests.Response:
        if not self._base_url:
            raise RuntimeError("API base URL is not configured (api.host missing).")

        url = f"{self._base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        merged_headers = self._merge_headers(headers)

        session = requests.Session()
        return session.request(method=method.upper(), url=url, params=params, headers=merged_headers, **kwargs)


class APIClient:
    def __init__(self, helper: APIHelper):
        self._helper = helper

    def get(self, endpoint: str, headers: Dict[str, str] | None = None, params: Dict[str, Any] | None = None) -> requests.Response:
        return self._helper.make_request(endpoint=endpoint, headers=headers, params=params, method="GET")

    # You can add other methods (post, put, delete) if needed in tests.


# --------------------------
# Schema Validator
# --------------------------

class SchemaValidator:
    """
    Auto-generated schema validator methods.
    Each method returns True if all required fields exist in the provided data dictionary, else False.

    Note:
    - Required fields are derived from the schema's "required" list when present.
    - If "required" is missing, required_fields is left empty (no assumptions are made).
    - Nested validation is applied for fields that are objects with their own "required" entries.
    """

    def validate_schema_product(self, product_data: Dict[str, Any]) -> bool:
        """
        Validate Product object schema.
        Required fields: (none specified in schema -> empty list)
        """
        required_fields = []  # Schema did not define 'required', so no fields are enforced.
        return all(field in product_data for field in required_fields)


# --------------------------
# Pytest Fixtures
# --------------------------

@pytest.fixture(scope="session")
def config() -> Dict[str, Any]:
    """
    Load configuration from config.yml found alongside conftest.py.
    Performs environment variable substitution for ${VAR} patterns.
    """
    config_path = find_config()
    try:
        cfg = load_config(config_path)
        return cfg
    except Exception as e:
        pytest.fail(f"Failed to load configuration from {config_path}: {e}")


@pytest.fixture(scope="session")
def api_helper(config: Dict[str, Any]) -> APIHelper:
    """
    Session-scoped API helper with base URL and auth integration.
    """
    return APIHelper(config)


@pytest.fixture(scope="function")
def api_client(api_helper: APIHelper) -> APIClient:
    """
    Function-scoped API client backed by api_helper.
    """
    return APIClient(api_helper)


@pytest.fixture(scope="session")
def valid_api_key(config: Dict[str, Any]) -> str | None:
    """
    Extract a valid API key from config or environment fallback:
    - First checks config.api.key
    - Falls back to env var API_KEY if present
    - Returns None if neither is available
    """
    api = config.get("api", {})
    key = api.get("key") if isinstance(api, dict) else None
    if not key:
        key = os.environ.get("API_KEY")
    return key


@pytest.fixture(scope="session")
def invalid_api_key() -> str:
    """
    Dummy invalid API key for testing negative cases.
    """
    return "INVALID_DUMMY_API_KEY_12345"


@pytest.fixture(scope="session")
def valid_location(config: Dict[str, Any]) -> str:
    """
    Provide a test location parameter.
    - First tries config.get("test_location")
    - Falls back to env var TEST_LOCATION
    - Otherwise defaults to 'US'
    """
    location = config.get("test_location") if config else None
    if not location:
        location = os.environ.get("TEST_LOCATION", "US")
    return location


@pytest.fixture(scope="session")
def oauth2_token(config: Dict[str, Any]) -> str | None:
    """
    Extract OAuth2 token from config or environment fallback:
    - First checks config.api.token
    - Falls back to env var OAUTH2_TOKEN if present
    - Returns None if neither is available
    """
    api = config.get("api", {})
    token = api.get("token") if isinstance(api, dict) else None
    if not token:
        token = os.environ.get("OAUTH2_TOKEN")
    return token
