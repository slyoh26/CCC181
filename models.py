
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(80))

    email: Mapped[str] = mapped_column(String(120))

    role: Mapped[str] = mapped_column(
        String(20),
        default="requester",
        server_default="requester",
    )

    requester_type: Mapped[str | None] = mapped_column(
        String(20)
    )

    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="user",
        passive_deletes="all",
    )

    __table_args__ = (
        UniqueConstraint(
            "email",
            name="uq_users_email",
        ),

        CheckConstraint(
            "btrim(name) <> ''",
            name="ck_users_name_not_blank",
        ),

        CheckConstraint(
            "email ~ '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]+$'",
            name="ck_users_email_format",
        ),

        CheckConstraint(
            "role IN ('requester', 'staff')",
            name="ck_users_role",
        ),

        CheckConstraint(
            """
            (
                role = 'requester'
                AND requester_type IS NOT NULL
                AND requester_type IN ('Student', 'Alumni')
            )
            OR
            (
                role = 'staff'
                AND requester_type IS NULL
            )
            """,
            name="ck_users_requester_type",
        ),
    )


class Service(db.Model):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(120))

    avg_minutes: Mapped[int] = mapped_column()

    active: Mapped[bool] = mapped_column(
        default=True,
        server_default=true(),
    )

    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="service",
        passive_deletes="all",
    )

    __table_args__ = (
        UniqueConstraint(
            "name",
            name="uq_services_name",
        ),

        CheckConstraint(
            "btrim(name) <> ''",
            name="ck_services_name_not_blank",
        ),

        CheckConstraint(
            "avg_minutes > 0",
            name="ck_services_avg_minutes",
        ),
    )


class Ticket(db.Model):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        index=True,
    )

    service_id: Mapped[int] = mapped_column(
        ForeignKey(
            "services.id",
            ondelete="RESTRICT",
        )
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="waiting",
        server_default="waiting",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    called_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    user: Mapped["User"] = relationship(
        back_populates="tickets"
    )

    service: Mapped["Service"] = relationship(
        back_populates="tickets"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'called', 'served', 'no-show', 'left')",
            name="ck_tickets_status",
        ),

        CheckConstraint(
            "called_at IS NULL OR called_at >= created_at",
            name="ck_tickets_called_after_created",
        ),

        CheckConstraint(
            """
            status NOT IN ('called', 'served')
            OR called_at IS NOT NULL
            """,
            name="ck_tickets_called_status_timestamp",
        ),

        Index(
            "uq_tickets_active_user_service",
            "user_id",
            "service_id",
            unique=True,
            postgresql_where=text(
                "status IN ('waiting', 'called')"
            ),
        ),

        # Week 6: Waiting queue index
        Index(
            "ix_tickets_waiting",
            "service_id",
            "created_at",
            postgresql_where=text("status = 'waiting'"),
        ),

        # Week 6: Date-based query index
        Index(
            "ix_tickets_created_at",
            "created_at",
        ),
    )
