# ============================================================
# tools.py — Công cụ cho các AI Agents
# Mỗi tool = 1 hành động cụ thể agent có thể làm
# ============================================================

import json
import os
import psycopg2
from crewai.tools import tool
from confluent_kafka import Producer, Consumer, KafkaError
from dotenv import load_dotenv

load_dotenv()

# ── Kafka Producer Tool ──────────────────────────────────────
@tool("kafka_send")
def kafka_send_tool(message: str) -> str:
    """Gửi 1 message JSON vào Kafka topic trip-events.
    Input: JSON string chứa event data.
    Output: xác nhận đã gửi thành công hay thất bại.
    """
    try:
        producer = Producer({"bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")})
        producer.produce("trip-events", value=message.encode("utf-8"))
        producer.flush()
        return f"✅ Đã gửi message vào Kafka: {message[:80]}..."
    except Exception as e:
        return f"❌ Lỗi gửi Kafka: {str(e)}"


# ── Supabase Query Tool ──────────────────────────────────────
@tool("supabase_query")
def supabase_query_tool(sql: str) -> str:
    """Chạy SQL query trên Supabase và trả về kết quả.
    Input: câu SQL hợp lệ (SELECT only).
    Output: kết quả dạng string.
    """
    try:
        conn = psycopg2.connect(os.getenv("DATABASE_URL"))
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        conn.close()
        result = [dict(zip(cols, row)) for row in rows]
        return json.dumps(result, default=str)
    except Exception as e:
        return f"❌ Lỗi query: {str(e)}"


# ── Kafka Monitor Tool ───────────────────────────────────────
@tool("kafka_check")
def kafka_check_tool(topic: str) -> str:
    """Kiểm tra số lượng messages trong 1 Kafka topic.
    Input: tên topic (trip-events, payment-events, driver-events).
    Output: số messages hiện có trong topic.
    """
    try:
        from confluent_kafka.admin import AdminClient
        admin = AdminClient({"bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")})
        topics = admin.list_topics(timeout=5)
        if topic in topics.topics:
            partitions = topics.topics[topic].partitions
            return f"✅ Topic '{topic}' có {len(partitions)} partition(s) đang hoạt động"
        return f"❌ Topic '{topic}' không tồn tại"
    except Exception as e:
        return f"❌ Lỗi kiểm tra Kafka: {str(e)}"