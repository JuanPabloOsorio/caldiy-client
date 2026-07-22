from typing import Optional

from caldiy_client.caldiy.core.http_handler import HttpHandler
from caldiy_client.caldiy.resources.bookings import BookingsResource
from caldiy_client.caldiy.resources.event_types import EventTypesResource
from caldiy_client.caldiy.resources.schedules import SchedulesResource
from caldiy_client.caldiy.resources.slots import SlotsResource

class Client:
    def __init__(self, base_url: str, api_key: str, utc_offset: str = "+00:00"):

        
        self._http_handler = HttpHandler(base_url, api_key)
        self.bookings = BookingsResource(self._http_handler, utc_offset=utc_offset)
        self.schedules = SchedulesResource(self._http_handler)
        self.event_types = EventTypesResource(self._http_handler)
        self.slots = SlotsResource(self._http_handler)