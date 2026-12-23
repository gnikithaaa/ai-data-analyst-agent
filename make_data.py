import random
import pandas as pd

random.seed(42)
prices = {"Laptop": 55000, "Monitor": 9000, "Keyboard": 1200, "Mouse": 500}
cities = ["Hyderabad", "Bangalore", "Chennai", "Pune"]
rows = []
for i in range(500):
    product = random.choice(list(prices))
    city = random.choice(cities)
    city = random.choice([city, city, city.lower(), city.upper() + " "])
    qty = "" if i % 25 == 0 else random.randint(1, 10)
    date = f"2026-{random.randint(1, 6):02d}-{random.randint(1, 28):02d}"
    rows.append([date, product, city, qty, prices[product]])

pd.DataFrame(rows, columns=["date", "product", "city", "quantity", "price"]).to_csv("sales.csv", index=False)
print("sales.csv created:", len(rows), "rows")