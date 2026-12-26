"""Admin panel: searching, creating and switching off users."""

import re

from playwright.sync_api import Page, expect
from pytest_playwright.pytest_playwright import CreateContextCallback

import config
from config import User
from helpers import sign_in, unique_name
from pages.home_page import HomePage
from pages.keycloak_login_page import KeycloakLoginPage
from pages.login_page import LoginPage
from pages.user_create_page import UserCreatePage
from pages.users_page import UsersPage


def test_12_admin_finds_user_by_search(admin_page: Page):
    """TC-12: searching by username shows that user and nobody else."""
    users_page = UsersPage(admin_page).open()

    users_page.search("demo_user05")

    expect(users_page.usernames).to_have_text(["demo_user05"])


def test_13_admin_creates_user(admin_page: Page, username_to_create: str):
    """TC-13: an admin creates a user and finds them in the list."""
    username = username_to_create
    create_page = UserCreatePage(admin_page).open()

    create_page.create_user(username, config.NEW_USER_PASSWORD)

    users_page = UsersPage(admin_page)
    expect(users_page.status_message).to_contain_text(f"User {username} created.")
    users_page.search(username)
    expect(users_page.row(username)).to_be_visible()


def test_14_new_user_can_sign_in(page: Page, new_user: User):
    """TC-14: a user created by an admin can sign in with their password.

    With SSO the panel also creates the Keycloak account, password included.
    """
    sign_in(page, new_user)

    expect(HomePage(page).heading).to_have_text(
        f"You are signed in as {new_user.username}"
    )


def test_15_numeric_password_is_rejected(admin_page: Page):
    """TC-15: a password made only of digits is rejected, no user is created."""
    username = unique_name("weak")
    create_page = UserCreatePage(admin_page).open()

    create_page.create_user(username, "52012000")

    expect(create_page.numeric_password_error).to_be_visible()
    users_page = UsersPage(admin_page).open()
    users_page.search(username)
    expect(users_page.nothing_found).to_be_visible()


def test_16_deactivated_user_cannot_sign_in(
    admin_page: Page, new_user: User, new_context: CreateContextCallback
):
    """TC-16: an admin switches a user off and that user can no longer sign in."""
    users_page = UsersPage(admin_page).open()
    users_page.search(new_user.username)

    users_page.deactivate(new_user.username)

    expect(users_page.status_message).to_contain_text(
        f"User {new_user.username} disabled."
    )
    expect(users_page.activate_button(new_user.username)).to_be_visible()

    # Try to sign in as that user in a separate browser.
    other_browser = new_context().new_page()
    if config.SSO:
        # Keycloak knows the password; the app refuses the switched-off user.
        other_browser.goto("/login/")
        KeycloakLoginPage(other_browser).sign_in(new_user.username, new_user.password)
        expect(other_browser).to_have_url(re.compile(r"/login/failed/$"))
    else:
        login_page = LoginPage(other_browser).open()
        login_page.sign_in(new_user.username, new_user.password)
        expect(login_page.error_message).to_be_visible()


def test_37_admin_cannot_deactivate_themselves(admin_page: Page):
    """TC-37: an admin cannot switch off their own account."""
    users_page = UsersPage(admin_page).open()
    users_page.search(config.ADMIN.username)

    users_page.deactivate(config.ADMIN.username)

    expect(users_page.status_message).to_contain_text("You cannot switch yourself off.")
    expect(users_page.deactivate_button(config.ADMIN.username)).to_be_visible()


def test_38_deactivated_user_is_signed_out_at_once(
    page: Page, new_user: User, admin_browser: Page
):
    """TC-38: a signed-in user loses access as soon as an admin switches them off."""
    sign_in(page, new_user)
    expect(HomePage(page).heading).to_be_visible()
    users_page = UsersPage(admin_browser).open()
    users_page.search(new_user.username)

    users_page.deactivate(new_user.username)

    page.goto("/")
    if config.SSO:
        # Back through Keycloak, which still remembers them, to the refusal.
        expect(page).to_have_url(re.compile(r"/login/failed/$"))
    else:
        expect(page).to_have_url(re.compile(r"/login/\?next=/$"))
