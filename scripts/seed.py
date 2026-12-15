
"""Create demo organisations, users and documents. Safe to run again."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

from app import repo
from app.config import load_settings
from app.domain import User
from app.ingest import ingest_document, parse_front_matter
from app.security import hash_password
from app.services import Services, build_services

DOCS = Path(__file__).resolve().parent.parent / "data" / "docs"
DEV_PASSWORD = "Demo-pass-123"

TENANTS = {
    "acme": "Acme Technologies (fictional)",
    "globex": "Globex (fictional)",
}

USERS = [
    User("u-asha", "acme", "asha@acme.example", "employee", frozenset({"engineering"})),
    User("u-farid", "acme", "farid@acme.example", "employee", frozenset({"finance"})),
    User("u-sunita", "acme", "sunita@acme.example", "support", frozenset({"it"})),
    User("u-admin", "acme", "admin@acme.example", "admin"),
    User("u-gita", "globex", "gita@globex.example", "employee"),
]


def seed(services: Services, password: str) -> dict[str, int]:
    added = {"users": 0, "documents": 0}
    password_hash = hash_password(password)

    with services.db.session(write=True) as conn:
        # Add only tenants that do not already exist.
        for tenant_id, name in TENANTS.items():
            existing = conn.execute(
                "SELECT 1 FROM tenants WHERE id = ?",
                (tenant_id,),
            ).fetchone()

            if not existing:
                repo.add_tenant(conn, tenant_id, name)

        # Add only users that do not already exist.
        for user in USERS:
            if repo.get_user(conn, user.id) is None:
                repo.add_user(conn, user, password_hash)
                added["users"] += 1

    # Ingest documents after the user/tenant transaction.
    for path in sorted(DOCS.glob("*/*.md")):
        meta, body = parse_front_matter(
            path.read_text(encoding="utf-8")
        )

        result = ingest_document(
            services.db,
            services.embedder,
            path.parent.name,
            "seed",
            path.stem,
            meta["title"],
            meta["department"],
            body,
            services.clock(),
        )

        if result != "unchanged":
            added["documents"] += 1

    return added


def main() -> None:
    load_dotenv()
    settings = load_settings()

    password = os.environ.get("DEMO_PASSWORD", "")

    if not password:
        if settings.is_prod:
            password = secrets.token_urlsafe(24)
            print(
                "DEMO_PASSWORD is not set: "
                "demo users get a random password."
            )
        else:
            password = DEV_PASSWORD

    elif len(password) < 12:
        raise SystemExit(
            "DEMO_PASSWORD needs at least 12 characters."
        )

    added = seed(build_services(settings), password)

    print(
        f"Added {added['users']} users "
        f"and saved {added['documents']} documents."
    )


if __name__ == "__main__":
    main()
