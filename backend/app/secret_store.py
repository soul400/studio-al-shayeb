"""Windows DPAPI-backed storage for local application secrets.

Secrets are encrypted for the current Windows user and machine context.
The versioned envelope makes later migrations explicit.
"""
from __future__ import annotations

import base64
import ctypes
import os
from ctypes import wintypes

_PREFIX = "dpapi:v1:"
CRYPTPROTECT_UI_FORBIDDEN = 0x1


class DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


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

    blob_ptr = ctypes.POINTER(DATA_BLOB)
    crypt32.CryptProtectData.argtypes = [
        blob_ptr, wintypes.LPCWSTR, blob_ptr, wintypes.LPVOID,
        wintypes.LPVOID, wintypes.DWORD, blob_ptr,
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        blob_ptr, ctypes.POINTER(wintypes.LPWSTR), blob_ptr,
        wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, blob_ptr,
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL

    source_buffer = ctypes.create_string_buffer(value, len(value))
    source = DATA_BLOB(
        len(value),
        ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_byte)),
    )
    destination = DATA_BLOB()
    description = wintypes.LPWSTR()

    if protect:
        ok = crypt32.CryptProtectData(
            ctypes.byref(source),
            "STUDIO AL-SHAYEB local secret",
            None,
            None,
            None,
            CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(destination),
        )
    else:
        ok = crypt32.CryptUnprotectData(
            ctypes.byref(source),
            ctypes.byref(description),
            None,
            None,
            None,
            CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(destination),
        )

    if not ok:
        error = ctypes.get_last_error()
        raise OSError(error, f"Windows DPAPI operation failed (error {error}).")

    try:
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        if destination.pbData:
            kernel32.LocalFree(ctypes.cast(destination.pbData, wintypes.HLOCAL))
        if description:
            kernel32.LocalFree(ctypes.cast(description, wintypes.HLOCAL))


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
