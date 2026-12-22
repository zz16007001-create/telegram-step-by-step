"""توقيع التحديثات والتحقق منه — مكتبة واحدة للبرنامج وأداة النشر.

Ed25519 بتنفيذ بايثون خالص (بلا مكتبات خارجية على الهاتف):
البرنامج يتحقق بالمفتاح العام المدمج، وأداة النشر توقّع بالمفتاح
الخاص الذي عند صاحب البرنامج فقط ولا يدخل الحزمة أبدًا.
"""
import hashlib

_Q = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _Q - 2, _Q) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)
_BY = 4 * pow(5, _Q - 2, _Q) % _Q


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = x * _I % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_B = (_xrecover(_BY), _BY)


def _edwards(p, q):
    x1, y1 = p
    x2, y2 = q
    denom = pow(1 + _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    x3 = (x1 * y2 + x2 * y1) * denom % _Q
    denom = pow(1 - _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    y3 = (y1 * y2 + x1 * x2) * denom % _Q
    return x3, y3


def _scalarmult(p, e):
    if e == 0:
        return 0, 1
    q = _scalarmult(p, e // 2)
    q = _edwards(q, q)
    if e & 1:
        q = _edwards(q, p)
    return q


def _encode_int(y):
    return y.to_bytes(32, "little")


def _encode_point(p):
    x, y = p
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8)) for i in range(32))


def _decode_int(s):
    return int.from_bytes(s, "little")


def _decode_point(s):
    y = sum(((s[i // 8] >> (i % 8)) & 1) << i for i in range(255))
    x = _xrecover(y)
    if x & 1 != (s[31] >> 7):
        x = _Q - x
    return x, y


def _hint(m):
    return int.from_bytes(hashlib.sha512(m).digest(), "little")


def _secret_expand(seed):
    h = hashlib.sha512(seed).digest()
    a = 2 ** 254 + sum(2 ** i * ((h[i // 8] >> (i % 8)) & 1) for i in range(3, 254))
    return a, h[32:]


def public_key(seed):
    """seed: 32 بايت سرية. يرجع المفتاح العام 32 بايت."""
    a, _ = _secret_expand(seed)
    return _encode_point(_scalarmult(_B, a))


def sign(seed, message):
    a, prefix = _secret_expand(seed)
    pk = _encode_point(_scalarmult(_B, a))
    r = _hint(prefix + message)
    r_point = _encode_point(_scalarmult(_B, r))
    s = (r + _hint(r_point + pk + message) * a) % _L
    return r_point + _encode_int(s)


def verify(public, message, signature):
    try:
        if len(public) != 32 or len(signature) != 64:
            return False
        r_point = _decode_point(signature[:32])
        a_point = _decode_point(public)
        s = _decode_int(signature[32:])
        if s >= _L:
            return False
        h = _hint(signature[:32] + public + message)
        return _scalarmult(_B, s) == _edwards(r_point, _scalarmult(a_point, h))
    except Exception:
        return False
