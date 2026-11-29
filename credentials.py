"""Read the ReelEngine project credential without putting it in files or argv."""

import ctypes
import os
import re
import sys


SERVICE = b"com.reelengine.openai"
ACCOUNT = b"reelengine-local"
SECURITY_FRAMEWORK = "/System/Library/Frameworks/Security.framework/Security"
DUPLICATE_ITEM = -25299


def security_framework():
    return ctypes.CDLL(SECURITY_FRAMEWORK)


def keychain_api_key():
    security = security_framework()
    find = security.SecKeychainFindGenericPassword
    find.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32,
                     ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32),
                     ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    find.restype = ctypes.c_int32
    free = security.SecKeychainItemFreeContent
    free.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    free.restype = ctypes.c_int32
    length, data = ctypes.c_uint32(), ctypes.c_void_p()
    result = find(None, len(SERVICE), SERVICE, len(ACCOUNT), ACCOUNT,
                  ctypes.byref(length), ctypes.byref(data), None)
    if result:
        raise ValueError(f"Cannot read ReelEngine's macOS Keychain item (OSStatus {result})")
    try:
        secret = ctypes.string_at(data, length.value)
        if not is_project_key(secret):
            raise ValueError("ReelEngine's macOS Keychain item has an invalid credential format")
        return secret.decode("ascii")
    finally:
        free(None, data)


def is_project_key(secret):
    return re.fullmatch(rb"sk-proj-[A-Za-z0-9_-]{20,500}", secret) is not None


def store_project_key(secret):
    if sys.platform != "darwin":
        raise ValueError("Project key storage requires macOS Keychain")
    if not is_project_key(secret):
        raise ValueError("Expected a project API key")
    add = security_framework().SecKeychainAddGenericPassword
    add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32,
                    ctypes.c_char_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_void_p]
    add.restype = ctypes.c_int32
    result = add(None, len(SERVICE), SERVICE, len(ACCOUNT), ACCOUNT, len(secret), secret, None)
    if result == DUPLICATE_ITEM:
        raise ValueError("A ReelEngine macOS Keychain item already exists")
    if result:
        raise ValueError(f"Cannot save ReelEngine's macOS Keychain item (OSStatus {result})")


def load_api_key():
    if sys.platform == "darwin":
        return keychain_api_key()
    return os.environ.get("OPENAI_API_KEY")
