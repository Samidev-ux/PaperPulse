"""Home menu: login, sign up, exit."""

from client import console
from client.api_client import ApiClient, UserSession
from client.menus.admin_menu import AdminMenu
from client.menus.base import Menu, MenuOption, MenuResult, stay
from client.menus.user_menu import UserMenu
from server.domain.enums import Role
from server.domain.user_rules import (
    PASSWORD_RULE,
    USERNAME_RULE,
    is_strong_password,
    is_valid_username,
)

EMAIL_SEPARATOR = "@"


class HomeMenu:
    def __init__(self, api: ApiClient) -> None:
        self._api = api

    def run(self) -> None:
        Menu(
            "Welcome to PaperPulse. Please choose an option.",
            [
                MenuOption("Login", stay(self._login)),
                MenuOption("Sign up", stay(self._sign_up)),
                MenuOption("Exit", lambda: MenuResult.CLOSE),
            ],
        ).run()
        console.show_message("Goodbye.")

    def _login(self) -> None:
        email = console.ask("Email")
        password = console.ask_password()
        session = self._api.login(email, password)
        self._open_role_menu(session)
        self._api.logout()

    def _open_role_menu(self, session: UserSession) -> None:
        if session.role == Role.ADMIN:
            AdminMenu(self._api, session.username).run()
        else:
            UserMenu(self._api, session.username).run()

    def _sign_up(self) -> None:
        username = console.ask("Username")
        if not is_valid_username(username):
            console.show_error(USERNAME_RULE)
            return
        email = console.ask("Email")
        if EMAIL_SEPARATOR not in email:
            console.show_error("Please enter a valid email address.")
            return
        password = console.ask_password()
        if not is_strong_password(password):
            console.show_error(PASSWORD_RULE)
            return
        if console.ask_password("Confirm password") != password:
            console.show_error("Passwords do not match.")
            return

        self._api.register(username, email, password)
        console.show_message("Registration successful. You can log in now.")
