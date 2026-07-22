"""Bookings resource helpers."""

import os
import re
from typing import List
from ..models.bookings import (
    BookingCreateInput,
    Booking,
    BookingRescheduleInput,
    Literal
)
from caldiy_client.caldiy.core.exceptions import (
    BookingCouldNotBeCreatedError,
    BookingCouldNotBeCancelledError,
    BookingCouldNotBeRescheduledError,
    BookingCouldNotBeConfirmedError,
    BookingCouldNotBeFoundError,
    ExceptionHandler
)

from ..core.http_handler import HttpHandler

class BookingsResource:
    def __init__(self, http_handler: HttpHandler, utc_offset: str = "+00:00"):
        self._http_handler = http_handler
        self.headers = {
            "cal-api-version": os.getenv("BOOKING_API_VERSION", "2024-08-13")
        }
        self.utc_offset = utc_offset

    def _apply_utc_offset(self, start_value) -> str:
        start_text = start_value.isoformat()
        start_text = re.sub(r"(?:Z|[+-]\d{2}:?\d{2})$", "", start_text)
        return f"{start_text}{self.utc_offset}"

    @ExceptionHandler.handle_exception(fallback_value="Booking could not be created, internal error")  # type: ignore
    async def create(self, new_booking: BookingCreateInput) -> Booking:
        """
        Book a new slot on the Cal.diy instance.

        Args:
            new_booking: A BookingCreateInput object containing eventTypeId, 
                  start time, attendee details, and timezone.

        Returns:
            A Booking object representing the confirmed event.

        Raises:
            ValidationError: If the timeslot is invalid or unavailable.
            CalDiyAPIError: If the server encounters an error.
        """
        payload = new_booking.model_dump(by_alias=True, mode="json")
        payload["start"] = self._apply_utc_offset(new_booking.start)
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/bookings",
            json=payload,
            headers=self.headers
        )
        response = await response.json() # type: ignore
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeCreatedError(error_status=error_status, message=response["error"].get("message", "Booking could not be created"))
        print(f"Booking creation response: {response}")
        new_booking = response.get("data", {})  # Safely get the 'data' key, default to empty dict
        return Booking(**new_booking) # type: ignore

    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def get_bookings(self, start_date: str, end_date: str, status: Literal["upcoming", "past", "cancelled", "unconfirmed"] = "upcoming") -> List[Booking]:
        """
        Retrieve bookings within a date range.

        Args:
            start_date: The start date for the range.
            end_date: The end date for the range.

        Returns:
            A Booking object representing the requested event.

        Raises:
            ValidationError: If the booking ID is invalid.
            CalDiyAPIError: If the server encounters an error.
        """
        afterDate = start_date
        beforeDate = end_date
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/bookings?afterDate={afterDate}&beforeDate={beforeDate}&status={status}",
            headers=self.headers
        )

        response = await response.json()
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeFoundError(error_status=error_status, message=response["error"].get("message", "Booking could not be found"))
        bookings_data = response.get("data", [])  # Safely get the 'data' key, default to empty list
        if len(bookings_data) == 0:
            return []
        return [Booking(**booking) for booking in bookings_data] # type: ignore



    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def get_booking_by_id(self, booking_uid: str) -> Booking:
        """
        Retrieve a specific booking by its ID.

        Args:
            booking_uid: The unique identifier of the booking to retrieve.

        Returns:
            A Booking object representing the requested event.

        Raises:
            ValidationError: If the booking ID is invalid.
            CalDiyAPIError: If the server encounters an error.
        """
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/bookings/{booking_uid}",
            headers=self.headers
        )

        response = await response.json()
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeFoundError(error_status=error_status, message=response["error"].get("message", "Booking could not be found"))
        bookings_data = response.get("data", [])  # Safely get the 'data' key, default to empty list
        return Booking(**bookings_data) # type: ignore




    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def get_all_bookings(self, user: str) -> List[Booking]:
        """
        List all bookings on the Cal.diy instance.

        Returns:
            A list of Booking objects representing all confirmed events.

        Raises:
            CalDiyAPIError: If the server encounters an error.
        """
        response = await self._http_handler.get(
            f"{self._http_handler.base_url}/bookings?user={user}",
            headers=self.headers
        )
        response_data = await response.json() # type: ignore
        if response_data.get("error"):
            error_status = response_data.get("error").get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeFoundError(error_status=error_status, message=response_data["error"].get("message", "Bookings could not be found"))
        bookings_data = response_data.get("data", [])  # Safely get the 'data' key, default to empty list
        print(bookings_data)
        if len(bookings_data) == 0:
            return []
        return [Booking(**booking) for booking in bookings_data]
    
    
    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def reschedule(
        self,
        booking_uid: int,
        reschedule_input: BookingRescheduleInput) -> Booking:
        """
        Reschedule an existing booking.
        
        Args:
            booking_uid: The unique identifier of the booking to reschedule.
            reschedule_input: A BookingRescheduleInput object containing the new start time.
        Returns:
            A Booking object representing the rescheduled event.
        Raises:
            ValidationError: If the booking ID is invalid or the new timeslot is unavailable.
            CalDiyAPIError: If the server encounters an error.
        """
        payload = reschedule_input.model_dump(by_alias=True, mode="json")
        payload["start"] = self._apply_utc_offset(reschedule_input.start)
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/bookings/{booking_uid}/reschedule",
            headers=self.headers,
            json=payload
        )
        response = await response.json() # type: ignore
        if response.get("error"):
            error_status = response.get("error").get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeRescheduledError(error_status=error_status, message=response["error"].get("message", "Booking could not be rescheduled"))
        booking_data = response.get("data", {})  # Safely get the 'data' key, default to empty dict
        return Booking(**booking_data) # type: ignore
    

    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def confirm(
        self,
        booking_uid: int) -> Booking:
        """
        confirm an existing booking.
        
        Args:
            booking_uid: The unique identifier of the booking to confirm.
        Returns:
            A Booking object representing the confirmed event.
        Raises:
            ValidationError: If the booking ID is invalid
            CalDiyAPIError: If the server encounters an error.
        """
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/bookings/{booking_uid}/confirm",
            headers=self.headers,
            json={}
        )
        response = await response.json() # type: ignore
        if response.get("error"):
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeConfirmedError(error_status=error_status, message=response["error"].get("message", "Booking could not be confirmed"))
        booking_data = response.get("data", {})  # Safely get the 'data' key, default to empty dict
        return Booking(**booking_data) # type: ignore
    

    @ExceptionHandler.handle_exception(fallback_value="Booking could not be retrieved, internal error")  # type: ignore
    async def cancel(
        self,
        booking_uid: int,
        reason: str = "User requested cancellation",
        is_recurring_booking: bool = False) -> bool:
        """
        Delete a booking by its ID.

        Args:
            booking_uid: The unique identifier of the booking to delete.

        Returns:
            True if the deletion was successful, False otherwise.

        Raises:
            ValidationError: If the booking ID is invalid.
            CalDiyAPIError: If the server encounters an error.
        """
        payload = {
            "cancellationReason": reason,
            "cancelSubsequentBookings": is_recurring_booking
        }
        response = await self._http_handler.post(
            f"{self._http_handler.base_url}/bookings/{booking_uid}/cancel",
            headers=self.headers,
            json=payload
        )
        response = await response.json() # type: ignore
        if response.get("error") or response.get("status") != "success":
            error_status = response["error"].get("details", {}).get("statusCode", "Unknown")
            raise BookingCouldNotBeCancelledError(error_status=error_status, message=response["error"].get("message", "Booking could not be cancelled"))
        return response.get("status") == "success"