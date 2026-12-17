import typing

import flask
from pydantic import BaseModel, Field

from .utils.responses import PaginatedSequence, PaginationQueryModel
from ..utils import Resource
from .authentication import multi_auth
from ...logic.object_log import get_object_log_entries_by_user
from .utils.openapi import method
from .utils.validation import UTCDatetime
from ...models import object_log


class ObjectLogEntryModel(BaseModel):
    log_entry_id: int = Field(description="the ID of the object log entry", examples=[1])
    type: str = Field(description="the type of the object log entry", examples=["CREATE_OBJECT"])
    object_id: int = Field(description="the ID of the object the log entry belongs to", examples=[1])
    user_id: int = Field(description="the ID of the user who caused the object log entry", examples=[1])
    data: dict[str, typing.Any] = Field(description="the data of the log entry", examples=[{}])
    utc_datetime: UTCDatetime = Field(description="the ISO-formatted datetime in UTC when the object log entry was created", examples=["2026-01-02T03:04:05.687910Z"])
    is_imported: bool = Field(description="whether the object log entry was imported", examples=[False])

    @classmethod
    def from_object_log_entry(cls, log_entry: object_log.ObjectLogEntry) -> typing.Self:
        return cls.model_construct(
            log_entry_id=log_entry.id,
            type=log_entry.type.name,
            object_id=log_entry.object_id,
            user_id=log_entry.user_id,
            data={key: value for key, value in log_entry.data.items() if key not in ['object', 'sample', 'measurement']},
            utc_datetime=log_entry.utc_datetime,
            is_imported=log_entry.is_imported
        )


class ObjectLogEntries(Resource):
    @multi_auth.login_required
    @method()
    def get(self, query: PaginationQueryModel) -> PaginatedSequence[ObjectLogEntryModel]:
        """
        List all object log entries.
        """
        log_entries = get_object_log_entries_by_user(flask.g.user.id, after_id=query.previous_id, limit=query.limit)
        return PaginatedSequence(
            items=[
                ObjectLogEntryModel.from_object_log_entry(log_entry)
                for log_entry in log_entries
            ],
            query=query,
            id_getter=lambda log_entry: log_entry.log_entry_id,
        )
