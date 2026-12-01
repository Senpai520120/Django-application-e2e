"""files/paths.py checked against rules instead of examples.

The example tests in test_files_paths.py list the attacks someone thought of.
Here Hypothesis makes up hundreds of paths and names itself, biased towards
the characters that matter (slashes, dots, null bytes, control characters),
and each test states a rule that must hold for every one of them. When a rule
breaks, Hypothesis shrinks the input to the smallest one that still breaks it.
"""

import posixpath
import unicodedata

import pytest
from django.core.exceptions import SuspiciousFileOperation
from hypothesis import example, given
from hypothesis import strategies as st

from files.paths import (
    _WINDOWS_RESERVED,
    MAX_NAME_LENGTH,
    breadcrumbs,
    clean_name,
    join_path,
    normalize_path,
    parent_path,
)

BACKSLASH = chr(92)
NUL = chr(0)

# Pieces an attacker would combine, mixed with arbitrary text so that the
# rest of Unicode gets its turn too.
TRICKY = st.sampled_from(
    ["/", BACKSLASH, ".", "..", "", " ", NUL, ":", "C:", "a", "docs", "x.csv"]
)
PATHS = st.one_of(
    st.lists(TRICKY, max_size=8).map("".join),
    st.lists(st.one_of(TRICKY, st.text(max_size=5)), max_size=6).map("/".join),
    st.text(),
)
NAMES = st.one_of(
    st.text(max_size=MAX_NAME_LENGTH + 10),
    st.lists(TRICKY, max_size=6).map("".join),
)
# Names nobody should refuse: letters and digits, a dot in the middle.
PLAIN_PART = st.text(
    alphabet=st.characters(categories=["Lu", "Ll", "Nd"]), min_size=1, max_size=20
)


def refused(function, value):
    """Call it; None when it refuses the input the way it should."""
    try:
        return function(value)
    except SuspiciousFileOperation:
        return None


@given(PATHS)
@example("docs/../../etc/passwd")
@example("..")
@example(BACKSLASH + BACKSLASH + "server" + BACKSLASH + "share")
def test_a_normalized_path_never_leaves_the_root(path):
    result = refused(normalize_path, path)
    if result is None:
        return
    parts = result.split("/") if result else []
    assert ".." not in parts
    assert "." not in parts
    assert "" not in parts  # no leading, trailing or doubled slash
    assert BACKSLASH not in result
    assert NUL not in result


@given(PATHS)
# Found by Hypothesis in CI: a folder kept its trailing space, and "./"
# hid a drive letter from the check on the raw text.
@example("0 /")
@example("./C:")
def test_normalizing_twice_changes_nothing(path):
    result = refused(normalize_path, path)
    if result is not None:
        assert normalize_path(result) == result


@given(st.lists(PLAIN_PART, min_size=1, max_size=5))
def test_a_plain_path_is_kept_as_it_is(parts):
    path = "/".join(parts)
    assert normalize_path(path) == path


@given(NAMES)
@example("CON")
@example("photo" + chr(0x202E) + "gpj.exe")
@example(". .")
def test_a_clean_name_is_safe_to_write(name):
    result = refused(clean_name, name)
    if result is None:
        return
    assert 1 <= len(result) <= MAX_NAME_LENGTH
    assert not any(char in result for char in '<>:"/|?*' + BACKSLASH)
    assert not any(unicodedata.category(char) in ("Cc", "Cf") for char in result)
    assert result == result.strip(". ")
    assert result.split(".", 1)[0].upper() not in _WINDOWS_RESERVED


@given(NAMES)
def test_cleaning_twice_changes_nothing(name):
    result = refused(clean_name, name)
    if result is not None:
        assert clean_name(result) == result


@given(PATHS, NAMES)
def test_a_joined_path_stays_under_its_folder(path, name):
    try:
        joined = join_path(path, name)
    except SuspiciousFileOperation:
        return
    folder = normalize_path(path)
    assert normalize_path(joined) == joined
    assert posixpath.dirname(joined) == folder
    assert parent_path(joined) == folder


@given(st.lists(PLAIN_PART, min_size=1, max_size=5))
def test_breadcrumbs_end_at_the_folder_itself(parts):
    path = "/".join(parts)
    crumbs = breadcrumbs(path)
    assert [name for name, _ in crumbs] == parts
    assert crumbs[-1][1] == path


@pytest.mark.parametrize("bad", [None, 42, b"docs"])
def test_only_text_is_accepted(bad):
    if bad is None:
        assert normalize_path(bad) == ""
        return
    with pytest.raises(SuspiciousFileOperation):
        normalize_path(bad)
    with pytest.raises(SuspiciousFileOperation):
        clean_name(bad)
