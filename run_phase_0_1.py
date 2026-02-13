from data_pipeline import BitathonDataPipeline
import shutil
import logging

def main():
    # Configure path
    DATA_DIR = "C:/Users/Susmita Pradhan/Desktop/data"
    
    print(f"Initializing pipeline with data from: {DATA_DIR}")
    pipeline = BitathonDataPipeline(DATA_DIR)
    
    print("Step 1: Loading Beneficiary Data (2008-2010)...")
    pipeline.load_beneficiaries(sample_suffix="20")
    
    print("Step 2: Filtering for CKD Cohort (SP_CHRNKIDN == 1)...")
    cohort = pipeline.filter_cohort()
    
    stats = pipeline.get_cohort_stats()
    print("\n--- Phase 0 & 1 Complete ---")
    print("Cohort Statistics:")
    for k, v in stats.items():
        print(f"{k}: {v}")
        
    # Save the Golden Cohort ID list for next phases
    # We might want to save the whole dataframe or just the IDs
    # For now, let's just save the IDs to a CSV for quick reference
    cohort_ids = cohort['DESYNPUF_ID'].unique()
    id_df = pd.DataFrame(cohort_ids, columns=['DESYNPUF_ID'])
    id_df.to_csv("golden_cohort_ids.csv", index=False)
    print(f"Saved {len(cohort_ids)} unique Patient IDs to 'golden_cohort_ids.csv'")

if __name__ == "__main__":
    import pandas as pd
    main()
