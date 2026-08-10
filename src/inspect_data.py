import pandas as pd

file_path = "data/raw/kc1.csv"

df = pd.read_csv(file_path)

print("Dataset shape:")
print(df.shape)

print("\nColumn names:")
print(df.columns.tolist())

print("\nFirst 5 rows:")
print(df.head())

print("\nDataset information:")
print(df.info())

print("\nMissing values:")
print(df.isnull().sum())

print("\nDefect distribution:")
print(df["defects"].value_counts())

print("\nDefect percentage:")
print(df["defects"].value_counts(normalize=True) * 100)