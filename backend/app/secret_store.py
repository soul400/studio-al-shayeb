"""Windows DPAPI-backed storage for local application secrets.

Secrets are encrypted for the current Windows user and machine context.
The format is versioned so future migrations can be implemented safely.
"""
from __future__ import annotations

import base64
import ctypes
import os
from ctypes import wintypes

_PREFIX = "dpapi:v1:"


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def is_protected_secret(value: str) -> bool:
    return value.startswith(_PREFIX)


def _dpapi_transform(value: bytes, *, protect: bool) -> bytes:
    if os.name != "nt":
        raise RuntimeError(
            "Windows DPAPI is required to read or write stored secrets. "
            "Run the desktop backend on Windows; no plaintext fallback is permitted."
        )

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    source_buffer = ctypes.create_string_buffer(value)
    source = DATA_BLOB(len(value), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_byte)))
    destination = DATA_BLOB()
    description = wintypes.LPWSTR()

    if protect:
        ok = crypt32.CryptProtectData(
            ctypes.byref(source),
            "STUDIO AL-SHAYEB local secret",
            None,
            None,
            None,
            0,
            ctypes.byref(destination),
        )
    else:
        ok = crypt32.CryptUnprotectData(
            ctypes.byref(source),
            ctypes.byref(description),
            None,
            None,
            None,
            0,
            ctypes.byref(destination),
        )

    if not ok:
        error = ctypes.get_last_error()
        raise OSError(error, f"Windows DPAPI operation failed (error {error}).")

    try:
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        kernel32.LocalFree(destination.pbData)
        if description:
            kernel32.LocalFree(description)


def protect_secret(value: str) -> str:
    if not value:
        return value
    encrypted = _dpapi_transform(value.encode("utf-8"), protect=True)
    return _PREFIX + base64.urlsafe_b64encode(encrypted).decode("ascii")


def unprotect_secret(value: str) -> str:
    if not is_protected_secret(value):
        return value
    encoded = value[len(_PREFIX):]
    try:
        encrypted = base64.urlsafe_b64decode(encoded.encode("ascii"))
    except Exception as exc:
        raise ValueError("Stored DPAPI secret has an invalid encoding.") from exc
    return _dpapi_transform(encrypted, protect=False).decode("utf-8")
