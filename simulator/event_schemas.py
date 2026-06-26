from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import uuid


class TripStatus(str, Enum):
    REQUESTED = "requested"
    DRIVER_ASSIGNED = "driver_assigned"
    STARTED = "started"
    COMPLETED = "completed"


class PaymentMethod(str, Enum):
    CASH = "cash"
    CARD = "card"
    WALLET = "wallet"


class DriverStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"


@dataclass
class TripEvent:
    event_id: str
    trip_id: str
    status: TripStatus
    timestamp: str
    pickup_zone: str
    dropoff_zone: str
    driver_id: str
    rider_id: str
    fare_amount: float
    distance_miles: float
    passenger_count: int

    @classmethod
    def from_csv_row(cls, row: dict, status: TripStatus) -> "TripEvent":
        return cls(
            event_id=str(uuid.uuid4()),
            trip_id=row.get("trip_id", str(uuid.uuid4())),
            status=status,
            timestamp=datetime.utcnow().isoformat(),
            pickup_zone=row.get("PULocationID", "unknown"),
            dropoff_zone=row.get("DOLocationID", "unknown"),
            driver_id=row.get("driver_id", str(uuid.uuid4())),
            rider_id=row.get("rider_id", str(uuid.uuid4())),
            fare_amount=float(row.get("fare_amount", 0)),
            distance_miles=float(row.get("trip_distance", 0)),
            passenger_count=int(float(row.get("passenger_count") or 1)),
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PaymentEvent:
    event_id: str
    trip_id: str
    timestamp: str
    method: PaymentMethod
    amount: float
    tip: float
    total: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DriverEvent:
    event_id: str
    driver_id: str
    timestamp: str
    status: DriverStatus
    zone: str

    def to_dict(self) -> dict:
        return asdict(self)