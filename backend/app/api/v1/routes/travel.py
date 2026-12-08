from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.travel.models import (
    AccommodationPreference,
    BudgetBreakdown,
    DailyActivity,
    Destination,
    Itinerary,
    TravelPreference,
    Traveler,
    Trip,
)
from app.domain.travel.schemas import (
    ItineraryCreate,
    ItineraryResponse,
    ItineraryUpdate,
    TravelPreferenceInput,
    TravelPreferenceResponse,
    TripCreate,
    TripResponse,
    TripUpdate,
)
from app.infrastructure.database.session import get_db

router = APIRouter(prefix="/trips", tags=["travel"])
itinerary_router = APIRouter(prefix="/itineraries", tags=["itineraries"])


def get_owned_trip(db: Session, trip_id: uuid.UUID, user: User) -> Trip:
    trip = db.scalar(
        select(Trip).where(
            Trip.id == trip_id,
            Trip.user_id == user.id,
            Trip.deleted_at.is_(None),
        )
    )
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip was not found.")
    return trip


@router.post("", response_model=TripResponse, status_code=201)
def create_trip(
    payload: TripCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Trip:
    trip = Trip(
        user_id=current_user.id,
        title=payload.title,
        origin=payload.origin,
        start_date=payload.start_date,
        end_date=payload.end_date,
        flexible_dates=payload.flexible_dates,
        budget_amount=payload.budget_amount,
        budget_currency=payload.budget_currency,
        status=payload.status,
    )
    db.add(trip)
    db.flush()

    for sequence, destination in enumerate(payload.destinations):
        db.add(Destination(trip_id=trip.id, sequence=sequence, **destination.model_dump()))
    for traveler in payload.travelers:
        db.add(Traveler(trip_id=trip.id, **traveler.model_dump()))
    for breakdown in payload.budget_breakdowns:
        db.add(BudgetBreakdown(trip_id=trip.id, **breakdown.model_dump()))
    for accommodation in payload.accommodation_preferences:
        db.add(AccommodationPreference(trip_id=trip.id, **accommodation.model_dump()))
    if payload.travel_preferences:
        db.add(TravelPreference(trip_id=trip.id, **payload.travel_preferences.model_dump()))

    db.commit()
    db.refresh(trip)
    return trip


@router.get("", response_model=list[TripResponse])
def list_trips(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Trip]:
    return list(
        db.scalars(
            select(Trip)
            .where(Trip.user_id == current_user.id, Trip.deleted_at.is_(None))
            .order_by(Trip.updated_at.desc())
        ).all()
    )


@router.get("/{trip_id}", response_model=TripResponse)
def get_trip(
    trip_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Trip:
    return get_owned_trip(db, trip_id, current_user)


@router.patch("/{trip_id}", response_model=TripResponse)
def update_trip(
    trip_id: uuid.UUID,
    payload: TripUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Trip:
    trip = get_owned_trip(db, trip_id, current_user)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(trip, field, value)
    if trip.start_date and trip.end_date and trip.end_date < trip.start_date:
        raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
    db.commit()
    db.refresh(trip)
    return trip


@router.delete("/{trip_id}", status_code=204)
def delete_trip(
    trip_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    trip = get_owned_trip(db, trip_id, current_user)
    trip.deleted_at = datetime.now(timezone.utc)
    trip.status = "archived"
    db.commit()


@router.get("/{trip_id}/preferences", response_model=TravelPreferenceResponse)
def get_preferences(
    trip_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TravelPreference:
    trip = get_owned_trip(db, trip_id, current_user)
    preference = trip.travel_preferences
    if preference is None:
        raise HTTPException(status_code=404, detail="Travel preferences were not found.")
    return preference


@router.put("/{trip_id}/preferences", response_model=TravelPreferenceResponse)
def replace_preferences(
    trip_id: uuid.UUID,
    payload: TravelPreferenceInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TravelPreference:
    trip = get_owned_trip(db, trip_id, current_user)
    preference = trip.travel_preferences
    if preference is None:
        preference = TravelPreference(trip_id=trip.id)
        db.add(preference)
    for field, value in payload.model_dump().items():
        setattr(preference, field, value)
    db.commit()
    db.refresh(preference)
    return preference


@router.get("/{trip_id}/itineraries", response_model=list[ItineraryResponse])
def list_itineraries(
    trip_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Itinerary]:
    trip = get_owned_trip(db, trip_id, current_user)
    return list(trip.itineraries)


@router.post("/{trip_id}/itineraries", response_model=ItineraryResponse, status_code=201)
def create_itinerary(
    trip_id: uuid.UUID,
    payload: ItineraryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Itinerary:
    trip = get_owned_trip(db, trip_id, current_user)
    next_version = 1 + max((item.version_number for item in trip.itineraries), default=0)
    activity_payload = payload.activities
    itinerary = Itinerary(
        trip_id=trip.id,
        version_number=next_version,
        title=payload.title,
        status=payload.status,
        assumptions=payload.assumptions,
        model_name=payload.model_name,
        prompt_version=payload.prompt_version,
        created_by=payload.created_by,
    )
    db.add(itinerary)
    db.flush()
    for activity in activity_payload:
        data = activity.model_dump()
        metadata = data.pop("metadata")
        db.add(DailyActivity(itinerary_id=itinerary.id, metadata_=metadata, **data))
    db.commit()
    db.refresh(itinerary)
    return itinerary


@itinerary_router.get("/{itinerary_id}", response_model=ItineraryResponse)
def get_itinerary(
    itinerary_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Itinerary:
    itinerary = db.scalar(select(Itinerary).where(Itinerary.id == itinerary_id))
    if itinerary is None or itinerary.trip.deleted_at is not None or itinerary.trip.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Itinerary was not found.")
    return itinerary


@itinerary_router.patch("/{itinerary_id}", response_model=ItineraryResponse)
def update_itinerary(
    itinerary_id: uuid.UUID,
    payload: ItineraryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Itinerary:
    itinerary = db.scalar(select(Itinerary).where(Itinerary.id == itinerary_id))
    if itinerary is None or itinerary.trip.deleted_at is not None or itinerary.trip.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Itinerary was not found.")

    updates = payload.model_dump(exclude_unset=True)
    activities = updates.pop("activities", None)
    for field, value in updates.items():
        setattr(itinerary, field, value)
    if activities is not None:
        for activity in list(itinerary.activities):
            db.delete(activity)
        db.flush()
        for activity in activities:
            metadata = activity.pop("metadata")
            db.add(DailyActivity(itinerary_id=itinerary.id, metadata_=metadata, **activity))
    db.commit()
    db.refresh(itinerary)
    return itinerary
