"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-18

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 확장 (CITEXT, pg_trgm)
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("email_verified_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("idx_users_email", "users", ["email"])

    op.create_table(
        "user_profiles",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("display_name", sa.String(80)),
        sa.Column("breakfast_time", sa.Time(), nullable=False, server_default="07:00"),
        sa.Column("lunch_time", sa.Time(), nullable=False, server_default="12:30"),
        sa.Column("dinner_time", sa.Time(), nullable=False, server_default="19:00"),
        sa.Column("bedtime", sa.Time(), nullable=False, server_default="23:30"),
        sa.Column(
            "stomach_sensitivity", sa.String(20), nullable=False, server_default="normal"
        ),
        sa.Column("timezone", sa.String(40), nullable=False, server_default="Asia/Seoul"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("jti", sa.String(80), nullable=False),
        sa.Column("refresh_token_hash", sa.Text(), nullable=False),
        sa.Column("user_agent", sa.Text()),
        sa.Column("ip_inet", postgresql.INET()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("jti"),
    )
    op.create_index(
        "idx_auth_sessions_user",
        "auth_sessions",
        ["user_id"],
        postgresql_where=sa.text("revoked_at IS NULL"),
    )

    op.create_table(
        "ingredients",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("name_ko", sa.String(80), nullable=False),
        sa.Column("name_en", sa.String(120), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("default_slot", sa.String(30), nullable=False),
        sa.Column("fat_soluble", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("notes", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("idx_ingredients_category", "ingredients", ["category"])
    op.execute(
        "CREATE INDEX idx_ingredients_name_ko_trgm "
        "ON ingredients USING gin (name_ko gin_trgm_ops)"
    )

    op.create_table(
        "ingredient_aliases",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("ingredient_id", sa.BigInteger(), nullable=False),
        sa.Column("alias", sa.String(80), nullable=False),
        sa.ForeignKeyConstraint(
            ["ingredient_id"], ["ingredients.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ingredient_id", "alias", name="uq_alias"),
    )
    op.execute(
        "CREATE INDEX idx_ingredient_aliases_trgm "
        "ON ingredient_aliases USING gin (alias gin_trgm_ops)"
    )

    op.create_table(
        "ingredient_interactions",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("external_id", sa.String(20), nullable=False),
        sa.Column("ingredient_a_id", sa.BigInteger(), nullable=False),
        sa.Column("ingredient_b_id", sa.BigInteger()),
        sa.Column("type", sa.String(30), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("hours_apart", sa.Integer()),
        sa.Column("advice_ko", sa.Text(), nullable=False),
        sa.Column("source", sa.String(200), nullable=False),
        sa.Column("confidence", sa.String(2), nullable=False, server_default="B"),
        sa.Column("applies_to_extra", postgresql.JSONB()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["ingredient_a_id"], ["ingredients.id"]),
        sa.ForeignKeyConstraint(["ingredient_b_id"], ["ingredients.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )
    op.create_index("idx_interactions_a", "ingredient_interactions", ["ingredient_a_id"])
    op.create_index("idx_interactions_b", "ingredient_interactions", ["ingredient_b_id"])
    op.create_index("idx_interactions_severity", "ingredient_interactions", ["severity"])

    op.create_table(
        "products",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("brand", sa.String(80), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("manufacturer", sa.String(120)),
        sa.Column("image_url", sa.Text()),
        sa.Column("search_text", sa.String(250), nullable=False),
        sa.Column(
            "default_doses_per_day",
            sa.SmallInteger(),
            nullable=False,
            server_default="1",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("brand", "name", name="uq_product_brand_name"),
    )
    op.execute(
        "CREATE INDEX idx_products_search_trgm "
        "ON products USING gin (search_text gin_trgm_ops)"
    )

    op.create_table(
        "product_ingredients",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("product_id", sa.BigInteger(), nullable=False),
        sa.Column("ingredient_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2)),
        sa.Column("unit", sa.String(20)),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "product_id", "ingredient_id", name="uq_product_ingredient"
        ),
    )

    op.create_table(
        "user_supplements",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("product_id", sa.BigInteger()),
        sa.Column("custom_name", sa.String(120)),
        sa.Column("doses_per_day", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("preferred_timing", sa.String(20)),
        sa.Column("notes", sa.Text()),
        sa.Column("archived", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_user_supplements_user",
        "user_supplements",
        ["user_id"],
        postgresql_where=sa.text("archived = false"),
    )

    op.create_table(
        "user_supplement_ingredients",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("user_supplement_id", sa.BigInteger(), nullable=False),
        sa.Column("ingredient_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2)),
        sa.Column("unit", sa.String(20)),
        sa.ForeignKeyConstraint(
            ["user_supplement_id"], ["user_supplements.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_supplement_id", "ingredient_id", name="uq_user_supp_ingredient"
        ),
    )

    op.create_table(
        "schedule_runs",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "generated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("algorithm_version", sa.String(20), nullable=False),
        sa.Column("inputs_snapshot", postgresql.JSONB(), nullable=False),
        sa.Column(
            "conflicts_count", sa.SmallInteger(), nullable=False, server_default="0"
        ),
        sa.Column(
            "warnings_count", sa.SmallInteger(), nullable=False, server_default="0"
        ),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default="true"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_schedule_runs_current",
        "schedule_runs",
        ["user_id"],
        postgresql_where=sa.text("is_current = true"),
    )

    op.create_table(
        "schedule_slot_items",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("schedule_run_id", sa.BigInteger(), nullable=False),
        sa.Column("slot_key", sa.String(30), nullable=False),
        sa.Column("slot_order", sa.SmallInteger(), nullable=False),
        sa.Column("user_supplement_id", sa.BigInteger(), nullable=False),
        sa.Column("dose_sequence", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("warnings", postgresql.JSONB()),
        sa.Column("taken_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["schedule_run_id"], ["schedule_runs.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_supplement_id"], ["user_supplements.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_schedule_items_run", "schedule_slot_items", ["schedule_run_id"]
    )


def downgrade() -> None:
    op.drop_index("idx_schedule_items_run", table_name="schedule_slot_items")
    op.drop_table("schedule_slot_items")
    op.drop_index("idx_schedule_runs_current", table_name="schedule_runs")
    op.drop_table("schedule_runs")
    op.drop_table("user_supplement_ingredients")
    op.drop_index("idx_user_supplements_user", table_name="user_supplements")
    op.drop_table("user_supplements")
    op.drop_table("product_ingredients")
    op.execute("DROP INDEX IF EXISTS idx_products_search_trgm")
    op.drop_table("products")
    op.drop_index("idx_interactions_severity", table_name="ingredient_interactions")
    op.drop_index("idx_interactions_b", table_name="ingredient_interactions")
    op.drop_index("idx_interactions_a", table_name="ingredient_interactions")
    op.drop_table("ingredient_interactions")
    op.execute("DROP INDEX IF EXISTS idx_ingredient_aliases_trgm")
    op.drop_table("ingredient_aliases")
    op.execute("DROP INDEX IF EXISTS idx_ingredients_name_ko_trgm")
    op.drop_index("idx_ingredients_category", table_name="ingredients")
    op.drop_table("ingredients")
    op.drop_index("idx_auth_sessions_user", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("user_profiles")
    op.drop_index("idx_users_email", table_name="users")
    op.drop_table("users")
