import pandas as pd

df = pd.read_csv("/Users/hammadfazal/Desktop/Main.py/fifa_players.csv")

print(f"Rows: {len(df)}")
print(f"Columns: {len(df.columns)}")
print("\nColumn names:")
for i, col in enumerate(df.columns):
    print(f"  {i+1}. {col}")