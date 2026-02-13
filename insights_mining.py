import pandas as pd
import numpy as np

def main():
    print("Loading labeled features...")
    df = pd.read_csv("patient_features_labeled.csv")
    
    # 1. Cost vs Fragmentation
    # Compare Cost of High CFI vs Low CFI (Median split)
    median_cfi = df['CARE_FRAGMENTATION_INDEX'].median()
    high_cfi = df[df['CARE_FRAGMENTATION_INDEX'] > median_cfi]
    low_cfi = df[df['CARE_FRAGMENTATION_INDEX'] <= median_cfi]
    
    cost_high = high_cfi['TOTAL_COST'].mean()
    cost_low = low_cfi['TOTAL_COST'].mean()
    diff_pct = ((cost_high - cost_low) / cost_low) * 100
    
    print(f"\n--- Insight 1: Fragmentation Cost ---")
    print(f"Median CFI: {median_cfi:.2f}")
    print(f"Avg Cost (High Fragmentation): ${cost_high:.2f}")
    print(f"Avg Cost (Low Fragmentation): ${cost_low:.2f}")
    print(f"Impact: High fragmentation patients cost {diff_pct:.1f}% MORE.")
    
    # 2. Cost vs Switching Velocity
    # Compare Patients with > 0 switches vs 0 switches
    switchers = df[df['PROVIDER_SWITCHING_VELOCITY'] > 0]
    loyalists = df[df['PROVIDER_SWITCHING_VELOCITY'] == 0]
    
    cost_switch = switchers['TOTAL_COST'].mean()
    cost_loyal = loyalists['TOTAL_COST'].mean()
    diff_switch = ((cost_switch - cost_loyal) / cost_loyal) * 100
    
    print(f"\n--- Insight 2: Doctor Shopping ---")
    print(f"Avg Cost (Switchers): ${cost_switch:.2f}")
    print(f"Avg Cost (Loyalists): ${cost_loyal:.2f}")
    print(f"Impact: Patients who switch doctors cost {diff_switch:.1f}% MORE.")
    
    # 3. Latency Impact
    # Compare Cost of Late Diagnosis vs Early (Top 25% Latency vs Bottom 25%)
    # Only for those with positive latency (exclude 0/-1)
    diagnosed = df[df['DIAGNOSTIC_LATENCY'] > 0]
    p75 = diagnosed['DIAGNOSTIC_LATENCY'].quantile(0.75)
    p25 = diagnosed['DIAGNOSTIC_LATENCY'].quantile(0.25)
    
    late = diagnosed[diagnosed['DIAGNOSTIC_LATENCY'] >= p75]
    early = diagnosed[diagnosed['DIAGNOSTIC_LATENCY'] <= p25]
    
    cost_late = late['TOTAL_COST'].mean()
    cost_early = early['TOTAL_COST'].mean()
    diff_late = ((cost_late - cost_early) / cost_early) * 100
    
    print(f"\n--- Insight 3: Delayed Diagnosis ---")
    print(f"High Latency Threshold: > {p75} days")
    print(f"Low Latency Threshold: < {p25} days")
    print(f"Avg Cost (Late Diagnosis): ${cost_late:.2f}")
    print(f"Avg Cost (Early Diagnosis): ${cost_early:.2f}")
    print(f"Impact: Delayed diagnosis increases cost by {diff_late:.1f}%.")

if __name__ == "__main__":
    main()
