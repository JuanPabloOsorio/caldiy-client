import traceback
from caldiy_client.logger.logger import logger
from functools import wraps
from collections.abc import Callable
from typing import Any, Awaitable



class CaldiyAPIError(Exception):
    """Base class for exceptions related to Cal.diy API errors."""
    def __init__(self, error_status: str, message: str = "An error occurred with the Cal.diy API"):
        self.error_status = error_status
        self.message = message
        super().__init__(message)

class ScheduleNotFoundError(CaldiyAPIError):
    """Exception raised when a schedule is not found by its id."""
    def __init__(self, error_status: str, schedule_id: int, message: str = "Schedule not found"):
        self.schedule_id = schedule_id
        super().__init__(error_status, message)

class ScheduleCouldNotBeCreatedError(CaldiyAPIError):
    """Exception raised when a schedule could not be created."""
    def __init__(self, error_status: str, message: str = "Schedule could not be created"):
        self.message = message
        super().__init__(error_status, message)

class BookingCouldNotBeCreatedError(CaldiyAPIError):
    """Exception raised when a booking could not be created."""
    def __init__(self, error_status: str, message: str = "Booking could not be created"):
        self.message = message
        super().__init__(error_status, message)

class BookingCouldNotBeCancelledError(CaldiyAPIError):
    """Exception raised when a booking could not be cancelled."""
    def __init__(self, error_status: str, message: str = "Booking could not be cancelled"):
        self.message = message
        super().__init__(error_status, message)

class BookingCouldNotBeRescheduledError(CaldiyAPIError):
    """Exception raised when a booking could not be rescheduled."""
    def __init__(self, error_status: str, message: str = "Booking could not be rescheduled"):
        self.message = message
        super().__init__(error_status, message)

class BookingCouldNotBeConfirmedError(CaldiyAPIError):
    """Exception raised when a booking could not be confirmed."""
    def __init__(self, error_status: str, message: str = "Booking could not be confirmed"):
        self.message = message
        super().__init__(error_status, message)

class BookingCouldNotBeFoundError(CaldiyAPIError):
    """Exception raised when a booking could not be found."""
    def __init__(self, error_status: str, message: str = "Booking could not be found"):
        self.message = message
        super().__init__(error_status, message)

class EventTypeNotFoundError(CaldiyAPIError):
    """Exception raised when an event type is not found by its id."""
    def __init__(self, error_status: str, event_type_id: str, message: str = "Event type not found"):
        self.event_type_id = event_type_id
        super().__init__(error_status, message)

class EventTypeCouldNotBeCreatedError(CaldiyAPIError):
    """Exception raised when an event type could not be created."""
    def __init__(self, error_status: str, message: str = "Event type could not be created"):
        self.message = message
        super().__init__(error_status, message)

class EventTypeBadRequestError(CaldiyAPIError):
    """Exception raised when a bad request is made for an event type."""
    def __init__(self, error_status: str, errors: list, message: str = "Bad Request Exception" ):
        self.message = message
        self.errors = errors
        super().__init__(error_status, message)

class EventTypeCouldNotBeUpdatedError(CaldiyAPIError):
    """Exception raised when an event type could not be updated."""
    def __init__(self, error_status: str, event_type_id: str, message: str = "Event type could not be updated"):
        self.event_type_id = event_type_id
        self.message = message
        super().__init__(error_status, message)

class EventTypeCouldNotBeDeletedError(CaldiyAPIError):
    """Exception raised when an event type could not be deleted."""
    def __init__(self, error_status: str, event_type_id: str, message: str = "Event type could not be deleted"):
        self.event_type_id = event_type_id
        self.message = message
        super().__init__(error_status, message)

class SlotCouldNotBeReservedError(CaldiyAPIError):
    """Exception raised when a slot could not be reserved."""
    def __init__(self, error_status: str, message: str = "Slot could not be reserved"):
        self.message = message
        super().__init__(error_status, message)

class ReservedSlotNotFoundError(CaldiyAPIError):
    """Exception raised when a reserved slot is not found by its uid."""
    def __init__(self, error_status: str, reservation_uid: str, message: str = "Reserved slot not found"):
        self.reservation_uid = reservation_uid
        self.message = message
        super().__init__(error_status, message)

class ReservedSlotCouldNotBeUpdatedError(CaldiyAPIError):
    """Exception raised when a reserved slot could not be updated."""
    def __init__(self, error_status: str, reservation_uid: str, message: str = "Reserved slot could not be updated"):
        self.reservation_uid = reservation_uid
        self.message = message
        super().__init__(error_status, message)

class ReservedSlotCouldNotBeDeletedError(CaldiyAPIError):
    """Exception raised when a reserved slot could not be deleted."""
    def __init__(self, error_status: str, reservation_uid: str, message: str = "Reserved slot could not be deleted"):
        self.reservation_uid = reservation_uid
        self.message = message
        super().__init__(error_status, message)

class ExceptionHandler:
    """A class to handle exceptions and provide user-friendly error messages."""
    
    @staticmethod
    def handle_exception(fallback_value) -> str | Callable:
        def decorator(func: Callable[..., Awaitable[Any]]):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except ScheduleNotFoundError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"ScheduleNotFoundError:   {e.error_status}: {e.message} (ID: {e.schedule_id})")
                    raise
                except BookingCouldNotBeCreatedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"BookingCouldNotBeCreatedError:  {e.error_status}: {e.message}")
                    raise
                except BookingCouldNotBeCancelledError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"BookingCouldNotBeCancelledError:  {e.error_status}: {e.message}")
                    raise
                except BookingCouldNotBeRescheduledError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"BookingCouldNotBeRescheduledError:  {e.error_status}: {e.message}")
                    raise
                except BookingCouldNotBeConfirmedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"BookingCouldNotBeConfirmedError:  {e.error_status}: {e.message}")
                    raise
                except EventTypeNotFoundError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"EventTypeNotFoundError:  {e.error_status}: {e.message} (ID: {e.event_type_id})")
                    raise
                except EventTypeCouldNotBeCreatedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"EventTypeCouldNotBeCreatedError:  {e.error_status}: {e.message}")
                    raise
                except EventTypeCouldNotBeUpdatedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"EventTypeCouldNotBeUpdatedError:  {e.error_status}: {e.message} (ID: {e.event_type_id})")
                    raise
                except EventTypeBadRequestError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"EventTypeBadRequestError: {e.error_status}: {e.message}: [Errors]: {e.errors})")
                    raise
                except EventTypeCouldNotBeDeletedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"EventTypeCouldNotBeDeletedError:  {e.error_status}: {e.message} (ID: {e.event_type_id})")
                    raise
                except SlotCouldNotBeReservedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"SlotCouldNotBeReservedError:  {e.error_status}: {e.message}")
                    raise
                except ReservedSlotNotFoundError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"ReservedSlotNotFoundError:  {e.error_status}: {e.message} (UID: {e.reservation_uid})")
                    raise
                except ReservedSlotCouldNotBeUpdatedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"ReservedSlotCouldNotBeUpdatedError:  {e.error_status}: {e.message} (UID: {e.reservation_uid})")
                    raise
                except ReservedSlotCouldNotBeDeletedError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"ReservedSlotCouldNotBeDeletedError:  {e.error_status}: {e.message} (UID: {e.reservation_uid})")
                    raise
                except CaldiyAPIError as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"CaldiyAPIError:  {e.error_status}: {e.message}")
                    raise
                except Exception as e:
                    logger.error(
                        f"{traceback.format_exc()} | "
                        f"Unhandled exception in {func.__name__}: {str(e)}")
                    return f"An unexpected error occurred: {str(e)}"
            return wrapper
        return decorator
