"""Runs the migrations on the connection handed over by Database.migrate()."""

from alembic import context

context.configure(connection=context.config.attributes["connection"])
with context.begin_transaction():
    context.run_migrations()
