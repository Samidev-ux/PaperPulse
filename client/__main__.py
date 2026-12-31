"""Console client. Run with:  python -m client"""

from client.api_client import ApiClient
from client.config import server_url
from client.menus.home_menu import HomeMenu


def main() -> None:
    try:
        HomeMenu(ApiClient(server_url())).run()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
