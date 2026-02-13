from data_pipeline import BitathonDataPipeline
import pandas as pd
import logging
import time

def main():
    start_time = time.time()
    
    # Configure path
    DATA_DIR = "C:/Users/Susmita Pradhan/Desktop/data"
    
    print(f"Initializing pipeline with data from: {DATA_DIR}")
    pipeline = BitathonDataPipeline(DATA_DIR)
    
    print("Step 1: Reloading Cohort (Multimorbid: CKD + HF + Diabetes)...")
    pipeline.load_beneficiaries(sample_suffix="20")
    
    conditions = {
        "SP_CHRNKIDN": 1,
        "SP_CHF": 1,
        "SP_DIABETES": 1
    }
    pipeline.filter_cohort(conditions)
    
    # Reload Claims
    print("Step 2: Reloading Claims...")
    pipeline.load_claims('inpatient', sample_suffix="20")
    pipeline.load_claims('outpatient', sample_suffix="20")
    pipeline.load_claims('carrier', sample_suffix="20")
    
    print("Step 3: Constructing Patient Pathways...")
    pathway = pipeline.construct_pathway()
    
    # Feature Engineering (Now includes TOTAL_COST)
    print("Step 4: Engineering Advanced Features...")
    features = pipeline.engineer_features()
    
    # Labeling
    print("Step 5: Defining Inefficiency Label...")
    labeled_features = pipeline.define_inefficiency_label(features)
    
    print("\n--- Phase 3 & 4 Complete ---")
    print(f"Total Patients: {len(labeled_features)}")
    print(f"Inefficient Count: {labeled_features['IS_INEFFICIENT'].sum()}")
    print(labeled_features.head())
    
    # Export
    output_file = "patient_features_labeled.csv"
    print(f"Saving labeled dataset to {output_file}...")
    labeled_features.to_csv(output_file)
    
    # Save a correlation matrix to verify
    corr = labeled_features[['IS_INEFFICIENT', 'TOTAL_COST', 'CARE_FRAGMENTATION_INDEX', 'DIAGNOSTIC_LATENCY']].corr()
    print("\nCorrelation with Target:")
    print(corr['IS_INEFFICIENT'])
    
    elapsed = time.time() - start_time
    print(f"Total Time: {elapsed:.2f} seconds.")

if __name__ == "__main__":
    main()
