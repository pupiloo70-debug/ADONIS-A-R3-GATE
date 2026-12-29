"""Offline Ed25519 primitives. Authenticity of bytes is not authority or truth."""
import base64, hashlib, json, re
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

HEX = re.compile(r"[0-9a-f]{64}\Z")
def canonical(obj):
    # Project-specific canonical subset: ASCII-escaped JSON, sorted keys, no floats.
    # Not RFC 8785 compatibility. Reject ambiguous Unicode, large integers and types.
    def check(x):
        if x is None or type(x) is bool: return
        if type(x) is int and -(2**53-1) <= x <= 2**53-1: return
        if type(x) is str:
            x.encode("utf-8", errors="strict"); return
        if type(x) is list:
            for v in x: check(v)
            return
        if type(x) is dict:
            for k,v in x.items():
                if type(k) is not str: raise ValueError("NON_STRING_KEY")
                check(k); check(v)
            return
        raise ValueError("UNSUPPORTED_CANONICAL_TYPE")
    check(obj)
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def fingerprint(raw):
    if type(raw) is not bytes or len(raw)!=32: raise ValueError("INVALID_PUBLIC_KEY")
    return hashlib.sha256(raw).hexdigest()

def signed_bytes(domain, payload):
    if domain not in ("SGP-RSI-BUNDLE-V1", "SGP-RSI-ROTATION-V1", "SGP-RSI-RECEIPT-V1"):
        raise ValueError("INVALID_DOMAIN")
    return domain.encode("ascii")+b"\x00"+canonical(payload)

def verify(raw, signature, domain, payload):
    try:
        if type(signature) is not str: return False
        sig=base64.b64decode(signature,validate=True)
        if len(sig)!=64 or base64.b64encode(sig).decode()!=signature: return False
        Ed25519PublicKey.from_public_bytes(raw).verify(sig,signed_bytes(domain,payload))
        return True
    except (InvalidSignature,ValueError,TypeError,UnicodeError):
        return False

def verify_lineage(anchor_raw, rotations, expected_tip_sha256, expected_sequence, revoked=()):
    """Externally pinned anchor AND expected tip/sequence; no self-appointed R3 key.
    Offline revocation view is supplied by the trusted caller; freshness is not proven."""
    if type(expected_sequence) is not int or expected_sequence<0: raise ValueError("INVALID_SEQUENCE")
    if len(rotations)!=expected_sequence: raise ValueError("LINEAGE_LENGTH_MISMATCH")
    current=anchor_raw; seen={fingerprint(current)}
    for seq,record in enumerate(rotations,1):
        p=record["payload"]
        if set(p)!={"sequence","previous_fingerprint","next_public_key_hex","scope"}:
            raise ValueError("ROTATION_FIELDS")
        if type(p["sequence"]) is not int or p["sequence"]!=seq or p["previous_fingerprint"]!=fingerprint(current) or p["scope"]!="SYNTHETIC_RESEARCH_KEY_ROTATION":
            raise ValueError("ROTATION_BOUNDARY")
        if not verify(current,record["signature"],"SGP-RSI-ROTATION-V1",p):
            raise ValueError("INVALID_ROTATION_SIGNATURE")
        nxt=bytes.fromhex(p["next_public_key_hex"])
        fp=fingerprint(nxt)
        if fp in seen: raise ValueError("KEY_REUSE")
        current=nxt;seen.add(fp)
    if fingerprint(current)!=expected_tip_sha256: raise ValueError("UNTRUSTED_TIP")
    if fingerprint(current) in revoked: raise ValueError("REVOKED_TIP")
    return current
