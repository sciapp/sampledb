import typing
from http import HTTPStatus

from pydantic import BaseModel, Field

from .authentication import multi_auth
from .utils.validation import LanguageCode
from ..utils import Resource
from ...logic.action_types import get_action_types, get_action_type
from ...logic import errors, action_types
from .utils.responses import ErrorDetailsModel, PaginatedSequence, PaginationQueryModel
from .utils.openapi import method


class ActionTypeModel(BaseModel):
    type_id: int = Field(description="the ID of the action type", examples=[1])
    name: dict[LanguageCode, str] = Field(description="the name of the action type", examples=["Sample Creation"])
    object_name: dict[LanguageCode, str] = Field(description="the name for objects created with actions of the action type", examples=["Sample"])
    admin_only: bool = Field(description="whether the action type may only be used by administrators", examples=[False])

    @classmethod
    def from_action_type(cls, action_type: action_types.ActionType) -> typing.Self:
        return cls.model_construct(
            type_id=action_type.id,
            name=action_type.name,
            object_name=action_type.object_name,
            admin_only=action_type.admin_only
        )


class ActionTypeNotFoundModel(ErrorDetailsModel):
    STATUS: typing.ClassVar[int] = HTTPStatus.NOT_FOUND
    TITLE: typing.ClassVar[str] = "The action type does not exist."


class ActionType(Resource):
    class PathModel(BaseModel):
        type_id: int = Field(description="the ID of an existing action type", examples=[1])

    @multi_auth.login_required
    @method()
    def get(self, path: PathModel) -> ActionTypeModel | ActionTypeNotFoundModel:
        """
        Get an action type.
        """
        try:
            action_type = get_action_type(
                action_type_id=path.type_id
            )
        except errors.ActionTypeDoesNotExistError:
            return ActionTypeNotFoundModel(
                detail=f"Action type #{path.type_id} does not exist."
            )
        return ActionTypeModel.from_action_type(action_type)


class ActionTypesPaginationQueryModel(PaginationQueryModel):
    MINIMUM_INDEX: typing.ClassVar[int] = action_types.ActionType.SAMPLE_CREATION


class ActionTypes(Resource):
    @multi_auth.login_required
    @method()
    def get(self, query: ActionTypesPaginationQueryModel) -> PaginatedSequence[ActionTypeModel]:
        """
        List all action types.
        """
        action_types = get_action_types()
        return PaginatedSequence.apply_pagination(
            items=[
                ActionTypeModel.from_action_type(action_type)
                for action_type in action_types
            ],
            query=query,
            id_getter=lambda action_type: action_type.type_id,
        )
