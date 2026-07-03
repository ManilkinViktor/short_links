from fastapi import Request


def client_ip(request: Request) -> str:
    # X-Forwarded-For is intentionally ignored: without a trusted reverse-proxy
    # any client can spoof it to bypass rate limiting.
    # Wire up a trusted-proxy list before enabling X-Forwarded-For support.
    return request.client.host if request.client else "unknown"
