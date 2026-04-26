# models/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, List, Any


class TripRequest(BaseModel):
    destination: str
    budget: float
    duration: int
    currency: str = "USD"
    origin: str = "New York"
    start_date: Optional[str] = None
    preferences: Optional[str] = None


class AgentEvent(BaseModel):
    agent: str
    status: str          # thinking | tool_call | tool_result | done | error
    message: str
    data: Optional[Any] = None


class HotelOption(BaseModel):
    name: str
    price_per_night: float
    rating: Optional[float] = None
    address: Optional[str] = None
    amenities: Optional[List[str]] = []


class ActivityOption(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    duration: Optional[str] = None
    category: Optional[str] = None


class FlightOption(BaseModel):
    airline: str
    price: float
    departure: Optional[str] = None
    arrival: Optional[str] = None
    duration: Optional[str] = None


class TravelData(BaseModel):
    hotels: List[HotelOption] = []
    activities: List[ActivityOption] = []
    flights: List[FlightOption] = []


class Meal(BaseModel):
    suggestion: str
    cost: float


class DayActivity(BaseModel):
    time: str
    activity: str
    description: str
    cost: float
    duration: str
    type: str  # sightseeing | food | adventure | culture | relaxation | transport


class DayPlan(BaseModel):
    day: int
    title: str
    theme: str
    accommodation: dict
    activities: List[DayActivity]
    meals: dict
    daily_total: float
    insider_tip: str


class BudgetBreakdown(BaseModel):
    flights: float
    accommodation: float
    food: float
    activities: float
    transport: float
    misc: float


class Itinerary(BaseModel):
    title: str
    destination: str
    duration: int
    total_budget_estimate: float
    budget_breakdown: BudgetBreakdown
    tips: List[str]
    days: List[dict]
    flight_recommendations: List[dict] = []


class ItineraryResponse(BaseModel):
    success: bool
    itinerary: Optional[dict] = None
    meta: Optional[dict] = None
    error: Optional[str] = None
