import pandas as pd
import matplotlib.pyplot as plt

# Load dataset
df = pd.read_csv("data/raw/kc1.csv")

# Convert target to integer
df["defects"] = df["defects"].astype(int)

# Calculate average LOC for each defect class
loc_average = df.groupby("defects")["loc"].mean()

print("Average LOC:")
print(loc_average)

# Plot
plt.bar(["Non-defective", "Defective"], loc_average)

plt.title("Average Lines of Code by Defect Status")
plt.xlabel("Defect Status")
plt.ylabel("Average Lines of Code")

plt.show()