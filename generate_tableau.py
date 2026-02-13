import pandas as pd
from data_pipeline import BitathonDataPipeline

def main():
    print("Loading labeled features...")
    df = pd.read_csv("patient_features_labeled.csv")
    
    # We want a file that is easy to visualize in Tableau.
    # Columns: ID, Cost, Inefficiency (Label), Switching Velocity, Latency, CFI, Age, Sex.
    
    # Reload Age/Sex/Race from Pipeline if not in features
    # (Phase 3 output had Sex/Race, Phase 5 run loaded Age but maybe didn't save it to CSV)
    
    pipeline = BitathonDataPipeline("C:/Users/Susmita Pradhan/Desktop/data")
    pipeline.load_beneficiaries(years=[2008], sample_suffix="20")
    
    bene_df = pipeline.beneficiary_data[['DESYNPUF_ID', 'BENE_BIRTH_DT', 'BENE_SEX_IDENT_CD', 'BENE_RACE_CD']].drop_duplicates('DESYNPUF_ID')
    bene_df['BENE_BIRTH_DT'] = pd.to_datetime(bene_df['BENE_BIRTH_DT'], format='%Y%m%d', errors='coerce')
    bene_df['AGE_2010'] = 2010 - bene_df['BENE_BIRTH_DT'].dt.year
    
    # Map Codes to Text for Tableau
    sex_map = {1: 'Male', 2: 'Female'}
    race_map = {1: 'White', 2: 'Black', 3: 'Other', 5: 'Hispanic'} # Approx CMS mapping
    
    bene_df['SEX'] = bene_df['BENE_SEX_IDENT_CD'].map(sex_map)
    bene_df['RACE'] = bene_df['BENE_RACE_CD'].map(race_map).fillna('Unknown')
    
    # Merge
    tableau_df = df.merge(bene_df[['DESYNPUF_ID', 'AGE_2010', 'SEX', 'RACE']], on='DESYNPUF_ID', how='left')
    
    # Clean up for User
    final_cols = [
        'DESYNPUF_ID', 'IS_INEFFICIENT', 'INEFFICIENCY_SCORE', 
        'TOTAL_COST', 'CARE_FRAGMENTATION_INDEX', 
        'PROVIDER_SWITCHING_VELOCITY', 'DIAGNOSTIC_LATENCY',
        'TOTAL_VISITS', 'UNIQUE_PROVIDERS',
        'AGE_2010', 'SEX', 'RACE'
    ]
    
    # Save
    dataset_name = "tableau_start_bitathon.csv"
    tableau_df[final_cols].to_csv(dataset_name, index=False)
    print(f"Generated {dataset_name} with {len(tableau_df)} rows.")

if __name__ == "__main__":
    main()
