"""Application database migration entry point."""

from src.data.seed import seed_database
from src.auth import seed_demo_users


if __name__ == "__main__":
    seed_database()
    seed_demo_users()
    print("MacroOps database migration completed.")
