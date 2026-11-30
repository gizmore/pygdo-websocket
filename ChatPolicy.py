import hmac

from gdo.base.Application import Application


EMBED_PREFIX = 'ws-embed:'
INHERIT_POLICY = '---'


def encode_policy(*flags: bool | None) -> str:
    return ''.join('-' if value is None else '1' if value else '0' for value in flags)


def signature(policy: str, cookie: str) -> str:
    secret = Application.config('core.secret')
    if not secret or not cookie:
        return ''
    return hmac.digest(secret.encode(), f'pygdo-ws-embed:v1:{policy}:{cookie}'.encode(), 'sha256').hex()


def parse_auth(frame: str) -> tuple[str, str] | None:
    if frame.startswith('livestream:'):
        return frame.removeprefix('livestream:'), '0--'
    if not frame.startswith(EMBED_PREFIX):
        return frame, INHERIT_POLICY
    fields = frame.removeprefix(EMBED_PREFIX).split(':', 2)
    if len(fields) != 3:
        return None
    policy, mac, cookie = fields
    if len(policy) != 3 or any(flag not in '-01' for flag in policy):
        return None
    if len(mac) != 64 or not mac.isascii():
        return None
    expected = signature(policy, cookie)
    return (cookie, policy) if expected and hmac.compare_digest(mac, expected) else None
