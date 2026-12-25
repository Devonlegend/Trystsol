from rest_framework.throttling import SimpleRateThrottle

from apps.common.request_ip import client_ip


class AuthRateThrottle(SimpleRateThrottle):
    """IP-based throttle for nonce and verification endpoints."""

    scope = "auth"

    def get_ident(self, request):
        return client_ip(request)

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}
