import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv("amazon_headphones.csv")

# Clean
df = df.drop_duplicates(subset="asin")
df["price"] = pd.to_numeric(df["price"], errors="coerce")
df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

df = df.dropna(subset=["price", "rating"])

# Basic stats
print("\n=== BASIC STATS ===")
print(df[["price", "rating"]].describe())

# Correlation
corr = df["price"].corr(df["rating"])
print(f"\nCorrelation (price vs rating): {corr:.3f}")

# -------------------------
# GRAPH 1: Scatter plot
# -------------------------
plt.figure()
plt.scatter(df["price"], df["rating"])
plt.xlabel("Price ($)")
plt.ylabel("Rating")
plt.title("Price vs Rating")
plt.savefig("scatter_price_vs_rating.png")
plt.close()

# -------------------------
# GRAPH 2: Binned averages
# -------------------------
df["price_bin"] = pd.cut(df["price"], bins=5)

avg_rating = df.groupby("price_bin")["rating"].mean()

print("\n=== AVG RATING BY PRICE BIN ===")
print(avg_rating)

avg_rating.plot(kind="bar")
plt.xlabel("Price Range")
plt.ylabel("Average Rating")
plt.title("Average Rating by Price Range")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("avg_rating_by_price.png")
plt.close()

print("\nDone. Graphs saved.")