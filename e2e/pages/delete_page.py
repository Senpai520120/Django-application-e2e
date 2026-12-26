"""Confirmation of a deletion: /files/delete/?path=...

There is no fixed address: the page is opened from the file list
with FilesPage.start_delete().
"""

from playwright.sync_api import Page

from pages.base_page import BasePage


class DeletePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.delete_button = page.get_by_role("button", name="Delete")
        self.cancel_link = page.get_by_role("link", name="Cancel")
        self.folder_contents_warning = page.get_by_text(
            "The folder will be deleted with everything inside"
        )

    def confirm(self) -> None:
        self.click_and_load(self.delete_button)

    def cancel(self) -> None:
        self.click_and_load(self.cancel_link)
