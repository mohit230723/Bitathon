from model_pipeline import InefficiencyModel
import pandas as pd
from data_pipeline import BitathonDataPipeline
import time

def main():
    start_time = time.time()
    
    # Load Labeled Features
    print("Loading labeled features...")
    df = pd.read_csv("patient_features_labeled.csv")
    
    # Optional: Merge Age if not present
    # We can fetch it via pipeline from the beneficiary file
    print("Fetching Age information...")
    pipeline = BitathonDataPipeline("C:/Users/Susmita Pradhan/Desktop/data")
    pipeline.load_beneficiaries(years=[2008], sample_suffix="20") # Load 2008 to get DOB
    
    # Calculate Age (approx based on 2010)
    bene_df = pipeline.beneficiary_data[['DESYNPUF_ID', 'BENE_BIRTH_DT']].drop_duplicates('DESYNPUF_ID')
    bene_df['BENE_BIRTH_DT'] = pd.to_datetime(bene_df['BENE_BIRTH_DT'], format='%Y%m%d', errors='coerce')
    bene_df['AGE'] = 2010 - bene_df['BENE_BIRTH_DT'].dt.year
    
    # Merge
    df = df.merge(bene_df[['DESYNPUF_ID', 'AGE']], on='DESYNPUF_ID', how='left')
    
    # Train Model
    print("Initializing Model...")
    model = InefficiencyModel()
    
    # Prepare
    model.prepare_data(df, include_age=True)
    
    # Train
    model.train()
    
    elapsed = time.time() - start_time
    print(f"Phase 5 Complete in {elapsed:.2f} seconds.")

if __name__ == "__main__":
    main()
