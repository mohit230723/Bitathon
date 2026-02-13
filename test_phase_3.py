import pandas as pd
import pytest
from pathlib import Path
import shutil
from data_pipeline import BitathonDataPipeline

def create_mock_claims_phase3(tmp_path):
    # Beneficiary: Patient A
    df_bene = pd.DataFrame({
        'DESYNPUF_ID': ['A'],
        'SP_CHRNKIDN': [1],
        'BENE_BIRTH_DT': ['19400101'],
        'BENE_SEX_IDENT_CD': [1],
        'BENE_RACE_CD': [1]
    })
    df_bene.to_csv(tmp_path / "DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv", index=False)
    
    # Pathway for Patient A:
    # 1. Jan 1: General Checkup (Dr. X) - Cost 100
    # 2. Feb 1: Lab Test (Dr. Y) - Cost 50
    # 3. Mar 1: Diagnosis of CKD (585.1) (Dr. Z) - Cost 200
    
    df_car = pd.DataFrame({
        'DESYNPUF_ID': ['A', 'A', 'A'],
        'CLM_FROM_DT': ['20080101', '20080201', '20080301'],
        'CLM_PMT_AMT': [100, 50, 200],
        'PRF_PHYSN_NPI_1': ['DOC_X', 'DOC_Y', 'DOC_Z'],
        'ICD9_DGNS_CD_1': ['V700', 'V726', '5851'] # Non-CKD, Non-CKD, CKD
    })
    df_car.to_csv(tmp_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20A.csv", index=False)
    
    # Empty others
    pd.DataFrame(columns=['DESYNPUF_ID', 'CLM_ADMSN_DT', 'CLM_PMT_AMT']).to_csv(tmp_path / "DE1_0_2008_to_2010_Inpatient_Claims_Sample_20.csv", index=False)
    pd.DataFrame(columns=['DESYNPUF_ID', 'CLM_FROM_DT', 'CLM_PMT_AMT']).to_csv(tmp_path / "DE1_0_2008_to_2010_Outpatient_Claims_Sample_20.csv", index=False)
    pd.DataFrame(columns=['DESYNPUF_ID', 'CLM_FROM_DT', 'CLM_PMT_AMT']).to_csv(tmp_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20B.csv", index=False)

def test_feature_engineering():
    test_dir = Path("test_data_phase3")
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(exist_ok=True)
    
    create_mock_claims_phase3(test_dir)
    
    pipeline = BitathonDataPipeline(str(test_dir))
    
    # Load and Construct
    pipeline.load_beneficiaries(years=[2008], sample_suffix="20")
    pipeline.filter_cohort()
    pipeline.load_claims('carrier', sample_suffix="20")
    pipeline.construct_pathway()
    
    # Engineer Features
    features = pipeline.engineer_features()
    
    print("\nResulting Features:")
    print(features.T)
    
    patient_a = features.loc['A']
    
    # Verification
    # 1. Total Visits: 3
    assert patient_a['TOTAL_VISITS'] == 3
    
    # 2. Unique Providers: 3 (X, Y, Z)
    assert patient_a['UNIQUE_PROVIDERS'] == 3
    
    # 3. CFI: 3/3 = 1.0
    assert patient_a['CARE_FRAGMENTATION_INDEX'] == 1.0
    
    # 4. Latency: Mar 1 - Jan 1 = 60 days (2008 is leap year = 31+29 = 60)
    # 2008-03-01 (#61) - 2008-01-01 (#1). Days = 60.
    assert patient_a['DIAGNOSTIC_LATENCY'] == 60
    
    # 5. Cost Slope
    # Days: 0, 31, 60
    # Costs: 100, 50, 200
    # CumCost: 100, 150, 350
    # Slope approx: (350-100)/60 ~ 4.16. Let's trust numpy but check sign.
    assert patient_a['COST_ACCUMULATION_RATE'] > 0
    
    # 6. Switching Velocity
    # Switches: X->Y (1), Y->Z (1). Total 2.
    # Days: 60.
    # Velocity: 2/60 = 0.0333
    assert abs(patient_a['PROVIDER_SWITCHING_VELOCITY'] - (2/60)) < 0.001
    
    print("Test Passed: Feature Engineering verified.")
    shutil.rmtree(test_dir)

if __name__ == "__main__":
    test_feature_engineering()
