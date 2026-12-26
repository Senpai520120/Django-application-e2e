"""Path and name normalisation for the file manager.

The single place that decides what a user is allowed to address. Anything that
leads outside the storage root is rejected here, not in the views.
"""

import posixpath
import re
import unicodedata

from django.core.exceptions import SuspiciousFileOperation
from django.utils.text import get_valid_filename

MAX_NAME_LENGTH = 120

# Separators, control characters, and whatever breaks Windows paths.
_FORBIDDEN_IN_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
# Microsoft's list ("Naming Files, Paths, and Namespaces"): COM1-COM9 and
# LPT1-LPT9, and the superscript 1-3 too. COM0 and COM10 are ordinary names.
_DEVICE_DIGITS = [*"123456789", chr(0xB9), chr(0xB2), chr(0xB3)]
_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{digit}" for digit in _DEVICE_DIGITS),
    *(f"LPT{digit}" for digit in _DEVICE_DIGITS),
}
_DRIVE_LETTER = re.compile(r"^[a-zA-Z]:")


def clean_name(name: str) -> str:
    """One file or folder name, safe to write into the storage.

    Rejects path separators, control and invisible characters, leading and
    trailing dots, names reserved by Windows, and names that are simply too long.
    """
    if not isinstance(name, str):
        raise SuspiciousFileOperation("The name must be a string.")

    # A null byte is rejected rather than stripped: otherwise
    # file\x00.exe would quietly become file.exe.
    if "\x00" in name:
        raise SuspiciousFileOperation("The name contains a null byte.")

    name = name.strip()
    if not name:
        raise SuspiciousFileOperation("Empty name.")

    if _FORBIDDEN_IN_NAME.search(name):
        raise SuspiciousFileOperation("The name contains forbidden characters.")

    # Invisible characters: control (Cc) and format (Cf) ones. A right-to-left
    # override shows "photo<RLO>gpj.exe" as "photoexe.jpg", hiding the extension.
    if any(unicodedata.category(char) in ("Cc", "Cf") for char in name):
        raise SuspiciousFileOperation("The name contains invisible characters.")

    # ".", ".." and leading or trailing dots: either a way out or invisible
    # clutter. Nothing left means the name was only dots and spaces.
    name = name.strip(". ")
    if not name:
        raise SuspiciousFileOperation("Name is not allowed.")

    stem = name.split(".", 1)[0].upper()
    if stem in _WINDOWS_RESERVED:
        raise SuspiciousFileOperation(f"The name {name!r} is reserved by the system.")

    if len(name) > MAX_NAME_LENGTH:
        raise SuspiciousFileOperation(
            f"The name is longer than {MAX_NAME_LENGTH} characters."
        )

    return name


def upload_name(raw: str) -> str:
    """The name an uploaded file is stored under: "my sales.csv" -> "my_sales.csv".

    The browser may send a whole path; only its last part counts. Django's
    get_valid_filename drops what is not a letter, a digit, "_", "-" or ".",
    so "!!!.csv" would become a file called just "csv". Such a name is
    rejected: the user picks a better one instead of losing the extension.
    """
    name = clean_name(raw.rsplit("/", 1)[-1].rsplit("\\", 1)[-1])
    # An added letter keeps get_valid_filename from failing on "!!!" with a
    # message of its own; clean_name never leaves a leading dot, so one here
    # means that nothing stood before the extension.
    valid = get_valid_filename(f"x{name}")[1:]
    if not valid or valid.startswith("."):
        raise SuspiciousFileOperation(
            "The name needs at least one letter or digit before the extension."
        )
    # Again: what is left may be a reserved name.
    return clean_name(valid)


def normalize_path(path: str | None) -> str:
    """A relative path inside the storage root.

    Returns a posix-style path with no leading slash: "", "docs", "docs/2024".
    Absolute paths, drive letters, `..` and null bytes are treated as an attack.
    """
    if not path:
        return ""

    if not isinstance(path, str):
        raise SuspiciousFileOperation("The path must be a string.")

    if "\x00" in path:
        raise SuspiciousFileOperation("The path contains a null byte.")

    # The user may come from a Windows client, so normalise the separators.
    path = path.replace("\\", "/").strip()

    if path.startswith("/") or _DRIVE_LETTER.match(path):
        raise SuspiciousFileOperation("Absolute paths are not allowed.")

    parts: list[str] = []
    for part in path.split("/"):
        # Each folder name is trimmed the way clean_name trims it, so "docs /a"
        # and "docs/a" are one folder, and " .. " is refused like "..".
        part = part.strip()
        if part in ("", "."):
            continue
        if part == "..":
            raise SuspiciousFileOperation("Escaping the storage root is forbidden.")
        parts.append(part)

    normalized = posixpath.normpath("/".join(parts)) if parts else ""
    if normalized in (".", "/"):
        return ""

    # normpath should not have unwound anything, but check the result as well.
    if normalized.startswith(("..", "/")):
        raise SuspiciousFileOperation("Escaping the storage root is forbidden.")
    # The drive check above sees the raw text only: "./C:" becomes "C:" here.
    if _DRIVE_LETTER.match(normalized):
        raise SuspiciousFileOperation("Absolute paths are not allowed.")

    return normalized


def join_path(path: str, name: str) -> str:
    """Path to a nested item: clean the name first, then join."""
    parent = normalize_path(path)
    child = clean_name(name)
    # join("", child) is just child, so the root needs no special case.
    return posixpath.join(parent, child)


def parent_path(path: str) -> str:
    """Parent folder of a path. For the root it is the root again."""
    normalized = normalize_path(path)
    if not normalized:
        return ""
    return posixpath.dirname(normalized)


def breadcrumbs(path: str) -> list[tuple[str, str]]:
    """(folder name, path) pairs for navigating from the root to the current folder."""
    normalized = normalize_path(path)
    if not normalized:
        return []

    crumbs: list[tuple[str, str]] = []
    walked = ""
    for part in normalized.split("/"):
        walked = posixpath.join(walked, part)
        crumbs.append((part, walked))
    return crumbs
