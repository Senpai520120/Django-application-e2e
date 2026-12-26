"""Form with the roles of one user: /manage/users/<id>/roles/

There is no fixed address: the page is opened from the user list
with UsersPage.open_roles_of().
"""

from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class UserRolesPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.save_button = page.get_by_role("button", name="Save")
        self.cancel_link = page.get_by_role("link", name="Cancel")
        self.own_admin_role_error = page.get_by_text(
            "You cannot take the admin role from yourself"
        )

    def role_checkbox(self, role: str) -> Locator:
        """The checkbox of a role: "admin" or "user"."""
        return self.page.get_by_role("checkbox", name=role, exact=True)

    def grant(self, role: str) -> None:
        """Tick the role and save."""
        self.role_checkbox(role).check()
        self.click_and_load(self.save_button)

    def revoke(self, role: str) -> None:
        """Untick the role and save."""
        self.role_checkbox(role).uncheck()
        self.click_and_load(self.save_button)

    def cancel(self) -> None:
        self.click_and_load(self.cancel_link)

    def role_id(self, role: str) -> str:
        """The role's number in the database: the value of its checkbox.

        Never empty: a form sent with an empty role would be refused for
        that reason alone, and a test of the permission check would prove
        nothing.
        """
        value = self.role_checkbox(role).get_attribute("value")
        assert value, f'the "{role}" checkbox has no value'
        return value
