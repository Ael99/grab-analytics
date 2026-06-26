\# grab-analytics



Real-time ride-hailing analytics platform với AI Agent tự động phân tích data và tạo báo cáo.



\## Architecture



NYC Taxi CSV → Python Simulator → Kafka → Stream Processor → Supabase → AI Agent → Dashboard + PPTX



\## Stack



| Layer | Tech |

|-------|------|

| Event streaming | Apache Kafka (Docker) |

| Simulator | Python + confluent-kafka |

| Database | Supabase (PostgreSQL) |

| AI Agent | CrewAI + Llama 3.3 (OpenRouter) |

| Output | HTML Dashboard + PowerPoint |



\## Quick Start



\### 1. Clone và setup



```bash

git clone https://github.com/YOUR\_USERNAME/grab-analytics

cd grab-analytics

pip install -r requirements.txt

cp .env.example .env

\# Điền thông tin vào .env

```



\### 2. Spin up Kafka



```bash

docker compose up -d

```



\### 3. Download NYC Taxi data



```bash

mkdir data

\# Tải từ https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

\# Lưu vào data/nyc\_taxi.csv

```



\### 4. Chạy pipeline



```bash

\# Terminal 1: Simulator

python -m simulator.producer



\# Terminal 2: Consumer

python -m processor.consumer

```



\### 5. Chạy AI Agent phân tích



```bash

\# Phân tích toàn diện (mặc định)

python -m agents.analyst



\# Phân tích theo yêu cầu cụ thể

python -m agents.analyst "Phân tích doanh thu theo zone và payment method"

```



Kết quả xuất ra thư mục `output/`:

\- `dashboard.html` — Interactive dashboard

\- `report.pptx` — Story telling PowerPoint



\## Project Structure

grab-analytics/

├── agents/

│   └── analyst.py       # AI Agent: query → analyze → generate files

├── simulator/

│   ├── producer.py      # Reads NYC Taxi CSV, sends Kafka events

│   └── event\_schemas.py # Event dataclasses

├── processor/

│   └── consumer.py      # Reads Kafka, writes to Supabase

├── docker-compose.yml   # Kafka + Zookeeper

├── config.py            # Shared config

├── .env.example         # Environment variables template

└── requirements.txt



\## Environment Variables



Copy `.env.example` thành `.env` và điền:



| Variable | Description |

|----------|-------------|

| `KAFKA\_BOOTSTRAP\_SERVERS` | Kafka address (default: localhost:9092) |

| `DATABASE\_URL` | Supabase PostgreSQL connection string |

| `OPENROUTER\_API\_KEY` | OpenRouter API key (free at openrouter.ai) |

| `NYC\_TAXI\_CSV` | Path to NYC Taxi CSV file |

