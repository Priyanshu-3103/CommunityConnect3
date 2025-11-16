import matplotlib.pyplot as plt

# Data for the metrics
metrics = [
    "Timely Updates",
    "Accuracy of Info",
    "Contamination Awareness",
    "Preparedness"
]

before = [25, 30, 20, 35]
after = [90, 85, 80, 92]

x = range(len(metrics))

plt.figure(figsize=(10, 6))

# Create side-by-side bars
plt.bar([i - 0.2 for i in x], before, width=0.4, label="Before")
plt.bar([i + 0.2 for i in x], after, width=0.4, label="After")

# Labels and formatting
plt.xticks(x, metrics, rotation=20)
plt.ylabel("Percentage (%)")
plt.title("Improvement in Access to Timely Information")
plt.legend()

plt.tight_layout()

# Save the graph as an image
plt.savefig("improvement_access_info.png", dpi=300)

plt.show()

print("Graph saved as improvement_access_info.png")
