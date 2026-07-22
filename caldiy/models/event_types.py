from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventTypeLocation(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: Literal[
        "address",
        "attendeeAddress",
        "attendeeDefined",
        "attendeePhone",
        "integration"
    ] = Field(
        ...,
        description="The type of location."
    )
    address: Optional[str] = Field(
        None,
        description="The physical address of the location."
    )
    public: Optional[bool] = Field(
        None,
        description="Whether the location is publicly visible."
    )
    integration: Optional[str] = Field(
        None,
        description="The integration type for the location (e.g., 'google_maps')."
    )
    credential_id: Optional[int] = Field(
        None,
        alias="credentialId",
        description="The credential ID associated with the location integration."
    )


class BookingField(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: str = Field(
        ...,
        description="The type of the booking field (e.g., 'name', 'email', 'phone')."
    )
    label: Optional[str] = Field(
        None,
        description="The label displayed for this booking field."
    )
    placeholder: Optional[str] = Field(
        None,
        description="The placeholder text for this booking field."
    )
    is_default: bool = Field(
        ...,
        alias="isDefault",
        description="Whether this is a default booking field."
    )
    slug: str = Field(
        ...,
        description="The unique slug identifier for this booking field."
    )
    required: bool = Field(
        ...,
        description="Whether this booking field is required."
    )
    disable_on_prefill: Optional[bool] = Field(
        False,
        alias="disableOnPrefill",
        description="Whether this field is disabled when pre-filled."
    )


class Recurrence(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    interval: int = Field(
        ...,
        description="The interval between recurring event instances in days or weeks."
    )
    occurrences: int = Field(
        ...,
        description="The number of occurrences for the recurring event."
    )
    frequency: Literal["yearly", "monthly", "weekly"] = Field(
        ...,
        description="The frequency of the recurring event."
    )
    disabled: bool = Field(
        False,
        description="Whether the recurrence is disabled."
    )


class EventTypeUser(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int = Field(
        ...,
        description="The unique identifier of the user."
    )
    name: str = Field(
        ...,
        description="The full name of the user."
    )
    username: str = Field(
        ...,
        description="The username of the user."
    )
    avatar_url: str = Field(
        ...,
        alias="avatarUrl",
        description="The URL of the user's avatar image."
    )
    week_start: str = Field(
        ...,
        alias="weekStart",
        description="The day the user's week starts (e.g., 'Sunday', 'Monday')."
    )
    brand_color: Optional[str] = Field(
        None,
        alias="brandColor",
        description="The user's brand color in hex format."
    )
    dark_brand_color: Optional[str] = Field(
        None,
        alias="darkBrandColor",
        description="The user's dark mode brand color in hex format."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary metadata associated with the user."
    )


class BookingLimitsCount(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    day: Optional[int] = Field(
        None,
        description="Maximum number of bookings allowed per day."
    )
    week: Optional[int] = Field(
        None,
        description="Maximum number of bookings allowed per week."
    )
    month: Optional[int] = Field(
        None,
        description="Maximum number of bookings allowed per month."
    )
    year: Optional[int] = Field(
        None,
        description="Maximum number of bookings allowed per year."
    )


class BookerActiveBookingsLimit(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    maximum_active_bookings: Optional[int] = Field(
        None,
        alias="maximumActiveBookings",
        description="The maximum number of active bookings a booker can have."
    )
    offer_reschedule: Optional[bool] = Field(
        None,
        alias="offerReschedule",
        description="Whether to offer rescheduling when the limit is reached."
    )
    disabled: bool = Field(
        False,
        description="Whether the active bookings limit is disabled."
    )


class BookingLimitsDuration(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    day: Optional[int] = Field(
        None,
        description="Maximum cumulative duration of bookings allowed per day in minutes."
    )
    week: Optional[int] = Field(
        None,
        description="Maximum cumulative duration of bookings allowed per week in minutes."
    )
    month: Optional[int] = Field(
        None,
        description="Maximum cumulative duration of bookings allowed per month in minutes."
    )
    year: Optional[int] = Field(
        None,
        description="Maximum cumulative duration of bookings allowed per year in minutes."
    )


class BookingWindow(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: Optional[Literal["businessDays", "calendarDays", "range"]] = Field(
        None,
        description="The type of booking window (e.g., 'businessDays', 'calendarDays', 'range')."
    )
    value: Optional[int] = Field(
        None,
        description="The number of time units for the booking window."
    )
    rolling: Optional[bool] = Field(
        None,
        description="Whether the booking window is rolling."
    )
    disabled: bool = Field(
        False,
        description="Whether the booking window is disabled."
    )


class BookerLayouts(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    enabled_layouts: List[str] = Field(
        default_factory=list,
        alias="enabledLayouts",
        description="The list of enabled booker layout identifiers."
    )


class NoticeThreshold(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    unit: Literal["minutes", "hours"] = Field(
        ...,
        description="The unit of time for the notice threshold."
    )
    count: int = Field(
        ...,
        description="The count of time units for the notice threshold."
    )


class ConfirmationPolicy(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: Optional[Literal["always", "time", "never"]] = Field(
        None,
        description="The type of confirmation policy."
    )
    block_unconfirmed_bookings_in_booker: Optional[bool] = Field(
        None,
        alias="blockUnconfirmedBookingsInBooker",
        description="Whether to block unconfirmed bookings in the booker view."
    )
    notice_threshold: Optional[NoticeThreshold] = Field(
        None,
        alias="noticeThreshold",
        description="The notice threshold for confirmation reminders."
    )
    disabled: bool = Field(
        False,
        description="Whether the confirmation policy is disabled."
    )
    @model_validator(mode="after")
    def update_confirmation_policy_status(self) -> "ConfirmationPolicy":
        if self.type is None:
            self.disabled = True
        return self


class EventTypeColor(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    light_theme_hex: str = Field(
        ...,
        alias="lightThemeHex",
        description="The hex color code for the light theme."
    )
    dark_theme_hex: str = Field(
        ...,
        alias="darkThemeHex",
        description="The hex color code for the dark theme."
    )


class Seats(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    seats_per_time_slot: Optional[int] = Field(
        None,
        alias="seatsPerTimeSlot",
        description="The number of seats available per time slot."
    )
    show_attendee_info: Optional[bool] = Field(
        None,
        alias="showAttendeeInfo",
        description="Whether to show attendee information to other attendees."
    )
    show_availability_count: Optional[bool] = Field(
        None,
        alias="showAvailabilityCount",
        description="Whether to show the number of available seats."
    )
    disable: Optional[bool] = Field(
        default=True,
        description="Whether to disable seat selection for this event type."
    )


class DestinationCalendar(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    integration: str = Field(
        ...,
        description="The integration type for the destination calendar (e.g., 'google_calendar', 'office365_calendar')."
    )
    external_id: str = Field(
        ...,
        alias="externalId",
        description="The external identifier of the destination calendar."
    )


class CalVideoSettings(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    disable_recording_for_organizer: Optional[bool] = Field(
        None,
        alias="disableRecordingForOrganizer",
        description="Whether to disable recording for the organizer."
    )
    disable_recording_for_guests: Optional[bool] = Field(
        None,
        alias="disableRecordingForGuests",
        description="Whether to disable recording for guests."
    )
    redirect_url_on_exit: Optional[str] = Field(
        None,
        alias="redirectUrlOnExit",
        description="The URL to redirect to when exiting the video call."
    )
    enable_automatic_recording_for_organizer: Optional[bool] = Field(
        None,
        alias="enableAutomaticRecordingForOrganizer",
        description="Whether to enable automatic recording for the organizer."
    )
    enable_automatic_transcription: Optional[bool] = Field(
        None,
        alias="enableAutomaticTranscription",
        description="Whether to enable automatic transcription."
    )
    disable_transcription_for_guests: Optional[bool] = Field(
        None,
        alias="disableTranscriptionForGuests",
        description="Whether to disable transcription for guests."
    )
    disable_transcription_for_organizer: Optional[bool] = Field(
        None,
        alias="disableTranscriptionForOrganizer",
        description="Whether to disable transcription for the organizer."
    )
    send_transcription_emails: Optional[bool] = Field(
        None,
        alias="sendTranscriptionEmails",
        description="Whether to send transcription emails."
    )


class DisableCancelling(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    disabled: bool = Field(
        ...,
        description="Whether cancelling is disabled for this event type."
    )


class DisableRescheduling(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    disabled: bool = Field(
        ...,
        description="Whether rescheduling is disabled for this event type."
    )
    minutes_before: Optional[int] = Field(
        None,
        alias="minutesBefore",
        description="The number of minutes before the event when rescheduling becomes disabled."
    )

_BOOKING_FIELD_VARIANTS: Dict[str, Dict[str, Any]] = {
    "name": {
        "strip_type": False,
        "required_fields": [],
        "defaults": {},
    },
    "splitName": {
        "strip_type": False,
        "required_fields": [],
        "defaults": {},
    },
    "email": {
        "strip_type": False,
        "required_fields": [],
        "defaults": {},
    },
    "title": {
        "strip_type": True,
        "required_fields": ["slug"],
        "defaults": {"slug": "title"},
    },
    "location": {
        "strip_type": True,
        "required_fields": ["slug"],
        "defaults": {"slug": "location"},
    },
    "notes": {
        "strip_type": True,
        "required_fields": ["slug"],
        "defaults": {"slug": "notes"},
    },
    "guests": {
        "strip_type": True,
        "required_fields": ["slug"],
        "defaults": {"slug": "guests"},
    },
    "rescheduleReason": {
        "strip_type": True,
        "required_fields": ["slug"],
        "defaults": {"slug": "rescheduleReason"},
    },
    "phone": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "address": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "text": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "number": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "textarea": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "select": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required", "options"],
        "defaults": {"required": True},
    },
    "multiselect": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required", "options"],
        "defaults": {"required": True},
    },
    "multiemail": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "checkbox": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required", "options"],
        "defaults": {"required": True},
    },
    "radio": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required", "options"],
        "defaults": {"required": True},
    },
    "boolean": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
    "url": {
        "strip_type": False,
        "required_fields": ["slug", "label", "required"],
        "defaults": {"required": True},
    },
}


class BookingFieldInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: Literal[
        "name",
        "splitName",
        "email",
        "title",
        "location",
        "notes",
        "guests",
        "rescheduleReason",
        "phone",
        "address",
        "text",
        "number",
        "textarea",
        "select",
        "multiselect",
        "multiemail",
        "checkbox",
        "radio",
        "boolean",
        "url",
    ] = Field(
        ...,
        description="The type of the booking field (e.g., 'name', 'email', 'phone').",
    )
    slug: Optional[str] = Field(
        None,
        description="Unique slug identifier for the booking field. Required for all types except name, splitName, and email.",
    )
    label: Optional[str] = Field(
        None,
        description="The label displayed for this booking field.",
    )
    required: Optional[bool] = Field(
        None,
        description="Whether this booking field is required. Required for most custom field types.",
    )
    placeholder: Optional[str] = Field(
        None,
        description="The placeholder text for this booking field.",
    )
    options: Optional[List[str]] = Field(
        None,
        description="The list of selectable options. Required for select, multiselect, checkbox, and radio types.",
    )
    hidden: Optional[bool] = Field(
        None,
        description="If true, show under event type settings but don't show this field in the booker.",
    )
    disable_on_prefill: Optional[bool] = Field(
        None,
        alias="disableOnPrefill",
        description="Whether this field is disabled when pre-filled.",
    )
    first_name_label: Optional[str] = Field(
        None,
        alias="firstNameLabel",
        description="(splitName only) The label for the first name field.",
    )
    first_name_placeholder: Optional[str] = Field(
        None,
        alias="firstNamePlaceholder",
        description="(splitName only) The placeholder for the first name field.",
    )
    last_name_label: Optional[str] = Field(
        None,
        alias="lastNameLabel",
        description="(splitName only) The label for the last name field.",
    )
    last_name_placeholder: Optional[str] = Field(
        None,
        alias="lastNamePlaceholder",
        description="(splitName only) The placeholder for the last name field.",
    )
    last_name_required: Optional[bool] = Field(
        None,
        alias="lastNameRequired",
        description="(splitName only) Whether the last name field is required.",
    )

    @model_validator(mode="after")
    def validate_booking_field_variant(self) -> "BookingFieldInput":
        variant = _BOOKING_FIELD_VARIANTS[self.type]

        for field_name, default_value in variant["defaults"].items():
            if getattr(self, field_name) is None:
                setattr(self, field_name, default_value)

        for field_name in variant["required_fields"]:
            if getattr(self, field_name) is None:
                raise ValueError(
                    f"BookingField type '{self.type}' requires '{field_name}' to be set.",
                )

        if variant["strip_type"]:
            self.type = None  # type: ignore[assignment]

        return self


class EventTypeCreateInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(
        ...,
        min_length=1,
        description="The title of the event type."
    )
    length_in_minutes: int = Field(
        ...,
        alias="lengthInMinutes",
        description="The default duration of the event in minutes."
    )
    slug: str = Field(
        ...,
        description="The URL-friendly slug identifier of the event type. Auto-generated if omitted."
    )
    description: Optional[str] = Field(
        None,
        description="A textual description of the event type."
    )
    length_in_minutes_options: Optional[List[int]] = Field(
        None,
        alias="lengthInMinutesOptions",
        description="The available duration options in minutes that the booker can choose from."
    )
    booking_fields: Optional[List[BookingFieldInput]] = Field(
        None,
        alias="bookingFields",
        description="The custom booking fields configured for this event type."
    )
    disable_guests: Optional[bool] = Field(
        None,
        alias="disableGuests",
        description="Whether adding guests is disabled for this event type."
    )
    slot_interval: Optional[int] = Field(
        None,
        alias="slotInterval",
        description="The interval between available time slots in minutes."
    )
    minimum_booking_notice: int = Field(
        30,
        alias="minimumBookingNotice",
        description="The minimum notice required for booking in minutes."
    )
    before_event_buffer: int = Field(
        0,
        alias="beforeEventBuffer",
        description="The buffer time before the event in minutes."
    )
    after_event_buffer: int = Field(
        0,
        alias="afterEventBuffer",
        description="The buffer time after the event in minutes."
    )
    schedule_id: Optional[int] = Field(
        None,
        alias="scheduleId",
        description="The ID of the schedule associated with this event type."
    )
    booking_limits_count: Optional[BookingLimitsCount] = Field(
        None,
        alias="bookingLimitsCount",
        description="The booking limits count configuration."
    )
    booker_active_bookings_limit: Optional[BookerActiveBookingsLimit] = Field(
        None,
        alias="bookerActiveBookingsLimit",
        description="The active bookings limit for bookers."
    )
    only_show_first_available_slot: Optional[bool] = Field(
        False,
        alias="onlyShowFirstAvailableSlot",
        description="Whether to only show the first available slot."
    )
    booking_limits_duration: Optional[BookingLimitsDuration] = Field(
        None,
        alias="bookingLimitsDuration",
        description="The booking limits duration configuration."
    )
    booking_window: Optional[BookingWindow] = Field(
        None,
        alias="bookingWindow",
        description="The booking window configuration defining how far in advance bookings can be made."
    )
    offset_start: int = Field(
        0,
        alias="offsetStart",
        description="The offset start time in minutes for the event."
    )
    confirmation_policy: Optional[ConfirmationPolicy] = Field(
        None,
        alias="confirmationPolicy",
        description="The confirmation policy for bookings."
    )
    recurrence: Optional[Recurrence] = Field(
        None,
        description="The recurrence configuration for this event type."
    )
    requires_booker_email_verification: bool = Field(
        False,
        alias="requiresBookerEmailVerification",
        description="Whether email verification is required for bookers."
    )
    hide_calendar_notes: bool = Field(
        False,
        alias="hideCalendarNotes",
        description="Whether to hide calendar notes for this event type."
    )
    lock_time_zone_toggle_on_booking_page: bool = Field(
        False,
        alias="lockTimeZoneToggleOnBookingPage",
        description="Whether to lock the time zone toggle on the booking page."
    )
    seats: Optional[Seats] = Field(
        None,
        description="The seats configuration for the event type."
    )
    custom_name: Optional[str] = Field(
        None,
        alias="customName",
        description="A custom name template for the event type (e.g., '{Event type title} between {Organiser} and {Scheduler}')."
    )
    use_destination_calendar_email: bool = Field(
        False,
        alias="useDestinationCalendarEmail",
        description="Whether to use the destination calendar's email address."
    )
    hide_calendar_event_details: bool = Field(
        False,
        alias="hideCalendarEventDetails",
        description="Whether to hide event details in the calendar."
    )
    success_redirect_url: Optional[str] = Field(
        None,
        alias="successRedirectUrl",
        description="The URL to redirect to after a successful booking."
    )
    hide_organizer_email: bool = Field(
        False,
        alias="hideOrganizerEmail",
        description="Whether to hide the organizer's email address."
    )
    cal_video_settings: Optional[CalVideoSettings] = Field(
        None,
        alias="calVideoSettings",
        description="The Cal Video settings configuration."
    )
    hidden: bool = Field(
        False,
        description="Whether the event type is hidden from the public booking page."
    )
    booking_requires_authentication: bool = Field(
        False,
        alias="bookingRequiresAuthentication",
        description="Whether authentication is required to book this event type."
    )
    disable_cancelling: Optional[DisableCancelling] = Field(
        None,
        alias="disableCancelling",
        description="The cancellation disabling configuration."
    )
    disable_rescheduling: Optional[DisableRescheduling] = Field(
        None,
        alias="disableRescheduling",
        description="The rescheduling disabling configuration."
    )
    allow_rescheduling_past_bookings: bool = Field(
        False,
        alias="allowReschedulingPastBookings",
        description="Whether to allow rescheduling past bookings."
    )
    allow_rescheduling_cancelled_bookings: bool = Field(
        False,
        alias="allowReschedulingCancelledBookings",
        description="Whether to allow rescheduling cancelled bookings."
    )
    show_optimized_slots: bool = Field(
        False,
        alias="showOptimizedSlots",
        description="Whether to show optimized slots to reduce booking gaps."
    )
    private_note_enabled: bool = Field(
        False,
        alias="privateNoteEnabled",
        description="Whether private notes are enabled for this event type."
    )
    private_note_mode: Optional[str] = Field(
        None,
        alias="privateNoteMode",
        description="The mode for private notes (e.g., 'duplicate_event')."
    )
    private_note_template: Optional[str] = Field(
        None,
        alias="privateNoteTemplate",
        description="The template for private notes (e.g., 'Meeting with {Attendee name} for {Event type title}')."
    )
    locations: Optional[List[EventTypeLocation]] = Field(
        None,
        description="The list of locations associated with this event type."
    )

    @model_validator(mode="after")
    def validate_recurrence_and_active_bookings_limit(
        self,
    ) -> "EventTypeCreateInput":
        if (
            self.recurrence is not None
            and self.booker_active_bookings_limit is not None
        ):
            raise ValueError(
                "recurrence and bookerActiveBookingsLimit are mutually exclusive."
            )
        return self

    
    def validate_confirmation_policy_and_seats(
        self,
    ) -> "EventTypeCreateInput":
        if (
            self.seats is not None
            and self.confirmation_policy.disabled is False # type: ignore
        ):
            raise ValueError(
                "seats can not be enabled if confirmationPolicy is enabled."
                "confirmationPolicy and seats are mutually exclusive."
            )
        return self


class EventTypeUpdateInput(EventTypeCreateInput):
    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(
        None,
        min_length=1,
        description="The title of the event type."
    )
    length_in_minutes: Optional[int] = Field(
        None,
        alias="lengthInMinutes",
        description="The default duration of the event in minutes."
    )
    slug: Optional[str] = Field(
        None,
        description="The URL-friendly slug identifier of the event type. Auto-generated if omitted."
    )

class EventType(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int = Field(
        ...,
        description="The unique identifier of the event type."
    )
    length_in_minutes: int = Field(
        ...,
        alias="lengthInMinutes",
        description="The default duration of the event in minutes."
    )
    title: str = Field(
        ...,
        description="The title of the event type."
    )
    slug: str = Field(
        ...,
        description="The URL-friendly slug identifier of the event type."
    )
    description: Optional[str] = Field(
        None,
        description="A textual description of the event type."
    )
    locations: Optional[List[EventTypeLocation]] = Field(
        None,
        description="The list of locations associated with this event type."
    )
    booking_fields: Optional[List[BookingField]] = Field(
        None,
        alias="bookingFields",
        description="The custom booking fields configured for this event type."
    )
    disable_guests: bool = Field(
        ...,
        alias="disableGuests",
        description="Whether adding guests is disabled for this event type."
    )
    recurrence: Optional[Recurrence] = Field(
        None,
        description="The recurrence configuration for this event type."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary key-value metadata associated with the event type."
    )
    price: int = Field(
        ...,
        description="The price of the event in the specified currency's smallest unit (e.g., cents)."
    )
    currency: str = Field(
        ...,
        description="The ISO 4217 currency code for the event price."
    )
    lock_time_zone_toggle_on_booking_page: bool = Field(
        ...,
        alias="lockTimeZoneToggleOnBookingPage",
        description="Whether to lock the time zone toggle on the booking page."
    )
    forward_params_success_redirect: bool = Field(
        ...,
        alias="forwardParamsSuccessRedirect",
        description="Whether to forward query parameters to the success redirect URL."
    )
    success_redirect_url: Optional[str] = Field(
        None,
        alias="successRedirectUrl",
        description="The URL to redirect to after a successful booking."
    )
    is_instant_event: bool = Field(
        ...,
        alias="isInstantEvent",
        description="Whether this is an instant event type that does not require scheduling."
    )
    schedule_id: Optional[int] = Field(
        None,
        alias="scheduleId",
        description="The ID of the schedule associated with this event type."
    )
    hidden: bool = Field(
        ...,
        description="Whether the event type is hidden from the public booking page."
    )
    booking_requires_authentication: bool = Field(
        ...,
        alias="bookingRequiresAuthentication",
        description="Whether authentication is required to book this event type."
    )
    owner_id: int = Field(
        ...,
        alias="ownerId",
        description="The ID of the user who owns this event type."
    )
    users: Optional[List[EventTypeUser]] = Field(
        None,
        description="The list of users (hosts) associated with this event type."
    )
    booking_url: str = Field(
        ...,
        alias="bookingUrl",
        description="The full URL for booking this event type."
    )
    length_in_minutes_options: Optional[List[int]] = Field(
        None,
        alias="lengthInMinutesOptions",
        description="The available duration options in minutes that the booker can choose from."
    )
    slot_interval: Optional[int] = Field(
        None,
        alias="slotInterval",
        description="The interval between available time slots in minutes."
    )
    minimum_booking_notice: Optional[int] = Field(
        ...,
        alias="minimumBookingNotice",
        description="The minimum notice required for booking in minutes."
    )
    before_event_buffer: int = Field(
        ...,
        alias="beforeEventBuffer",
        description="The buffer time before the event in minutes."
    )
    after_event_buffer: int = Field(
        ...,
        alias="afterEventBuffer",
        description="The buffer time after the event in minutes."
    )
    seats_per_time_slot: Optional[int] = Field(
        None,
        alias="seatsPerTimeSlot",
        description="The number of seats available per time slot."
    )
    seats_show_availability_count: Optional[bool] = Field(
        None,
        alias="seatsShowAvailabilityCount",
        description="Whether to show the availability count for seats."
    )
    booking_limits_count: Optional[BookingLimitsCount] = Field(
        None,
        alias="bookingLimitsCount",
        description="The booking limits count configuration."
    )
    booker_active_bookings_limit: Optional[BookerActiveBookingsLimit] = Field(
        None,
        alias="bookerActiveBookingsLimit",
        description="The active bookings limit for bookers."
    )
    only_show_first_available_slot: Optional[bool] = Field(
        None,
        alias="onlyShowFirstAvailableSlot",
        description="Whether to only show the first available slot."
    )
    booking_limits_duration: Optional[BookingLimitsDuration] = Field(
        None,
        alias="bookingLimitsDuration",
        description="The booking limits duration configuration."
    )
    booking_window: Optional[Union[List[BookingWindow], BookingWindow]] = Field(
        None,
        alias="bookingWindow",
        description="The booking window configuration defining how far in advance bookings can be made."
    )
    booker_layouts: Optional[BookerLayouts] = Field(
        None,
        alias="bookerLayouts",
        description="The booker layout configuration."
    )
    confirmation_policy: Optional[ConfirmationPolicy] = Field(
        None,
        alias="confirmationPolicy",
        description="The confirmation policy for bookings."
    )
    requires_booker_email_verification: bool = Field(
        ...,
        alias="requiresBookerEmailVerification",
        description="Whether email verification is required for bookers."
    )
    hide_calendar_notes: bool = Field(
        ...,
        alias="hideCalendarNotes",
        description="Whether to hide calendar notes for this event type."
    )
    color: Optional[Union[EventTypeColor, Literal['exclude']]] = Field(
        None,
        exclude_if=lambda value: value == 'exclude',
        description="The color configuration for the event type."
    )
    seats: Optional[Union[Seats, Dict]] = Field(
        {},
        description="The seats configuration for the event type."
    )
    offset_start: int = Field(
        ...,
        alias="offsetStart",
        description="The offset start time in minutes for the event."
    )
    custom_name: Optional[str] = Field(
        None,
        alias="customName",
        description="A custom name for the event type."
    )
    destination_calendar: Optional[DestinationCalendar] = Field(
        None,
        alias="destinationCalendar",
        description="The destination calendar configuration."
    )
    use_destination_calendar_email: Optional[bool] = Field(
        None,
        alias="useDestinationCalendarEmail",
        description="Whether to use the destination calendar's email address."
    )
    hide_calendar_event_details: Optional[bool] = Field(
        None,
        alias="hideCalendarEventDetails",
        description="Whether to hide event details in the calendar."
    )
    hide_organizer_email: Optional[bool] = Field(
        None,
        alias="hideOrganizerEmail",
        description="Whether to hide the organizer's email address."
    )
    cal_video_settings: Optional[CalVideoSettings] = Field(
        None,
        alias="calVideoSettings",
        description="The Cal Video settings configuration."
    )
    disable_cancelling: Optional[DisableCancelling] = Field(
        None,
        alias="disableCancelling",
        description="The cancellation disabling configuration."
    )
    disable_rescheduling: Optional[DisableRescheduling] = Field(
        None,
        alias="disableRescheduling",
        description="The rescheduling disabling configuration."
    )
    interface_language: Optional[str] = Field(
        None,
        alias="interfaceLanguage",
        description="The interface language for the booking page."
    )
    allow_rescheduling_past_bookings: Optional[bool] = Field(
        None,
        alias="allowReschedulingPastBookings",
        description="Whether to allow rescheduling past bookings."
    )
    allow_rescheduling_cancelled_bookings: Optional[bool] = Field(
        None,
        alias="allowReschedulingCancelledBookings",
        description="Whether to allow rescheduling cancelled bookings."
    )
    show_optimized_slots: Optional[bool] = Field(
        None,
        alias="showOptimizedSlots",
        description="Whether to show optimized slots to reduce booking gaps."
    )
    private_note_enabled: Optional[bool] = Field(
        None,
        alias="privateNoteEnabled",
        description="Whether private notes are enabled for this event type."
    )
    private_note_mode: Optional[str] = Field(
        None,
        alias="privateNoteMode",
        description="The mode for private notes."
    )
    private_note_template: Optional[str] = Field(
        None,
        alias="privateNoteTemplate",
        description="The template for private notes."
    )
