from sqlalchemy import Column as C
from sqlalchemy import ForeignKey, MetaData, Table

from . import schema as t

M = MetaData()
t.users.to_metadata(M)


def owned(name, *extra):
    return Table(name, M, t.pk(), t.owner(), t.ts(), t.data(), *extra)


media = owned("local_media")
history = owned(
    "playback_events",
    C(
        "media_id",
        ForeignKey("local_media.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    ),
)
presets = owned("lab_presets")
tables = [media, history, presets]
