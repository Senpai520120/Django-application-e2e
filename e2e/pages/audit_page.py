"""Audit log of role changes: /manage/audit/"""

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class AuditPage(BasePage):
    path = "/manage/audit/"

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Audit: role changes")

    def record_cells(self, username: str, action: str) -> Locator:
        """The cells of one record: when, who, action, role, to whom.

        We look for the record by the user it is about and the action, not
        for the newest one: another test may change a role at the same time.
        """
        record = self.page.get_by_role("row")
        for text in (username, action):
            cell = self.page.get_by_role("cell", name=text, exact=True)
            record = record.filter(has=cell)
        return record.get_by_role("cell")
