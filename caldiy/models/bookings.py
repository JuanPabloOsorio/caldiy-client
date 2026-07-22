from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field


class Attendee(BaseModel):
    """Schema representing an individual participant in a booking."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(
        ...,
        description="The full name of the attendee (e.g., 'John Doe')."
    )
    email: EmailStr = Field(
        ...,
        description="The primary email address of the attendee."
    )
    time_zone: str = Field(
        ...,
        alias="timeZone",
        description="The IANA time zone identifier of the attendee (e.g., 'America/Bogota', 'America/New_York')."
    )
    phone_number: Optional[str] = Field(
        None,
        alias="phoneNumber",
        description="The E.164 formatted phone number of the attendee (e.g., '+1234567890'). Essential if SMS reminders are enabled."
    )
    language: Literal[
        "ar", "ca", "de", "es", "eu", "he", "id", "ja", "lv", "pl", "ro", "sr", "th", "vi", "az", "cs", "el", "es-419", "fi", "hr", "it", "km", "nl", "pt", "ru", "sv", "tr", "zh-CN", "bg", "da", "en", "et", "fr", "hu", "iw", "ko", "no", "pt-BR", "sk", "ta", "uk", "zh-TW", "bn"
    ] = Field(
        "es",
        description="The ISO 639-1 language code preferred by the attendee for notification dispatches."
    )


class BookingLocation(BaseModel):
    """Schema representing the location details of a booking."""

    model_config = ConfigDict(populate_by_name=True)

    type: Literal[
        "address",
        "attendeeAddress",
        "attendeeDefined",
        "attendeePhone",
        "integration"
    ] = Field(
        ...,
        description="The type of location (e.g., 'physical', 'virtual')."
    )
    address: Optional[str] = Field(
        None,
        validation_alias=AliasChoices(
            "address", "attendeeAddress", "location"),
        description="The physical address for in-person meetings."
    )
    phone: Optional[str] = Field(
        None,
        description="The phone number for telephonic meetings."
    )
    integration: Optional[
        Literal[
            "cal-video", "whatsapp-video", "google-meet", "zoom", "discord-video", "whereby-video", "webex-video", "telegram-video", "tandem", "sylaps-video", "skype-video", "sirius-video", "signal-video", "shimmer-video", "salesroom-video",
            "roam-video", "riverside-video", "ping-video", "office365-video", "mirotalk-video", "jitsi", "jelly-video", "jelly-conferencing", "huddle", "facetime-video", "element-call-video", "eightxeight-video", "demodesk-video", "campfire-video"
        ]
    ] = Field(
        None,
        description="The name of the integration platform for virtual meetings (e.g., 'Zoom', 'Google Meet', 'Teams')."
    )
    meeting_url: Optional[str] = Field(
        None,
        alias="meetingUrl",
        description="The URL for virtual meetings (e.g., Zoom, Google Meet)."
    )



class BookingRouting(BaseModel):
    team_member_ids: List[int] = Field(
        ...,
        alias="teamMemberIds",
        description="Array of team member IDs that were routed to handle this booking."
    )
    queued_response_id: Optional[str] = Field(
        None,
        alias="queuedResponseId",
        description="The ID of the queued form response. Only present if the form response was queued."
    )
    response_id: Optional[int] = Field(
        None,
        alias="responseId",
        description="The ID of the routing form response."
    )
    team_member_email: Optional[str] = Field(
        None,
        alias="teamMemberEmail",
        description="The email of the team member assigned to handle this booking."
    )
    skip_contact_owner: Optional[bool] = Field(
        None,
        alias="skipContactOwner",
        description="Whether to skip contact owner assignment from CRM integration."
    )
    crm_app_slug: Optional[str] = Field(
        None,
        alias="crmAppSlug",
        description="The CRM application slug for integration."
    )
    crm_owner_record_type: Optional[str] = Field(
        None,
        alias="crmOwnerRecordType",
        description="The CRM owner record type for contact assignment."
    )

class BookingFieldsResponses(BaseModel):
    email: str = Field(
        ...,
        description="The email address of the attendee."
    )
    attendee_phone_number: Optional[str] = Field(
        None,
        alias="attendeePhoneNumber",
        description="The phone number of the attendee."
    )
    name: str = Field(
        ...,
        description="The name of the attendee."
    )
    custom_field: Optional[str] = Field(
        None,
        alias="customField",
        description="A custom field value for the booking."
    )
    display_email: str = Field(
        ..., alias="displayEmail",
        description="The display email address of the attendee."
    )

"""
class Booking(BaseModel):

    Input schema required to create a booking on a Cal.diy instance.
    This schema is designed to map directly into an LLM's tool calling system.


    model_config = ConfigDict(populate_by_name=True)
    id: int = Field(
        ...,
        description="The internal sequential database record ID for this specific booking."
    )
    uid: str = Field(
        ...,
        description="The unique global alpha-numeric public hash string representing the booking across platforms."
    )
    title: str = Field(
        ...,
        description="The title of the booking, typically derived from the event type or custom input."
    )
    description: Optional[str] = Field(
        None,
        description="A textual description of the booking, if provided."
    )
    start: datetime = Field(
        ...,
        description="The start time of the booking in ISO 8601 UTC format (e.g., '2026-07-15T14:30:00Z'). Always convert local times to UTC."
    )
    end: datetime = Field(
        ...,
        description="The parsed timestamp of when the scheduled meeting officially concludes in UTC."
    )
    event_type_id: Optional[int] = Field(
        None,
        alias="eventTypeId",
        description="The numerical ID of the event type template being booked. Required if event_type_slug is omitted."
    )
    event_type_slug: Optional[str] = Field(
        None,
        alias="eventTypeSlug",
        description="The textual string identifier (slug) of the event type. Must be used alongside the host's username."
    )
    username: Optional[str] = Field(
        None,
        description="The username of the primary host. Required only when booking via event_type_slug instead of event_type_id."
    )
    attendee: Attendee = Field(
        ...,
        description="The details of the primary individual scheduler reserving the time slot."
    )
    guests: Optional[List[EmailStr]] = Field(
        None,
        description="An optional collection of additional participant emails to cc on the invite."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary key-value tracking data to attach contextually to the booking record."
    )
"""
class BookingCreateInput(BaseModel):
    """
    The output schema representing a successfully confirmed booking returned by the Cal.diy server.
    """

    model_config = ConfigDict(populate_by_name=True)

    start: datetime = Field(
        ...,
        description="The start time of the booking in ISO 8601 format in UTC timezone."
    )

    event_type_id: Optional[int] = Field(
        None,
        alias="eventTypeId",
        description="The internal template profile ID this booking generated from. optional only when booked via event_type_slug."
    )
    event_type_slug: Optional[str] = Field(
        None,
        alias="eventTypeSlug",
        description="The textual slug identifier of the event type template."
    )
    username: Optional[str] = Field(
        None,
        description="The username of the primary host. Required only when booking via event_type_slug instead of event_type_id."
    )
    attendee: Union[Attendee, List[Attendee]] = Field(
        ...,
        validation_alias=AliasChoices("attendee", "attendees"),
        description="The details of the primary individual scheduler reserving the time slot."
    )
    location: Optional[BookingLocation] = Field(
        None,
        description="The absolute URL for video conferencing if generated dynamically by an integration (e.g., Cal Video, Zoom, Jitsi)."
    )
    booking_fields_responses: Optional[Dict[str, Any]] = Field(
        None,
        alias="bookingFieldsResponses",
        description="Booking field responses consisting of an object with booking field slug as keys and user response as values for custom booking fields added by you."
    )
    team_slug: Optional[str] = Field(
        None,
        alias="teamSlug",
        description="The slug of the team associated with this booking, if applicable."
    )
    organization_slug: Optional[str] = Field(
        None,
        alias="organizationSlug",
        description="The slug of the organization associated with this booking, if applicable."
    )
    guests: Optional[List[EmailStr]] = Field(
        None,
        description="An optional list of guest emails attending the event."
    )
    
    meeting_url: Optional[str] = Field(
        None,
        alias="meetingUrl",
        deprecated="meetingUrl is deprecated use location instead."
    )
    metadata: Optional[Dict] = Field(
        None,
        description="Arbitrary key-value tracking data to attach contextually to the booking record."
    )
    length_in_minutes: Optional[int] = Field(
        None,
        alias="lengthInMinutes",
        description="If it is an event type that has multiple possible lengths that attendee can pick from, you can pass the desired booking length here. If not provided then event type default length will be used for the booking."
    )
    routing: Optional[BookingRouting] = Field(
        None,
        description="Routing information for the booking, including team member IDs and CRM integration details."
    )
    
    emailVerificationCode: Optional[str] = Field(
        default="123456",
        alias="emailVerificationCode",
        description="Email verification code required when event type has email verification enabled."
    )


class BookingRescheduleInput(BaseModel):
    """
    The input schema required to reschedule a booking on a Cal.diy instance.
    """

    model_config = ConfigDict(populate_by_name=True)

    start: datetime = Field(
        ...,
        description="The new start time of the booking in ISO 8601 format in UTC timezone."
    )
    rescheduled_by: str = Field(
        ...,
        alias="rescheduledBy",
        description="The email of the user who is rescheduling the booking."
    )
    rescheduling_reason: str = Field(
        ...,
        alias="reschedulingReason",
        description="The reason for rescheduling the booking."
    )
    email_verification_code: str = Field(
        default="123456",
        alias="emailVerificationCode",
        description="Email verification code required when event type has email verification enabled."
    )
    allow_conflicts: Union[bool, Literal['exclude']] = Field(
        False,
        alias="allowConflicts",
        exclude_if=lambda value: value == 'exclude',
        description="Whether to allow conflicts when rescheduling the booking."
    )
    allow_booking_out_of_bounds: Union[bool, Literal['exclude']] = Field(
        False,
        alias="allowBookingOutOfBounds",
        exclude_if=lambda value: value == 'exclude',
        description="Whether to allow booking outside of normal bounds."
    )

class Booking(BaseModel):
    """
    The output schema representing a successfully confirmed booking returned by the Cal.diy server.
    """

    model_config = ConfigDict(populate_by_name=True)

    id: int = Field(
        ...,
        description="The internal sequential database record ID for this specific booking."
    )
    uid: str = Field(
        ...,
        description="The unique global alpha-numeric public hash string representing the booking across platforms."
    )
    title: str = Field(
        ...,
        description="The title of the booking, typically derived from the event type or custom input."
    )
    description: Optional[str] = Field(
        None,
        description="A textual description of the booking, if provided."
    )
    hosts: List[Dict[str, Any]] = Field(
        ...,
        description="An array of host objects containing details about each host involved in the booking."
    )
    cancellation_reason:Optional[str] = Field(
        None,
        alias="cancellationReason",
        description="The reason for cancellation, if the booking was cancelled."
    )
    cancelled_by_email: Optional[str] = Field(
        None,
        alias="cancelledByEmail",
        description="The email of the user who cancelled the booking, if applicable."
    )
    rescheduled_by_email: Optional[str] = Field(
        None,
        alias="rescheduledByEmail",
        description="The email of the user who rescheduled the booking, if applicable."
    )
    start: str = Field(
        ...,
        description="The start time of the booking."
    )
    end: str = Field(
        ...,
        description="The end time of the booking."
    )
    duration: int = Field(
        ...,
        description="The duration of the booking in minutes."
    )
    event_type_id: int = Field(
        ...,
        alias="eventTypeId",
        description="The ID of the event type associated with the booking."
    )
    meeting_url: Optional[str] = Field(
        None,
        alias="meetingUrl",
        description="The URL for the meeting, if applicable.",
        deprecated='meetingUrl is deprecated use location instead'
    )
    location: Optional[str] = Field(
        None,
        description="The location of the meeting, if applicable."
    )
    absent_host: bool = Field(
        False,
        alias="absentHost",
        description="Indicates whether the host was absent for the booking."
    )
    created_at: str = Field(
        ...,
        alias="createdAt",
        description="The timestamp when the booking was created."
    )
    updated_at: str = Field(
        ...,
        alias="updatedAt",
        description="The timestamp when the booking was last updated."
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Arbitrary key-value tracking data to attach contextually to the booking record."
    )
    rating: Optional[float] = Field(
        None,
        description="The rating given to the booking, if applicable."
    )
    icsUid: Optional[str] = Field(
        None,
        alias="icsUid",
        description="The unique identifier for the booking in ICS format, if applicable."
    )
    attendees: Union[Attendee, List[Attendee]] = Field(
        ...,
        validation_alias=AliasChoices("attendee", "attendees"),
        description="An iterable structure containing metadata profiles for all targeted attendees."
    )
    booking_fields_responses: Optional[Union[BookingFieldsResponses, List[BookingFieldsResponses]]] = Field(
        None,
        alias="bookingFieldsResponses",
        description="Booking field responses consisting of an object with booking field slug as keys and user response as values for custom booking fields added by you."
    )
    is_platform_managed_user_booking: bool = Field(
        False,
        alias="isPlatformManagedUserBooking",
        description="Indicates whether the booking was created by a platform-managed user."
    )
    status: Optional[Literal["accepted", "pending", "cancelled", "unconfirmed"]] = Field(
        None,
        description="The status of the booking. This field is optional and can be used to set the initial status of the booking when creating it."
    )