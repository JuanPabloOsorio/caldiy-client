import os
from typing import List
from ..models.schedules import (
    Schedule,
    ScheduleCreateInput,
    Schedule
)
from ..core.http_handler import HttpHandler
from caldiy_client.caldiy.core.exceptions import (
    ScheduleNotFoundError,
    ScheduleCouldNotBeCreatedError,
    ExceptionHandler
    )

class SchedulesResource:
    def __init__(self, http_handler: HttpHandler):
        self._http_handler = http_handler
        self.headers = {
            "cal-api-version": os.getenv("SCHEDULE_API_VERSION", "2024-06-11")
        }
    @ExceptionHandler.handle_exception(fallback_value="Schedule not found")  # type: ignore
    async def create(self, data: ScheduleCreateInput) -> Schedule:
        payload = data.model_dump(by_alias=True, mode="json", exclude_none=True)
        response = await self._http_handler.post(
            url=f"{self._http_handler.base_url}/schedules",
            json=payload,
            headers=self.headers
            )
        response = await response.json()
        if response.get('error'):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise ScheduleCouldNotBeCreatedError(error_status=error_status, message=response['error'].get('message', 'Schedule not found'))
        return Schedule(**response["data"])

    async def list_schedules(self) -> List[Schedule]:
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/schedules/",
            headers=self.headers
        )
        body = await response.json()
        return [Schedule(**item) for item in body["data"]]

    @ExceptionHandler.handle_exception(fallback_value="Schedule not found") # type: ignore
    async def get_by_id(self, schedule_id: int) -> Schedule:
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/schedules/{schedule_id}",
            headers=self.headers
        )
        response = await response.json()
        if response.get('error'):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise ScheduleNotFoundError(schedule_id=schedule_id, error_status=error_status, message=response['error'].get('message', 'Schedule not found'))
        return Schedule(**response["data"])
    
    
    @ExceptionHandler.handle_exception(fallback_value="Schedule not found") # type: ignore
    async def delete(self, schedule_id: int) -> None:
        result = await self._http_handler.delete(
            f"{self._http_handler.base_url}/schedules/{schedule_id}",
            headers=self.headers
        )
        success = await result.json()
        if success.get("error") or success.get("status") != "success":
            error_status = success["error"].get("details", {}).get("statusCode", "Unknown")
            raise ScheduleNotFoundError(schedule_id=schedule_id, error_status=error_status, message=success["error"].get("message", "Schedule not found"))
        return success["status"] == "success"
