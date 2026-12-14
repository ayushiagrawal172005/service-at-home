"""Maps the ProviderProfile class to its table."""

from sqlalchemy import Column, Date, Enum, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from backend.core.database import mapper_registry, timestamp_columns
from backend.modules.providers.domain import ProviderProfile, VerificationStatus
from backend.modules.users.domain import User

provider_profiles_table = Table(
    "provider_profiles",
    mapper_registry.metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", ForeignKey("users.id"), nullable=False, unique=True),
    Column("display_name", String(80), nullable=False),
    Column("title", String(80), nullable=False),
    Column("bio", String(1000), nullable=False),
    Column("years_experience", Integer, nullable=False),
    Column("city", String(60), nullable=False),
    Column(
        "status",
        Enum(
            VerificationStatus,
            native_enum=False,
            length=20,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        nullable=False,
        index=True,
    ),
    Column("verification_note", String(500), nullable=False),
    Column("verified_on", Date, nullable=True),
    *timestamp_columns(),
)

mapper_registry.map_imperatively(
    ProviderProfile, provider_profiles_table, properties={"user": relationship(User)}
)
