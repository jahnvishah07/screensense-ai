from difflib import SequenceMatcher
import re

KNOWN_ERRORS = [
    "FileNotFoundError",
    "ModuleNotFoundError",
    "ImportError",
    "NameError",
    "TypeError",
    "ValueError",
    "SyntaxError",
    "IndentationError",
    "AttributeError",
    "KeyError",
    "IndexError",
    "PermissionError",
    "ConnectionError",
    "ZeroDivisionError",
    "RuntimeError",
    "MemoryError",
    "TimeoutError"
]

ERROR_PATTERNS = {
    "ERR_FILE_NOT_FOUND": [
        "err_file_not_found",
        "file not found"
    ],

    "ERR_CONNECTION_REFUSED": [
        "err_connection_refused",
        "connection refused"
    ],

    "ERR_NAME_NOT_RESOLVED": [
        "err_name_not_resolved",
        "name not resolved"
    ],

    "404 Not Found": [
        "404 not found",
        "404 error"
    ],

    "403 Forbidden": [
        "403 forbidden"
    ],

    "500 Internal Server Error": [
        "500 internal server error"
    ],

    "Node Module Not Found": [
        "cannot find module",
        "module_not_found"
    ],

    "NPM Error": [
        "npm err",
        "npm error"
    ],

    "EADDRINUSE": [
        "eaddrinuse",
        "address already in use"
    ],

    "Database Connection Error": [
        "database connection failed",
        "database connection error",
        "connection to database failed"
    ],

    "Database Access Denied": [
        "access denied for user"
    ],

    "Unknown Database": [
        "unknown database"
    ],

    "SQL Syntax Error": [
        "sql syntax",
        "syntax error in sql"
    ]
}


def similarity(text1, text2):
    return SequenceMatcher(
        None,
        text1.lower(),
        text2.lower()
    ).ratio()


def detect_error(extracted_text):

    if not extracted_text or not extracted_text.strip():
        return {
            "detected": False,
            "error_type": None,
            "confidence": 0
        }

    normalized_text = extracted_text.lower()

    for error_type, patterns in ERROR_PATTERNS.items():

        for pattern in patterns:

            if pattern.lower() in normalized_text:

                return {
                    "detected": True,
                    "error_type": error_type,
                    "confidence": 100.0
                }

    words = re.findall(
        r"[A-Za-z][A-Za-z0-9_]*",
        extracted_text
    )

    best_match = None
    best_score = 0

    for word in words:

        for error in KNOWN_ERRORS:

            score = similarity(word, error)

            if score > best_score:
                best_score = score
                best_match = error

    if best_score >= 0.70:

        return {
            "detected": True,
            "error_type": best_match,
            "confidence": round(best_score * 100, 1)
        }

    return {
        "detected": False,
        "error_type": None,
        "confidence": 0
    }