"""File manager: /files/"""

from pathlib import Path
from typing import Self
from urllib.parse import quote

from playwright.sync_api import Download, Locator, Page

from pages.base_page import BasePage
from pages.delete_page import DeletePage
from pages.grouping_page import GroupingPage
from pages.rename_page import RenamePage
from pages.results_page import ResultsPage


class FilesPage(BasePage):
    path = "/files/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Files")
        self.new_folder_input = page.get_by_label("New folder")
        self.create_folder_button = page.get_by_role("button", name="Create folder")
        self.file_input = page.get_by_label("Upload files")
        self.upload_button = page.get_by_role("button", name="Upload", exact=True)
        self.empty_folder_text = page.get_by_text("Folder is empty.")

        # Breadcrumbs: "Root / folder / subfolder". The current folder
        # is marked with aria-current="page".
        self.breadcrumbs = page.get_by_role("navigation", name="Path")
        self.current_folder = self.breadcrumbs.locator("[aria-current='page']")

    def open_folder_by_path(self, folder_path: str) -> Self:
        """Open a folder straight by its address, for example "e2e_workspace_1a2b"."""
        self.page.goto(f"{self.path}?path={quote(folder_path)}")
        return self

    # --- one entry of the list (a file or a folder) ---

    def entry(self, name: str) -> Locator:
        """The link with the name of a file or a folder."""
        return self.page.get_by_role("link", name=name, exact=True)

    def entry_row(self, name: str) -> Locator:
        """The whole table row of a file or a folder: name, type, size, date."""
        return self.page.get_by_role("row").filter(has=self.entry(name))

    # --- actions ---

    def create_folder(self, name: str) -> None:
        self.new_folder_input.fill(name)
        self.click_and_load(self.create_folder_button)

    def open_folder(self, name: str) -> None:
        self.entry(name).click()

    def upload(self, *files: Path) -> None:
        """Upload one or several files from the disk."""
        self.file_input.set_input_files(list(files))
        self.click_and_load(self.upload_button)

    def upload_table(self, file: Path) -> GroupingPage:
        """Upload one table file: the app opens its grouping page by itself."""
        self.upload(file)
        return GroupingPage(self.page)

    def download(self, name: str) -> Download:
        """Click a file name and wait until the browser has the file."""
        # Start waiting for the download first, then click.
        with self.page.expect_download() as download_info:
            self.entry(name).click()
        return download_info.value

    def start_delete(self, name: str) -> DeletePage:
        """Click "Delete" next to an entry. A confirmation page opens.

        exact=True: without it "Delete a" would also match "Delete a2",
        and the wrong entry could be deleted.
        """
        self.click_and_load(
            self.page.get_by_role("link", name=f"Delete {name}", exact=True)
        )
        return DeletePage(self.page)

    def delete(self, name: str) -> None:
        """Delete an entry and confirm."""
        self.start_delete(name).confirm()

    def start_rename(self, name: str) -> RenamePage:
        """Click "Rename" next to an entry. A page with its name opens."""
        self.click_and_load(
            self.page.get_by_role("link", name=f"Rename {name}", exact=True)
        )
        return RenamePage(self.page)

    def rename(self, name: str, new_name: str) -> None:
        self.start_rename(name).rename_to(new_name)

    # --- table files ---

    def grouping_link(self, name: str) -> Locator:
        """ "Grouping" next to a table file; other files have none."""
        return self.page.get_by_role("link", name=f"Grouping {name}", exact=True)

    def results_link(self, name: str) -> Locator:
        """ "Results" next to a table file, when the app reads Airflow's DuckDB."""
        return self.page.get_by_role("link", name=f"Results {name}", exact=True)

    def grouping_status(self, name: str) -> Locator:
        """The line next to a table file's name: "by category, sum(qty)"."""
        return self.entry_row(name).get_by_test_id("grouping-status")

    def open_grouping(self, name: str) -> GroupingPage:
        self.click_and_load(self.grouping_link(name))
        return GroupingPage(self.page)

    def open_results(self, name: str) -> ResultsPage:
        self.click_and_load(self.results_link(name))
        return ResultsPage(self.page)

    # --- breadcrumbs ---

    def breadcrumb(self, name: str) -> Locator:
        """A link in the breadcrumbs, for example "Root"."""
        return self.breadcrumbs.get_by_role("link", name=name, exact=True)
