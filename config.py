import os
from dotenv import load_dotenv

load_dotenv()

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPICS = {
    "trips":    "trip-events",
    "payments": "payment-events",
    "drivers":  "driver-events",
}
SIMULATOR_SPEED = float(os.getenv("SIMULATOR_SPEED", "1.0"))
NYC_TAXI_CSV    = os.getenv("NYC_TAXI_CSV", "data/nyc_taxi.csv")