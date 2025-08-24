import requests
import random
import time
import threading

API_URL = "http://127.0.0.1:8000/submit_order"
SYMBOL = "BTC-USDT"

# Generate random order payload
def random_order():
    order_type = random.choice(["market", "limit", "ioc", "fok"])
    side = random.choice(["buy", "sell"])
    quantity = round(random.uniform(0.01, 5), 4)
    price = round(random.uniform(29500, 30500), 2)
    
    payload = {
        "symbol": SYMBOL,
        "order_type": order_type,
        "side": side,
        "quantity": quantity,
    }
    if order_type != "market":
        payload["price"] = price
    else:
        payload["price"] = None  # to avoid schema validation error on Pydantic

    return payload

# Worker thread function
def worker(n_orders):
    for _ in range(n_orders):
        payload = random_order()
        try:
            response = requests.post(API_URL, json=payload, timeout=2)
            if response.status_code != 200:
                print(f"Failed: {response.status_code}, {response.text}")
        except Exception as e:
            print(f"Exception: {e}")

# Main benchmark function
def run_benchmark(total_orders=10000, threads=10):
    orders_per_thread = total_orders // threads
    start = time.time()

    thread_list = []
    for _ in range(threads):
        t = threading.Thread(target=worker, args=(orders_per_thread,))
        thread_list.append(t)
        t.start()

    for t in thread_list:
        t.join()

    end = time.time()
    duration = end - start
    print(f"Submitted {total_orders} orders in {duration:.2f} sec")
    print(f"Throughput: {total_orders/duration:.2f} orders/sec")

if __name__ == "__main__":
    run_benchmark(total_orders=10000, threads=10)
