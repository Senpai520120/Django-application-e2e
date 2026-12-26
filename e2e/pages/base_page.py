"""What every page of the app has: an address, a header and status messages."""

from typing import Self

from playwright.sync_api import Locator, Page


class BasePage:
    # Address of the page. Every page class sets its own.
    path = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

        # The green or red message the app shows after an action,
        # for example "User demo_user disabled."
        self.status_message = page.get_by_role("status")

        self.sign_out_button = page.get_by_role("button", name="Sign out")

    def open(self) -> Self:
        """Go to this page's address and return the page object itself.

        Returning `self` lets us write `LoginPage(page).open().sign_in(...)`.
        """
        self.page.goto(self.path)
        return self

    def header_link(self, name: str) -> Locator:
        """A link in the top bar: "Files", "Users", "Roles" or "Audit"."""
        return self.page.get_by_role("banner").get_by_role(
            "link", name=name, exact=True
        )

    def rows_with(self, *cells: str) -> Locator:
        """Table rows that have a cell with exactly each of these texts.

        Exactly: "demo_user" does not also match "demo_user01".
        """
        rows = self.page.get_by_role("row")
        for text in cells:
            cell = self.page.get_by_role("cell", name=text, exact=True)
            rows = rows.filter(has=cell)
        return rows

    def click_and_load(self, element: Locator) -> None:
        """Click a button or a link, and wait for the page it leads to.

        Every form of the app answers with a new page (after a redirect, or
        the same page with errors), and so does a link. We wait until that
        page has loaded, not only until the server answered. Otherwise the
        next step of a test can still see the old page: a check passes on
        stale content, or a field is filled just before the page is replaced.
        Fast browsers (WebKit) show this at once. So every Page Object method
        that sends a form or returns the next page object clicks through here.
        """
        with self.page.expect_navigation():
            element.click()

    def sign_out(self) -> None:
        self.click_and_load(self.sign_out_button)
