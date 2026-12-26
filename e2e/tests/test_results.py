"""File manager: the Results page of a table file.

Airflow is not part of these tests (the CI stack runs without it), so they
check the states the app shows before Airflow has written anything: nothing
chosen yet, and chosen but not processed. The table itself is tested in the
app's unit tests against a real DuckDB file.

Every test works in its own folder from the `workspace` fixture.
"""

import re

import pytest
from playwright.sync_api import expect

import config
from helpers import MakeFile
from pages.files_page import FilesPage

pytestmark = pytest.mark.skipif(
    not config.RESULTS, reason="the app under test has no DUCKDB_PATH"
)

SEO = "query,device,clicks\ndjango,mobile,12\ndjango,desktop,9\nairflow,mobile,7\n"


def test_65_results_ask_for_a_grouping_first(
    files_page: FilesPage, workspace: str, make_file: MakeFile
):
    """TC-65: a table file with no grouping chosen points to the grouping page."""
    files_page.upload(make_file("a.csv", SEO), make_file("b.csv", SEO))

    results = files_page.open_results("a.csv")

    expect(results.heading).to_have_text("Results: a.csv")
    expect(results.state).to_have_attribute("data-state", "unconfigured")
    expect(results.state).to_contain_text("Choose a grouping first")
    grouping = results.choose_grouping()
    expect(grouping.heading).to_have_text("Grouping: a.csv")


def test_66_saved_grouping_waits_for_airflow(
    files_page: FilesPage, workspace: str, make_file: MakeFile
):
    """TC-66: after Save the page names the grouping and waits for Airflow."""
    grouping = files_page.upload_table(make_file("seo.csv", SEO))
    grouping.choose("device", ("sum", "clicks"))

    results = files_page.open_results("seo.csv")

    expect(results.rule).to_contain_text("Grouped by device, sum(clicks).")
    # With Airflow running (the local stand) it may already be done; in CI
    # there is no Airflow, and the page waits.
    expect(results.state).to_have_attribute("data-state", re.compile("waiting|done"))
    results.go_back()
    expect(files_page.entry("seo.csv")).to_be_visible()


def test_67_only_table_files_have_results(
    files_page: FilesPage, workspace: str, make_file: MakeFile
):
    """TC-67: a text file has no Results link."""
    files_page.upload(make_file("notes.txt", "hello"))

    # Without the file itself there would be no link either.
    expect(files_page.entry("notes.txt")).to_be_visible()
    expect(files_page.results_link("notes.txt")).to_have_count(0)
