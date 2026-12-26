"""New name for a file or a folder: /files/rename/?path=...

There is no fixed address: the page is opened from the file list
with FilesPage.start_rename().
"""

from playwright.sync_api import Page

from pages.base_page import BasePage


class RenamePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.new_name_input = page.get_by_label("New name")
        self.save_button = page.get_by_role("button", name="Save")

    def rename_to(self, new_name: str) -> None:
        self.new_name_input.fill(new_name)
        self.click_and_load(self.save_button)
