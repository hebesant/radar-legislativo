"""Delimita a introspecção do Alembic às tabelas administradas por dados."""

from radar_data.schema import metadata

VERSION_TABLE = "radar_alembic_version"


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name is None
    if type_ == "table":
        return name in metadata.tables
    return True
