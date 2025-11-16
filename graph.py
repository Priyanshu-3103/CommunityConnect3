import sqlite3
import matplotlib.pyplot as plt

# --------------------------------------
# 1. Connect to your existing database
# --------------------------------------
conn = sqlite3.connect("village.db")
cur = conn.cursor()

# --------------------------------------
# 2. Fetch area-wise villager count
# --------------------------------------
cur.execute("SELECT area, COUNT(*) FROM villagers GROUP BY area")
data = cur.fetchall()

conn.close()

# --------------------------------------
# 3. Separate data into two lists
# --------------------------------------
areas = [row[0] for row in data]
counts = [row[1] for row in data]

print("Areas:", areas)
print("Counts:", counts)

# --------------------------------------
# 4. Plot Bar Graph
# --------------------------------------
plt.figure(figsize=(8, 5))
plt.bar(areas, counts)

plt.xlabel("Area / Street")
plt.ylabel("Number of Registered Villagers")
plt.title("Area-wise Villager Distribution")
plt.xticks(rotation=45)

# --------------------------------------
# 5. Save the graph as an image
# --------------------------------------
plt.tight_layout()
plt.savefig("area_distribution.png", dpi=300)
plt.show()

print("Bar graph saved as area_distribution.png")
