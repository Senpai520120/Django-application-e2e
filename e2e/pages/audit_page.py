"""Audit log of role changes: /manage/audit/"""

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class AuditPage(BasePage):
    path = "/manage/audit/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Audit: role changes")

    def record_cells(self, username: str, action: str) -> Locator:
        """The cells of one record: when, who, action, role, to whom.

        We look for the record by the user it is about and the action, not
        for the newest one: another test may change a role at the same time.
        """
        return self.rows_with(username, action).get_by_role("cell")
