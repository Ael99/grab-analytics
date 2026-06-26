import csv, json, time, uuid, random, logging
from datetime import datetime
from confluent_kafka import Producer
from simulator.event_schemas import (
    TripEvent, PaymentEvent, DriverEvent,
    TripStatus, PaymentMethod, DriverStatus,
)
from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPICS, SIMULATOR_SPEED, NYC_TAXI_CSV

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

PAYMENT_METHODS = [PaymentMethod.CASH, PaymentMethod.CARD, PaymentMethod.WALLET]
WEIGHTS = [0.3, 0.5, 0.2]


def delivery_report(err, msg):
    """Callback: xác nhận message đã được gửi thành công."""
    if err:
        log.error(f"Delivery failed: {err}")


def simulate_trip(producer, row):
    trip_id = str(uuid.uuid4())
    row["trip_id"] = trip_id
    row["driver_id"] = f"drv_{random.randint(1000, 9999)}"
    row["rider_id"] = f"rdr_{random.randint(10000, 99999)}"

    # Gửi 4 events theo thứ tự cho mỗi chuyến xe
    for status in [TripStatus.REQUESTED, TripStatus.DRIVER_ASSIGNED,
                   TripStatus.STARTED, TripStatus.COMPLETED]:
        event = TripEvent.from_csv_row(row, status)
        producer.produce(
            KAFKA_TOPICS["trips"],
            key=trip_id,
            value=json.dumps(event.to_dict()),
            callback=delivery_report,
        )
        time.sleep(0.01 / SIMULATOR_SPEED)

    # Gửi payment event
    method = random.choices(PAYMENT_METHODS, weights=WEIGHTS)[0]
    fare = float(row.get("fare_amount", 10.0))
    tip = float(row.get("tip_amount", 0.0))
    payment = PaymentEvent(
        event_id=str(uuid.uuid4()), trip_id=trip_id,
        timestamp=datetime.utcnow().isoformat(),
        method=method, amount=fare, tip=tip, total=fare + tip,
    )
    producer.produce(
        KAFKA_TOPICS["payments"],
        key=trip_id,
        value=json.dumps(payment.to_dict()),
        callback=delivery_report,
    )

    # Gửi driver event
    driver_event = DriverEvent(
        event_id=str(uuid.uuid4()), driver_id=row["driver_id"],
        timestamp=datetime.utcnow().isoformat(),
        status=DriverStatus.ONLINE, zone=row.get("PULocationID", "unknown"),
    )
    producer.produce(
        KAFKA_TOPICS["drivers"],
        key=row["driver_id"],
        value=json.dumps(driver_event.to_dict()),
        callback=delivery_report,
    )
    producer.poll(0)


def run():
    producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS})
    log.info(f"Starting simulator at {SIMULATOR_SPEED}x speed")

    with open(NYC_TAXI_CSV, newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            simulate_trip(producer, row)
            if i % 1000 == 0:
                log.info(f"Simulated {i:,} trips...")

    producer.flush()
    log.info("Simulation complete.")


if __name__ == "__main__":
    run()