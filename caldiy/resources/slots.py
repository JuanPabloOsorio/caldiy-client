"""Slots resource helpers."""

import os
from typing import Dict, List

from ..models.slots import (
    Slot,
    SlotReserveInput,
    ReservedSlot,
)
from ..core.http_handler import HttpHandler
from caldiy_client.caldiy.core.exceptions import (
    SlotCouldNotBeReservedError,
    ReservedSlotNotFoundError,
    ReservedSlotCouldNotBeUpdatedError,
    ReservedSlotCouldNotBeDeletedError,
    ExceptionHandler,
)


class SlotsResource:
    def __init__(self, http_handler: HttpHandler):
        self._http_handler = http_handler
        self.headers = {
            "cal-api-version": os.getenv("SLOTS_API_VERSION", "2024-09-04")
        }

    @ExceptionHandler.handle_exception(fallback_value="Available slots could not be retrieved, internal error")  # type: ignore
    async def get_available_slots(
        self,
        query: Slot,
    ) -> Dict[str, List[Slot]]:
        params = query.model_dump(by_alias=True, mode="json", exclude_none=True)
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/slots?{query_string}",
            headers=self.headers
        )
        response_data = await response.json()
        if response_data.get("error"):
            error_status = response_data["error"].get("details", {}).get("statusCode", "Unknown")
            raise SlotCouldNotBeReservedError(
                error_status=error_status,
                message=response_data["error"].get("message", "Available slots could not be retrieved")
            )
        slots_data = response_data.get("data", {})
        if not slots_data:
            return {}
        return {
            date: [Slot(**slot) if isinstance(slot, dict) else Slot(start=slot) for slot in slots] # type: ignore
            for date, slots in slots_data.items()
        }

    @ExceptionHandler.handle_exception(fallback_value="Slot could not be reserved, internal error")  # type: ignore
    async def reserve_slot(self, data: SlotReserveInput) -> ReservedSlot:
        payload = data.model_dump(by_alias=True, mode="json", exclude_none=True)
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/slots/reservations",
            json=payload,
            headers=self.headers
        )
        response_data = await response.json()
        if response_data.get("error"):
            error_status = response_data["error"].get("details", {}).get("statusCode", "Unknown")
            raise SlotCouldNotBeReservedError(
                error_status=error_status,
                message=response_data["error"].get("message", "Slot could not be reserved")
            )
        return ReservedSlot(**response_data.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Reserved slot could not be retrieved, internal error")  # type: ignore
    async def get_reserved_slot(self, uid: str) -> ReservedSlot:
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/slots/reservations/{uid}",
            headers=self.headers
        )
        response_data = await response.json()
        if response_data.get("error"):
            error_status = response_data["error"].get("details", {}).get("statusCode", "Unknown")
            raise ReservedSlotNotFoundError(
                error_status=error_status,
                reservation_uid=uid,
                message=response_data["error"].get("message", "Reserved slot not found")
            )
        if response_data.get("data") is None:
            raise ReservedSlotNotFoundError(
                error_status="Not Found",
                reservation_uid=uid,
                message="Reserved slot not found"
            )
        return ReservedSlot(**response_data.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Reserved slot could not be updated, internal error")  # type: ignore
    async def update_reserved_slot(self, uid: str, data: SlotReserveInput) -> ReservedSlot:
        existing = await self.get_reserved_slot(uid)

        if existing.slotStart == data.slotStart:
            await self.delete_reserved_slot(uid)
            return await self.reserve_slot(data)

        payload = data.model_dump(by_alias=True, mode="json", exclude_none=True)
        response = await self._http_handler.patch(
            f"{self._http_handler.base_url}/slots/reservations/{uid}",
            json=payload,
            headers=self.headers
        )
        response_data = await response.json()
        if response_data.get("error"):
            error_status = response_data["error"].get("details", {}).get("statusCode", "Unknown")
            raise ReservedSlotCouldNotBeUpdatedError(
                error_status=error_status,
                reservation_uid=uid,
                message=response_data["error"].get("message", "Reserved slot could not be updated")
            )
        return ReservedSlot(**response_data.get("data", {}))

    @ExceptionHandler.handle_exception(fallback_value="Reserved slot could not be deleted, internal error")  # type: ignore
    async def delete_reserved_slot(self, uid: str) -> str:
        response = await self._http_handler.delete(
            f"{self._http_handler.base_url}/slots/reservations/{uid}",
            headers=self.headers
        )
        response_data = await response.json()
        if response_data.get("error"):
            error_status = response_data.get("error", {}).get("details", {}).get("statusCode", "Unknown") if isinstance(response_data.get("error"), dict) else "Unknown"
            raise ReservedSlotCouldNotBeDeletedError(
                error_status=error_status,
                reservation_uid=uid,
                message=response_data.get("error", {}).get("message", "Reserved slot could not be deleted") if isinstance(response_data.get("error"), dict) else "Reserved slot could not be deleted"
            )
        try:
            await self.get_reserved_slot(uid)
        except ReservedSlotNotFoundError:
            return "Reserved slot successfully deleted"
        raise ReservedSlotNotFoundError(
            error_status="Conflict",
            reservation_uid=uid,
            message="Reserved slot was not deleted"
        )