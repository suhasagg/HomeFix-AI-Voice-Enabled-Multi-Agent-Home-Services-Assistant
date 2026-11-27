"""Parent checkpoint state and isolated per-specialist subgraph state."""
from typing import TypedDict, Annotated
import operator

class TurnInput(TypedDict, total=False):
    user_query: str
    history: list[dict]
    lookup_key: str | None

class StackState(TurnInput, total=False):
    route: list[str]
    service_response: str
    booking_response: str
    final_answer: str

class SpecialistState(TurnInput, total=False):
    messages: list
    steps: int
    service_response: str
    booking_response: str

class ServiceOutput(TypedDict):
    service_response: str

class BookingOutput(TypedDict):
    booking_response: str
