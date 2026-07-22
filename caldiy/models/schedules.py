from datetime import datetime, time
from typing import List, Literal, Optional, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    AliasChoices,
    Field,
    field_serializer,
    field_validator
)


def _minutes_to_time(value: int) -> time:
    if not 0 <= value < 24 * 60:
        raise ValueError("time value must be between 0 and 1439 minutes")
    return time(hour=value // 60, minute=value % 60)

def parse_minutes_to_time(value: object) -> time:
    if isinstance(value, int):
        return _minutes_to_time(value)
    if isinstance(value, str) and value.isdigit():
        return _minutes_to_time(int(value))
    return value  # type: ignore[return-value]

def parse_to_time(value: object) -> time:
    if isinstance(value, time):
        return value

    if isinstance(value, int):
        return _minutes_to_time(value)

    if isinstance(value, str):
        if value.isdigit():
            return _minutes_to_time(int(value))
        try:
            return datetime.strptime(value, "%H:%M").time()
        except ValueError:
            pass

    raise TypeError("time value must be an int, HH:MM string, datatime or time")


def serialize_time(value: time) -> str:
    return value.strftime("%H:%M")


class WorkingHours(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    days: List[Union[int, Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]]] = Field(
        ...,
        description="Day numbers where 0=Sunday, 1=Monday, ..., 6=Saturday. or day names as strings.",
    )
    start_time: time = Field(
        ...,
        alias="startTime",
        description="Start time as hours in a 24 hours format as 08:00).",
    )
    end_time: time = Field(
        ...,
        alias="endTime",
        description="End time as hours in a 24 hours format as 17:00).",
    )

    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def _parse_minutes_to_time(cls, value: object) -> time:
        return parse_minutes_to_time(value)

    @field_serializer("start_time", "end_time", when_used="json")
    def _serialize_time(self, value: time) -> str:
        return serialize_time(value)

class AvailabilitySlot(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    start: Union[datetime, time, str] = Field(
        ...,
        alias="startTime",
        description="Start of the availability slot as an ISO 8601 datetime, or as an HH:MM time for weekly slots.",
    )
    end: Union[datetime, time, str] = Field(
        ...,
        alias="endTime",
        description="End of the availability slot as an ISO 8601 datetime, or as an HH:MM time for weekly slots.",
    )
    
    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_string_to_time(cls, value: object) -> time:
        if isinstance(value, str) and len(value) <= 5 and value[2] == ":":
            return parse_to_time(value)
        elif isinstance(value, str) and len(value) > 5:
            try:
                return datetime.fromisoformat(value).time()
            except ValueError:
                raise ValueError(f"Invalid ISO 8601 datetime string: {value}")
        return value # type: ignore


class OverrideDateSlot(BaseModel):
    """
    Represents a date-specific override for a schedule, allowing for custom availability on specific dates.
    """
    
    model_config = ConfigDict(populate_by_name=True)
    date: datetime = Field(
        ...,
        description="The specific date for the override in YYYY-MM-DD format.",
    )
    start: time = Field(
        ...,
        alias="startTime",
        description="Start of the availability slot as an HH:MM time.",
    )
    end: time = Field(
        ...,
        alias="endTime",
        description="End of the availability slot as an HH:MM time.",
    )
    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_minutes_to_time(cls, value: object) -> time:
        return parse_minutes_to_time(value)
    
    @field_serializer("start", "end", when_used="json")
    def _serialize_time(self, value: time) -> str:
        return serialize_time(value)




class ScheduleEntry(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int = Field(..., description="Unique identifier of the schedule entry.")
    user_id: Optional[int] = Field(
        None,
        validation_alias=AliasChoices("userId", "ownerId"),
        serialization_alias="userId",
        description="The user ID this entry belongs to."
    )
    event_type_id: Optional[int] = Field(
        None,
        alias="eventTypeId",
        description="The event type ID this entry is associated with.",
    )
    days: List[int] = Field(
        ...,
        description="Day numbers where 0=Sunday, 1=Monday, ..., 6=Saturday.",
    )
    start_time: datetime = Field(
        ...,
        alias="startTime",
        description="Start time as an ISO 8601 datetime (e.g., '1970-01-01T08:00:00.000Z'). The date portion is typically epoch-based.",
    )
    end_time: datetime = Field(
        ...,
        alias="endTime",
        description="End time as an ISO 8601 datetime (e.g., '1970-01-01T17:00:00.000Z'). The date portion is typically epoch-based.",
    )
    date: Optional[datetime] = Field(
        None,
        description="If set, this entry is a date-specific override in YYYY-MM-DD format.",
    )
    schedule_id: int = Field(
        ...,
        alias="scheduleId",
        description="The parent schedule ID this entry belongs to.",
    )


class ScheduleCreateInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(
        ...,
        description="A human-readable label for the schedule (e.g., 'Catch up hours').",
    )
    time_zone: str = Field(
        ...,
        alias="timeZone",
        description="The IANA time zone identifier (e.g., 'America/Bogota').",
    )
    availability: List[WorkingHours] = Field(
        ...,
        description="The weekly working hour definitions.",
    )
    overrides: Optional[List[OverrideDateSlot]] = Field(
        None,
        description="Date-specific overrides that modify the default schedule.",
    )
    is_default: Optional[bool] = Field(
        None,
        alias="isDefault",
        description="Whether this is the user's default schedule.",
    )


class Schedule(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int = Field(..., description="Unique identifier of the schedule.")
    owner_id: int = Field(
        ...,
        alias="ownerId",
        description="The user ID who owns this schedule.",
    )
    name: str = Field(..., description="Human-readable label for the schedule.")
    availability: List[WorkingHours] = Field(
        ...,
        description=(
            "7-element array (one per weekday, Sunday=0). "
            "Each element is a list of available time slots for that day."
        ),
    )
    time_zone: str = Field(
        ...,
        alias="timeZone",
        description="The IANA time zone identifier (e.g., 'America/Bogota').",
    )
    overrides: Optional[List[OverrideDateSlot]] = Field(
        None,
        description="Date-specific overrides that modify the default schedule.",
    )
    is_default: bool = Field(
        ...,
        alias="isDefault",
        description="Whether this is the user's default schedule.",
    )

