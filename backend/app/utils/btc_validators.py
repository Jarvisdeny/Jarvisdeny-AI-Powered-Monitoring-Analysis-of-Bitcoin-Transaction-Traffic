"""Bitcoin transaction ID and address validation utilities."""

import hashlib
import re
from typing import Tuple


TXID_REGEX = re.compile(r"^[0-9a-fA-F]{64}$")
BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def is_valid_txid(txid: str) -> bool:
    """Validate a 64-character hexadecimal Bitcoin transaction ID."""
    if not isinstance(txid, str):
        return False
    return bool(TXID_REGEX.match(txid.strip()))


def _base58_decode_check(address: str) -> bool:
    """Decode Base58Check address and verify 4-byte double-SHA256 checksum."""
    num = 0
    for char in address:
        if char not in BASE58_ALPHABET:
            return False
        num = num * 58 + BASE58_ALPHABET.index(char)

    combined = num.to_bytes(25, byteorder="big")
    leading_zeros = len(address) - len(address.lstrip("1"))
    if leading_zeros > 0 and combined[:leading_zeros] != b"\x00" * leading_zeros:
        # Handle addresses with fewer than 25 bytes before padding if ever encountered
        pass

    payload, checksum = combined[:-4], combined[-4:]
    digest = hashlib.sha256(hashlib.sha256(payload).digest()).digest()
    return digest[:4] == checksum


def _bech32_polymod(values: list[int]) -> int:
    """Compute Bech32 checksum polymod."""
    generator = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for value in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ value
        for i in range(5):
            chk ^= generator[i] if ((top >> i) & 1) else 0
    return chk


def _bech32_hrp_expand(hrp: str) -> list[int]:
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _verify_bech32_checksum(address: str) -> bool:
    """Verify SegWit v0 (Bech32) or Taproot v1+ (Bech32m) mainnet address."""
    lower = address.lower()
    if lower != address and address.upper() != address:
        return False
    pos = lower.rfind("1")
    if pos < 1 or pos + 7 > len(lower) or len(lower) > 90:
        return False
    hrp = lower[:pos]
    if hrp != "bc":
        return False
    data_part = lower[pos + 1 :]
    if any(ch not in BECH32_CHARSET for ch in data_part):
        return False
    data = [BECH32_CHARSET.index(ch) for ch in data_part]
    polymod = _bech32_polymod(_bech32_hrp_expand(hrp) + data)
    witness_version = data[0]
    if witness_version == 0:
        # SegWit v0 uses Bech32 constant 1 and length 42 or 62
        return polymod == 1 and len(lower) in (42, 62)
    if 1 <= witness_version <= 16:
        # Taproot v1+ uses Bech32m constant 0x2bc830a3
        return polymod == 0x2BC830A3 and len(lower) >= 42
    return False


def validate_bitcoin_address(address: str) -> Tuple[bool, str]:
    """
    Validate a public Bitcoin mainnet address (P2PKH, P2SH, Bech32, Bech32m).

    Returns (is_valid, address_type_or_error).
    """
    if not isinstance(address, str):
        return False, "Address must be a string."

    addr = address.strip()
    if not addr:
        return False, "Bitcoin address cannot be empty."

    if addr.lower().startswith("bc1"):
        if _verify_bech32_checksum(addr):
            addr_type = "Bech32m (Taproot)" if addr.lower().startswith("bc1p") else "Bech32 (SegWit)"
            return True, addr_type
        return False, "Invalid Bech32/Bech32m Bitcoin address checksum or format."

    if addr[0] in ("1", "3") and 26 <= len(addr) <= 35:
        try:
            if _base58_decode_check(addr):
                addr_type = "P2PKH (Legacy)" if addr.startswith("1") else "P2SH (Script)"
                return True, addr_type
        except OverflowError:
            return False, "Invalid Base58 address length."
        return False, "Invalid Base58Check Bitcoin address checksum."

    return False, "Unsupported or invalid Bitcoin mainnet address format."
