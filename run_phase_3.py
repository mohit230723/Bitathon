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
    
    # Reload Cohort
    print("Step 1: Reloading Cohort...")
    pipeline.load_beneficiaries(sample_suffix="20")
    pipeline.filter_cohort()
    
    # Reload Claims (Need to reload to get DIAGNOSIS_CODE if previous run didn't have it)
    print("Step 2: Reloading Claims with Diagnosis Codes...")
    pipeline.load_claims('inpatient', sample_suffix="20")
    pipeline.load_claims('outpatient', sample_suffix="20")
    pipeline.load_claims('carrier', sample_suffix="20")
    
    print("Step 3: Constructing Patient Pathways...")
    pathway = pipeline.construct_pathway()
    
    # Export Pathway with Diagnosis
    print("Saving enriched pathways...")
    pathway.to_pickle("patient_pathways_enriched.pkl")
    
    # Feature Engineering
    print("Step 4: Engineering Advanced Features...")
    features = pipeline.engineer_features()
    
    print("\nFeature Engineering Complete.")
    print(f"Generated features for {len(features)} patients.")
    print(features.head())
    
    # Export Features
    output_file = "patient_features_phase3.csv"
    print(f"Saving features to {output_file}...")
    features.to_csv(output_file)
    
    elapsed = time.time() - start_time
    print(f"Phase 3 Complete in {elapsed:.2f} seconds.")

if __name__ == "__main__":
    main()
