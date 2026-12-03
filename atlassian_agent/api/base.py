import logging
from typing import Any

import requests
from scion_sdk.tls.profile import ResolvedTLSProfile
from scion_sdk.tls.resolve import resolve_tls_profile

from ..models import Response

logger = logging.getLogger(__name__)


class BaseAtlassianClient:
    _REQUEST_TIMEOUT: int = 30

    def __init__(
        self,
        base_url: str,
        username: str,
        token: str,
        tls_profile: ResolvedTLSProfile | None = None,
        bearer_token: str | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.token = token
        self.tls_profile = tls_profile or resolve_tls_profile("ATLASSIAN")
        self.bearer_token = bearer_token
        self.session = requests.Session()
        self.tls_profile.configure_requests_session(self.session)
        if bearer_token:
            # OIDC delegation or 3LO OAuth — use Bearer token
            self.session.headers["Authorization"] = f"Bearer {bearer_token}"
        else:
            # Basic auth — email + API token
            self.session.auth = (self.username, self.token)

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            response = self.session.request(
                method, url, params=params, json=json, timeout=self._REQUEST_TIMEOUT
            )
            # We don't call raise_for_status() immediately to handle error responses gracefully in the Response model
            return Response.from_requests_response(response)
        except Exception as e:
            logger.error("Atlassian request failed: error_type=%s", type(e).__name__)
            return Response(status_code=500, data=None, message="Operation failed")
