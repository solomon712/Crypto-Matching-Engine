# ⚡ Crypto Matching Engine

**Author:** Solomon Bhaskar  
**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, AsyncIO, WebSockets  

---

## 🎯 Overview
This project is a **prototype cryptocurrency exchange backend** built with **FastAPI**.  
It supports real-time **order matching** with concurrency and asynchronous architecture for high performance.  

The system handles:  
- Limit Orders  
- Market Orders  
- IOC (Immediate-Or-Cancel) Orders  
- FOK (Fill-Or-Kill) Orders  
- Stop Orders (trigger-based)  
- WebSocket live feeds for market data & trades  

---

## 🛠️ Tech Highlights
- **FastAPI** → REST + WebSocket APIs  
- **SQLAlchemy ORM** → Persistent storage (SQLite)  
- **AsyncIO + Threading** → Non-blocking concurrency  
- **Benchmarking** → Tested with 10k orders, 390+ orders/sec throughput  

---

## 🚀 Run the Project

### 1️⃣ Setup Environment

python -m venv venv



2️⃣ Start Server

uvicorn main:app --reload

Server runs at: http://127.0.0.1:8000

📊 API Examples
Submit Limit Order
POST /submit_order
{
 "symbol": "BTC-USDT",
 "order_type": "limit",
 "side": "buy",
 "quantity": 1.0,
 "price": 30000.0
}

Market Data (WebSocket)
ws://127.0.0.1:8000/ws/market_data

Trade Feed (WebSocket)
ws://127.0.0.1:8000/ws/trade_feed


📈 Benchmark

Example run:

Submitted 10000 orders in 25.41 sec
Throughput: 393.42 orders/sec


✨ Key Features

Price-Time Priority Matching

Limit, Market, IOC, FOK, Stop Orders

Persistent DB storage

Real-time WebSocket feeds

High-throughput benchmarked performance
venv\Scripts\activate
pip install -r requirements.txt
