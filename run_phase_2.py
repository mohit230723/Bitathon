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
    
    # Load Beneficiaries briefly to establish cohort
    # Ideally we could just load the IDs from the CSV we saved, 
    # but the pipeline class currently requires load_beneficiaries to set self.cohort.
    # Let's modify the pipeline or just reload quickly.
    # For now, we'll reload. In a production system, we'd serialize the cohort object.
    
    print("Step 1: Reloading Cohort (Optimization: Filtering immediately)...")
    # Quick reload strategy: Load beneficiaries again. 
    # Since we know the IDs, we could optimize this, but let's stick to the robust path.
    pipeline.load_beneficiaries(sample_suffix="20")
    pipeline.filter_cohort()
    
    print(f"Cohort ready: {len(pipeline.cohort)} patients.")
    
    print("Step 2: Loading Inpatient Claims...")
    pipeline.load_claims('inpatient', sample_suffix="20")
    
    print("Step 3: Loading Outpatient Claims...")
    pipeline.load_claims('outpatient', sample_suffix="20")
    
    print("Step 4: Loading Carrier Claims (A & B)...")
    pipeline.load_claims('carrier', sample_suffix="20")
    
    print("Step 5: Constructing Patient Pathways...")
    pathway = pipeline.construct_pathway()
    
    print(f"Pathways constructed. Total Events: {len(pathway)}")
    print(pathway.head(10)[['DESYNPUF_ID', 'EVENT_DATE', 'TYPE', 'COST']])
    
    # Export
    output_file = "patient_pathways.pkl"
    print(f"Saving to {output_file}...")
    pathway.to_pickle(output_file)
    # Also save a sample CSV for the user to look at
    pathway.head(1000).to_csv("patient_pathways_sample.csv", index=False)
    
    elapsed = time.time() - start_time
    print(f"Phase 2 Complete in {elapsed:.2f} seconds.")

if __name__ == "__main__":
    main()
