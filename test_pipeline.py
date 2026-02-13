import pandas as pd
import pytest
import os
from pathlib import Path
from data_pipeline import BitathonDataPipeline

# Mock data creation
def create_mock_data(tmp_path):
    # Year 2008: Patient A (No CKD), Patient B (CKD)
    df_2008 = pd.DataFrame({
        'DESYNPUF_ID': ['A', 'B'],
        'SP_CHRNKIDN': [2, 1],
        'BENE_BIRTH_DT': ['19400101', '19500101']
    })
    
    # Year 2009: Patient A (CKD - Newly Diagnosed), Patient B (CKD)
    df_2009 = pd.DataFrame({
        'DESYNPUF_ID': ['A', 'B'],
        'SP_CHRNKIDN': [1, 1],
        'BENE_BIRTH_DT': ['19400101', '19500101']
    })
    
    # Year 2010: Patient A (CKD), Patient B (CKD), Patient C (No CKD)
    df_2010 = pd.DataFrame({
        'DESYNPUF_ID': ['A', 'B', 'C'],
        'SP_CHRNKIDN': [1, 1, 2],
        'BENE_BIRTH_DT': ['19400101', '19500101', '19600101']
    })
    
    df_2008.to_csv(tmp_path / "DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv", index=False)
    df_2009.to_csv(tmp_path / "DE1_0_2009_Beneficiary_Summary_File_Sample_20.csv", index=False)
    df_2010.to_csv(tmp_path / "DE1_0_2010_Beneficiary_Summary_File_Sample_20.csv", index=False)

def test_pipeline_cohort_logic():
    # Setup
    test_dir = Path("test_data")
    test_dir.mkdir(exist_ok=True)
    create_mock_data(test_dir)
    
    pipeline = BitathonDataPipeline(str(test_dir))
    
    # 1. Load
    pipeline.load_beneficiaries(years=[2008, 2009, 2010], sample_suffix="20")
    assert len(pipeline.beneficiary_data) == 7 # 2 + 2 + 3
    
    # 2. Filter
    # Patient A: CKD in 2009, 2010 -> Should be in cohort
    # Patient B: CKD in all years -> Should be in cohort
    # Patient C: No CKD -> Should NOT be in cohort
    
    cohort = pipeline.filter_cohort()
    
    unique_patients = cohort['DESYNPUF_ID'].unique()
    assert 'A' in unique_patients
    assert 'B' in unique_patients
    assert 'C' not in unique_patients
    assert len(unique_patients) == 2
    
    print("Test Passed: Cohort Logic verified.")
    
    # Cleanup
    import shutil
    shutil.rmtree(test_dir)

if __name__ == "__main__":
    test_pipeline_cohort_logic()
