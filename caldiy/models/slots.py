from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Slot(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    start: datetime = Field(
        ...,
        description="The start time of the available slot in ISO 8601 format."
    )
    end: Optional[datetime] = Field(
        None,
        description="The end time of the slot. Only present when format=range."
    )
    event_type_id: Optional[int] = Field(
        None,
        serialization_alias="eventTypeId",
        description="The ID of the event type for which available slots should be checked."
    )
    event_type_slug: Optional[str] = Field(
        None,
        serialization_alias="eventTypeSlug",
        description="The slug of the event type for which available slots should be checked."
    )
    username: Optional[str] = Field(
        None,
        description="The username of the user who owns event type with eventTypeSlug."
    )
    team_slug: Optional[str] = Field(
        None,
        serialization_alias="teamSlug",
        description="The slug of the team who owns event type with eventTypeSlug."
    )
    organization_slug: Optional[str] = Field(
        None,
        serialization_alias="organizationSlug",
        description="The slug of the organization to which user or team belongs."
    )
    usernames: Optional[str] = Field(
        None,
        description="Comma-separated usernames for dynamic event availability checks."
    )
    time_zone: Optional[str] = Field(
        None,
        serialization_alias="timeZone",
        description="Time zone in which the available slots should be returned. Defaults to UTC."
    )
    duration: Optional[int] = Field(
        None,
        description="Desired slot duration in minutes. For multi-duration or dynamic event types."
    )
    slot_format: Optional[str] = Field(
        None,
        serialization_alias="format",
        description="Format of slot times. Use 'range' to get start and end times."
    )
    booking_uid_to_reschedule: Optional[str] = Field(
        None,
        serialization_alias="bookingUidToReschedule",
        description="The unique identifier of the booking being rescheduled."
    )

    @model_validator(mode='after')
    def _validate_query_params(self) -> "Slot":
        is_query = any([
            self.event_type_id is not None,
            self.username is not None,
            self.event_type_slug is not None,
            self.team_slug is not None,
            self.organization_slug is not None,
            self.usernames is not None,
        ])
        if is_query:
            if self.event_type_id is None and (self.username is None or self.event_type_slug is None):
                raise ValueError(
                    "When event_type_id is not provided, both username and event_type_slug are required"
                )
            if self.end is None:
                raise ValueError("end is required when querying available slots")
        return self


class SlotReserveInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    eventTypeId: int = Field(
        ...,
        description="The ID of the event type for which slot should be reserved."
    )
    slotStart: datetime = Field(
        ...,
        description="ISO 8601 datestring in UTC timezone representing available slot."
    )
    slotDuration: Optional[int] = Field(
        None,
        description="Slot duration in minutes. Defaults to event type length. Specify for variable-length event types."
    )
    reservationDuration: Optional[int] = Field(
        None,
        description="For how many minutes the slot should be reserved. Defaults to 5 minutes for authenticated requests."
    )


class ReservedSlot(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    eventTypeId: int = Field(
        ...,
        description="The ID of the event type for which slot was reserved."
    )
    slotStart: datetime = Field(
        ...,
        description="ISO 8601 datestring in UTC timezone representing available slot."
    )
    slotEnd: datetime = Field(
        ...,
        description="ISO 8601 datestring in UTC timezone representing slot end."
    )
    slotDuration: Optional[int] = Field(
        None,
        description="By default slot duration is equal to event type length."
    )
    reservationUid: str = Field(
        ...,
        description="The unique identifier of the reservation."
    )
    reservationDuration: Optional[int] = Field(
        None,
        description="For how many minutes the slot is reserved."
    )
    reservationUntil: datetime = Field(
        ...,
        description="ISO 8601 datestring in UTC timezone representing time until which the slot is reserved."
    )