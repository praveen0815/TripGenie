import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Time, UniqueConstraint
from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    origin: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    flexible_dates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    budget_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    budget_currency: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    destinations: Mapped[list["Destination"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", order_by="Destination.sequence"
    )
    itineraries: Mapped[list["Itinerary"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", order_by="Itinerary.version_number"
    )
    travelers: Mapped[list["Traveler"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )
    budget_breakdowns: Mapped[list["BudgetBreakdown"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )
    accommodation_preferences: Mapped[list["AccommodationPreference"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )
    travel_preferences: Mapped[Optional["TravelPreference"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", uselist=False
    )


class Destination(Base):
    __tablename__ = "destinations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    sequence: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stay_nights: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    trip: Mapped["Trip"] = relationship(back_populates="destinations")


class Traveler(Base):
    __tablename__ = "travelers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True
    )
    traveler_type: Mapped[str] = mapped_column(String(50), default="adult", nullable=False)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    needs: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    trip: Mapped["Trip"] = relationship(back_populates="travelers")


class BudgetBreakdown(Base):
    __tablename__ = "budget_breakdowns"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True
    )
    category: Mapped[str] = mapped_column(String(100))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    trip: Mapped["Trip"] = relationship(back_populates="budget_breakdowns")


class AccommodationPreference(Base):
    __tablename__ = "accommodation_preferences"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True
    )
    accommodation_type: Mapped[str] = mapped_column(String(50), default="any", nullable=False)
    star_rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_price_per_night: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    amenities: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    trip: Mapped["Trip"] = relationship(back_populates="accommodation_preferences")


class TravelPreference(Base):
    __tablename__ = "travel_preferences"
    __table_args__ = (UniqueConstraint("trip_id", name="uq_travel_preferences_trip"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True, unique=True
    )
    pace: Mapped[str] = mapped_column(String(50), default="balanced", nullable=False)
    interests: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    dietary_requirements: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    accessibility_needs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    transportation: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    trip: Mapped["Trip"] = relationship(back_populates="travel_preferences")


class Itinerary(Base):
    __tablename__ = "itineraries"
    __table_args__ = (UniqueConstraint("trip_id", "version_number", name="uq_itineraries_trip_version"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    assumptions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    model_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(100), default="phase-4-v1", nullable=False)
    created_by: Mapped[str] = mapped_column(String(30), default="user", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    trip: Mapped["Trip"] = relationship(back_populates="itineraries")
    activities: Mapped[list["DailyActivity"]] = relationship(
        back_populates="itinerary", cascade="all, delete-orphan",
        order_by="(DailyActivity.day_number, DailyActivity.sequence)",
    )


class DailyActivity(Base):
    __tablename__ = "daily_activities"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    itinerary_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("itineraries.id", ondelete="CASCADE"), index=True
    )
    day_number: Mapped[int] = mapped_column(Integer)
    sequence: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(50), default="activity", nullable=False)
    location_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    start_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    end_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    estimated_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)

    itinerary: Mapped["Itinerary"] = relationship(back_populates="activities")
