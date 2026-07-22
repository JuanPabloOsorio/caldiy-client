"""Event types resource helpers."""

import os
from typing import List
from ..models.event_types import (
    EventType,
    EventTypeCreateInput,
    EventTypeUpdateInput,
)
from ..core.http_handler import HttpHandler
from caldiy_client.caldiy.core.exceptions import (
    EventTypeBadRequestError,
    EventTypeNotFoundError,
    EventTypeCouldNotBeCreatedError,
    EventTypeCouldNotBeUpdatedError,
    EventTypeCouldNotBeDeletedError,
    ExceptionHandler,
)


class EventTypesResource:
    def __init__(self, http_handler: HttpHandler):
        self._http_handler = http_handler
        self.headers = {
            "cal-api-version": os.getenv("EVENT_TYPE_API_VERSION", "2024-06-14")
        }

    @ExceptionHandler.handle_exception(fallback_value="Event types could not be retrieved, internal error")  # type: ignore
    async def get_all_event_types(self) -> List[EventType]:
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/event-types",
            headers=self.headers
        )
        response = await response.json()
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise EventTypeNotFoundError(
                error_status=error_status,
                event_type_id="all",
                message=response["error"].get("message", "Event types could not be found")
            )
        event_types_data = response.get("data", [])
        if len(event_types_data) == 0:
            return []
        return [EventType(**et) for et in event_types_data]

    @ExceptionHandler.handle_exception(fallback_value="Event type could not be retrieved, internal error")  # type: ignore
    async def get_event_type_by_id(self, event_type_id: str) -> EventType:
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/event-types/{event_type_id}",
            headers=self.headers
        )
        response = await response.json()
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise EventTypeNotFoundError(
                error_status=error_status,
                event_type_id=event_type_id,
                message=response["error"].get("message", "Event type not found")
            )
        return EventType(**response.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Event type could not be created, internal error")  # type: ignore
    async def create(self, data: EventTypeCreateInput) -> EventType:
        payload = data.model_dump(by_alias=True, mode="json", exclude_none=True)
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/event-types",
            json=payload,
            headers=self.headers
        )
        response = await response.json()
        if response.get("error"):
            if response["error"].get("code", "") == "BadRequestException":
                error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
                errors = response["error"].get("details", {}).get("errors", [])
                raise EventTypeBadRequestError(
                    error_status=error_status,
                    errors=errors,
                    message=response["error"].get("message", "Bad Request Exception")
                )
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise EventTypeCouldNotBeCreatedError(
                error_status=error_status,
                message=response["error"].get("message", "Event type could not be created")
            )
        return EventType(**response.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Event type could not be updated, internal error")  # type: ignore
    async def update_event_type(self, event_type_id: str, data: EventTypeUpdateInput) -> EventType:
        payload = data.model_dump(by_alias=True, mode="json", exclude_unset=True)
        response = await self._http_handler.patch(
            f"{self._http_handler.base_url}/event-types/{event_type_id}",
            json=payload,
            headers=self.headers
        )
        response = await response.json()
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise EventTypeCouldNotBeUpdatedError(
                error_status=error_status,
                event_type_id=event_type_id,
                message=response["error"].get("message", "Event type could not be updated")
            )
        return EventType(**response.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Event type could not be deleted, internal error")  # type: ignore
    async def delete_event_type(self, event_type_id: str) -> bool:
        response = await self._http_handler.delete(
            f"{self._http_handler.base_url}/event-types/{event_type_id}",
            headers=self.headers
        )
        success = await response.json()
        if success.get("error") or success.get("status") != "success":
            error_status = success["error"].get("details", {}).get("statusCode", "Unknown") if success.get("error") else "Unknown"
            raise EventTypeCouldNotBeDeletedError(
                error_status=error_status,
                event_type_id=event_type_id,
                message=success.get("error", {}).get("message", "Event type could not be deleted") if isinstance(success.get("error"), dict) else "Event type could not be deleted"
            )
        return success["status"] == "success"
