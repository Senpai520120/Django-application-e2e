"""User list of the admin panel: /manage/"""

import re

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage
from pages.user_roles_page import UserRolesPage


class UsersPage(BasePage):
    path = "/manage/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Users")
        self.search_input = page.get_by_role("searchbox")
        self.search_button = page.get_by_role("button", name="Search")
        self.new_user_link = page.get_by_role("link", name="+ New user")
        self.nothing_found = page.get_by_text("Nothing found.")
        # The first cell of every row of the list, from top to bottom.
        # get_by_role("rowgroup") finds <thead> and <tbody>; .last is <tbody>.
        self.usernames = page.get_by_role("rowgroup").last.locator("td:first-child")

    def search(self, text: str) -> None:
        """Search and wait for the filtered list.

        Without the wait, a check right after the search (a row count, or
        "this badge is gone") could run against the old, unfiltered list.
        """
        self.search_input.fill(text)
        self.click_and_load(self.search_button)

    def row(self, username: str) -> Locator:
        """The table row of one user."""
        return self.rows_with(username)

    def role_badge(self, username: str, role: str) -> Locator:
        """A role name shown in the user's row, for example "admin"."""
        return self.row(username).get_by_text(role, exact=True)

    def roles_link(self, username: str) -> Locator:
        return self.row(username).get_by_role("link", name="Roles")

    def open_roles_of(self, username: str) -> UserRolesPage:
        """Find the user and click "Roles" in their row."""
        self.search(username)
        self.click_and_load(self.roles_link(username))
        return UserRolesPage(self.page)

    def user_id(self, username: str) -> str:
        """The user's number in the database, read from their "Roles" link.

        The link looks like /manage/users/12/roles/ (or a full address
        ending the same way), so we take the number after "/users/".
        """
        self.search(username)
        href = self.roles_link(username).get_attribute("href") or ""
        match = re.search(r"/users/(\d+)/", href)
        assert match, f"no user id in the Roles link of {username}: {href!r}"
        return match.group(1)

    def deactivate_button(self, username: str) -> Locator:
        return self.row(username).get_by_role("button", name="Deactivate")

    def deactivate(self, username: str) -> None:
        """Click "Deactivate" in the user's row and wait for the server."""
        self.click_and_load(self.deactivate_button(username))

    def activate_button(self, username: str) -> Locator:
        return self.row(username).get_by_role("button", name="Activate")
