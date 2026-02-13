import pandas as pd
import pytest
from pathlib import Path
import shutil
from data_pipeline import BitathonDataPipeline

def create_mock_claims(tmp_path):
    # Beneficiary: Patient A (CKD), Patient B (CKD)
    # We need to create the files that 'load_beneficiaries' expects to set up the cohort
    df_bene = pd.DataFrame({
        'DESYNPUF_ID': ['A', 'B'],
        'SP_CHRNKIDN': [1, 1],
        'BENE_BIRTH_DT': ['19400101', '19500101']
    })
    df_bene.to_csv(tmp_path / "DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv", index=False)
    
    # Inpatient Claim for A: Jan 1, 2008
    df_inp = pd.DataFrame({
        'DESYNPUF_ID': ['A'],
        'CLM_ADMSN_DT': ['20080101'],
        'CLM_PMT_AMT': [1000],
        'PRVDR_NUM': ['HOSP1']
    })
    df_inp.to_csv(tmp_path / "DE1_0_2008_to_2010_Inpatient_Claims_Sample_20.csv", index=False)
    
    # Outpatient Claim for A: Feb 1, 2008
    df_out = pd.DataFrame({
        'DESYNPUF_ID': ['A'],
        'CLM_FROM_DT': ['20080201'],
        'CLM_PMT_AMT': [100],
        'PRVDR_NUM': ['CLINIC1']
    })
    df_out.to_csv(tmp_path / "DE1_0_2008_to_2010_Outpatient_Claims_Sample_20.csv", index=False)
    
    # Carrier Claim for A: Jan 15, 2008 (Between Inpatient and Outpatient)
    df_car = pd.DataFrame({
        'DESYNPUF_ID': ['A'],
        'CLM_FROM_DT': ['20080115'],
        'CLM_PMT_AMT': [50],
        'PRF_PHYSN_NPI_1': ['DOC1']
    })
    df_car.to_csv(tmp_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20A.csv", index=False)
    
    # Empty Carrier B file
    df_car_b = pd.DataFrame(columns=['DESYNPUF_ID', 'CLM_FROM_DT', 'CLM_PMT_AMT'])
    df_car_b.to_csv(tmp_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20B.csv", index=False)

def test_pathway_logic():
    test_dir = Path("test_data_phase2")
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(exist_ok=True)
    
    create_mock_claims(test_dir)
    
    pipeline = BitathonDataPipeline(str(test_dir))
    
    # 1. Load Cohort
    pipeline.load_beneficiaries(years=[2008], sample_suffix="20")
    pipeline.filter_cohort()
    
    # 2. Load Claims
    pipeline.load_claims('inpatient', sample_suffix="20")
    pipeline.load_claims('outpatient', sample_suffix="20")
    pipeline.load_claims('carrier', sample_suffix="20")
    
    # 3. Construct Pathway
    pathway = pipeline.construct_pathway()
    
    print("\nResulting Pathway:")
    print(pathway[['DESYNPUF_ID', 'EVENT_DATE', 'TYPE', 'COST']])
    
    # Verify Order: Jan 1 (Inpatient) -> Jan 15 (Carrier) -> Feb 1 (Outpatient)
    events = pathway[pathway['DESYNPUF_ID'] == 'A']
    assert len(events) == 3
    assert events.iloc[0]['TYPE'] == 'INPATIENT'
    assert events.iloc[1]['TYPE'] == 'CARRIER_A'
    assert events.iloc[2]['TYPE'] == 'OUTPATIENT'
    
    print("Test Passed: Pathway Sorting verified.")
    shutil.rmtree(test_dir)

if __name__ == "__main__":
    test_pathway_logic()
