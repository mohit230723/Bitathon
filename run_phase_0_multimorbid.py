from data_pipeline import BitathonDataPipeline
import pandas as pd
import logging

def main():
    # Configure path
    DATA_DIR = "C:/Users/Susmita Pradhan/Desktop/data"
    
    print(f"Initializing pipeline for Multimorbid Cohort (CKD + HF + Diabetes)...")
    pipeline = BitathonDataPipeline(DATA_DIR)
    
    print("Step 1: Loading Beneficiary Data (2008-2010)...")
    pipeline.load_beneficiaries(sample_suffix="20")
    
    # Define "Tri-Morbid" conditions
    # SP_CHRNKIDN: 1=Yes
    # SP_CHF: 1=Yes
    # SP_DIABETES: 1=Yes
    conditions = {
        "SP_CHRNKIDN": 1,
        "SP_CHF": 1,
        "SP_DIABETES": 1
    }
    
    print(f"Step 2: Filtering for conditions: {conditions}...")
    cohort = pipeline.filter_cohort(conditions)
    
    if cohort.empty:
        print("CRITICAL: No patients met the multimorbidity criteria. Check data or relax constraints.")
        return

    stats = pipeline.get_cohort_stats()
    print("\n--- Cohort Definition Complete ---")
    print("Multimorbid Cohort Statistics:")
    for k, v in stats.items():
        print(f"{k}: {v}")
        
    # Save the Multimorbid Cohort ID list
    cohort_ids = cohort['DESYNPUF_ID'].unique()
    id_df = pd.DataFrame(cohort_ids, columns=['DESYNPUF_ID'])
    
    outfile = "multimorbid_cohort_ids.csv"
    id_df.to_csv(outfile, index=False)
    print(f"Saved {len(cohort_ids)} unique Patient IDs to '{outfile}'")

if __name__ == "__main__":
    main()
