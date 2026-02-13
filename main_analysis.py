import pandas as pd
import os

# Set working directory (optional, if needed, but absolute paths are used below)
# os.chdir("C:/Bitathon")

def convert_sas_date_num(date_num: pd.Series) -> pd.Series:
    """Converts numeric dates (YYYYMMDD) to datetime objects."""
    # Convert to string first, then to datetime
    return pd.to_datetime(date_num.astype(str), format='%Y%m%d', errors='coerce')

# --- Import Data ---

# Beneficiary Data
print("Loading Beneficiary Data...")
beneficiary = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv")
beneficiary2 = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2009_Beneficiary_Summary_File_Sample_20.csv")
beneficiary3 = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2010_Beneficiary_Summary_File_Sample_20.csv")

# Inpatient Data
print("Loading Inpatient Data...")
inpatient = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Inpatient_Claims_Sample_20.csv")

# Outpatient Data
print("Loading Outpatient Data...")
outpatient = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Outpatient_Claims_Sample_20.csv")

# Carrier Data
print("Loading Carrier Data...")
carrierA = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Carrier_Claims_Sample_20A.csv")
carrierB = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Carrier_Claims_Sample_20B.csv")

# Prescription Drug Events
print("Loading PDE Data...")
pde = pd.read_csv(r"C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Prescription_Drug_Events_Sample_20.csv")


# --- Combine Datasets ---

# mydata.beneficiary_all
beneficiary_all = pd.concat([beneficiary, beneficiary2, beneficiary3], ignore_index=True)

# mydata.carrier_all
carrier_all = pd.concat([carrierA, carrierB], ignore_index=True)


# --- Data Cleaning & Feature Engineering ---

# mydata.inpatient_clean
inpatient_clean = inpatient.copy()
inpatient_clean['ADMIT_DATE'] = convert_sas_date_num(inpatient_clean['CLM_ADMSN_DT'])
inpatient_clean['DISCH_DATE'] = convert_sas_date_num(inpatient_clean['CLM_DSCHRG_DT'])
inpatient_clean['LOS'] = (inpatient_clean['DISCH_DATE'] - inpatient_clean['ADMIT_DATE']).dt.days
inpatient_clean['EVENT_DATE'] = inpatient_clean['ADMIT_DATE']
inpatient_clean['EVENT_TYPE'] = "INPATIENT"


# mydata.outpatient_clean
outpatient_clean = outpatient.copy()
outpatient_clean['EVENT_DATE'] = convert_sas_date_num(outpatient_clean['CLM_FROM_DT'])
outpatient_clean['EVENT_TYPE'] = "OUTPATIENT"


# mydata.carrier_clean
carrier_clean = carrier_all.copy()
carrier_clean['EVENT_DATE'] = convert_sas_date_num(carrier_clean['CLM_FROM_DT'])
carrier_clean['EVENT_TYPE'] = "PHYSICIAN"


# mydata.pde_clean
pde_clean = pde.copy()
pde_clean['EVENT_DATE'] = convert_sas_date_num(pde_clean['SRVC_DT'])
pde_clean['EVENT_TYPE'] = "DRUG"

# Print summary to verify
print("Data processing complete.")
print(f"Beneficiary count: {len(beneficiary_all)}")
print(f"Inpatient claims: {len(inpatient_clean)}")
print(f"Outpatient claims: {len(outpatient_clean)}")
print(f"Carrier claims: {len(carrier_clean)}")
print(f"Drug events: {len(pde_clean)}")
