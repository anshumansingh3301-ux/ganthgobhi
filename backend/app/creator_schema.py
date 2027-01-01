"""Revision 0003. A profile represents one creator and a single channel."""

from sqlalchemy import Column, ForeignKey, MetaData, String, Table, UniqueConstraint

from . import schema as t

M = MetaData()
t.users.to_metadata(M)
profiles = Table("studio_profiles", M, t.pk(), t.owner(), t.ts(), t.data())


def child(name, *cols, batch=False):
    return Table(
        "studio_" + name,
        M,
        t.pk(),
        t.ts(),
        Column(
            "pid",
            ForeignKey(profiles.c.id, ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        *(
            [
                Column(
                    "batch",
                    ForeignKey("studio_batches.id", ondelete="CASCADE"),
                    index=True,
                    nullable=False,
                ),
                Column("item", String(150), index=True, nullable=False),
                Column("start", String(10), index=True),
                Column("end", String(10), index=True),
            ]
            if batch
            else []
        ),
        t.data(),
        *cols,
    )


connections = child("connections", UniqueConstraint("pid"))
channels = child("channels", UniqueConstraint("pid"))
batches = child(
    "batches", Column("digest", String(64)), UniqueConstraint("pid", "digest")
)
facts = {
    k: child(k, batch=True)
    for k in [
        "content",
        "categories",
        "daily",
        "snapshots",
        "retention",
        "traffic",
        "totals",
    ]
}
records = {
    k: child(k) for k in ["experiments", "variants", "ideas", "reports", "annotations"]
}
calendar = child(
    "calendar",
    Column("idea", ForeignKey("studio_ideas.id", ondelete="CASCADE"), index=True),
    Column("day", String(10), index=True),
)
tables = [a for a in M.sorted_tables if a.name.startswith("studio_")]
