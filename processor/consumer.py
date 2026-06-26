# ============================================================
# consumer.py — Đọc events từ Kafka, ghi vào Supabase
# ============================================================

import json        # Parse JSON string từ Kafka thành Python dict
import logging     # Ghi log ra terminal để theo dõi tiến trình
import os          # Đọc biến môi trường (DATABASE_URL)

import psycopg2                              # Driver kết nối Python → PostgreSQL/Supabase
from confluent_kafka import Consumer, KafkaError  # Kafka consumer + xử lý lỗi
from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPICS
from dotenv import load_dotenv

# Đọc file .env vào memory (DATABASE_URL, KAFKA_BOOTSTRAP_SERVERS...)
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def get_db_connection():
    # Đọc DATABASE_URL từ .env và tạo kết nối đến Supabase
    # Tách thành function riêng để dễ tái sử dụng
    return psycopg2.connect(os.getenv("DATABASE_URL"))


def handle_trip_event(cursor, event: dict):
    # Chỉ lưu khi chuyến xe HOÀN THÀNH — không lưu trạng thái trung gian
    # (requested, driver_assigned, started đều bỏ qua)
    if event["status"] == "completed":
        cursor.execute("""
            INSERT INTO fact_trips (
                trip_id, driver_id, rider_id, pickup_zone, dropoff_zone,
                fare_amount, distance_miles, passenger_count, completed_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (trip_id) DO NOTHING;
            -- ON CONFLICT: nếu trip_id đã tồn tại thì bỏ qua, tránh duplicate
        """, (
            event["trip_id"], event["driver_id"], event["rider_id"],
            event["pickup_zone"], event["dropoff_zone"], event["fare_amount"],
            event["distance_miles"], event["passenger_count"], event["timestamp"]
        ))


def handle_payment_event(cursor, event: dict):
    # Lưu mọi payment event — mỗi chuyến xe có đúng 1 payment
    # %s là placeholder, psycopg2 tự escape để tránh SQL injection
    cursor.execute("""
        INSERT INTO fact_payments (trip_id, payment_method, amount, tip, total, paid_at)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (
        event["trip_id"], event["method"], event["amount"],
        event["tip"], event["total"], event["timestamp"]
    ))


def run():
    consumer = Consumer({
        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
        # group.id: Kafka dùng ID này để nhớ "đã đọc đến đâu"
        # Nếu consumer restart, nó tiếp tục từ chỗ dừng chứ không đọc lại từ đầu
        "group.id": "grab-analytics-processor",
        # earliest: nếu chưa có lịch sử đọc, bắt đầu từ message đầu tiên trong topic
        "auto.offset.reset": "earliest",
    })

    # Subscribe vào cả 3 topics: trip-events, payment-events, driver-events
    consumer.subscribe(list(KAFKA_TOPICS.values()))

    conn = get_db_connection()
    cursor = conn.cursor()
    log.info("Consumer started — listening to all topics...")

    try:
        while True:
            # Poll Kafka mỗi 1 giây — hỏi "có message mới không?"
            msg = consumer.poll(timeout=1.0)

            if msg is None:
                # Không có message mới → hỏi lại
                continue

            if msg.error():
                # _PARTITION_EOF không phải lỗi thật — chỉ báo "đã đọc hết partition"
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    log.error(msg.error())
                continue

            topic = msg.topic()
            # Parse JSON string → Python dict
            event = json.loads(msg.value())

            if topic == KAFKA_TOPICS["trips"]:
                handle_trip_event(cursor, event)
            elif topic == KAFKA_TOPICS["payments"]:
                handle_payment_event(cursor, event)

            # Commit sau mỗi message — nếu crash chỉ mất tối đa 1 message
            conn.commit()

    except KeyboardInterrupt:
        log.info("Shutting down.")
    finally:
        # Luôn đóng kết nối dù thoát bình thường hay lỗi — tránh memory leak
        consumer.close()
        conn.close()


if __name__ == "__main__":
    run()