import pandas as pd
import numpy as np
from pathlib import Path

pd.set_option("display.max_columns", None)
data_path = Path("C:/Users/Susmita Pradhan/Desktop/data")

beneficiary_2008 = pd.read_csv(data_path / "DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv")
beneficiary_2009 = pd.read_csv(data_path / "DE1_0_2009_Beneficiary_Summary_File_Sample_20.csv")
beneficiary_2010 = pd.read_csv(data_path / "DE1_0_2010_Beneficiary_Summary_File_Sample_20.csv")
inpatient = pd.read_csv(data_path / "DE1_0_2008_to_2010_Inpatient_Claims_Sample_20.csv")
outpatient = pd.read_csv(data_path / "DE1_0_2008_to_2010_Outpatient_Claims_Sample_20.csv")
carrierA = pd.read_csv(data_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20A.csv")
carrierB = pd.read_csv(data_path / "DE1_0_2008_to_2010_Carrier_Claims_Sample_20B.csv")
pde = pd.read_csv(data_path / "DE1_0_2008_to_2010_Prescription_Drug_Events_Sample_20.csv")

beneficiary_all = pd.concat(
    [beneficiary_2008, beneficiary_2009, beneficiary_2010],
    ignore_index=True
)

carrier_all = pd.concat([carrierA, carrierB], ignore_index=True)

# Convert dates
beneficiary_all["BENE_BIRTH_DT"] = pd.to_datetime(
    beneficiary_all["BENE_BIRTH_DT"], errors="coerce"
)

beneficiary_all["BENE_DEATH_DT"] = pd.to_datetime(
    beneficiary_all["BENE_DEATH_DT"], errors="coerce"
)

# Calculate age (as of 2010)
beneficiary_all["AGE_2010"] = (
    pd.Timestamp("2010-12-31") - beneficiary_all["BENE_BIRTH_DT"]
).dt.days / 365.25

# Remove impossible ages
beneficiary_all = beneficiary_all[
    (beneficiary_all["AGE_2010"] >= 0) &
    (beneficiary_all["AGE_2010"] <= 115)
]

# Remove invalid death dates
beneficiary_all = beneficiary_all[
    (beneficiary_all["BENE_DEATH_DT"].isna()) |
    (beneficiary_all["BENE_DEATH_DT"] >= beneficiary_all["BENE_BIRTH_DT"])
]

# Remove duplicate beneficiaries
beneficiary_all = beneficiary_all.drop_duplicates(
    subset=["DESYNPUF_ID"]
)

# Convert dates
inpatient["CLM_ADMSN_DT"] = pd.to_datetime(
    inpatient["CLM_ADMSN_DT"], errors="coerce"
)

inpatient["NCH_BENE_DSCHRG_DT"] = pd.to_datetime(
    inpatient["NCH_BENE_DSCHRG_DT"], errors="coerce"
)

# Remove invalid admissions
inpatient = inpatient[inpatient["CLM_ADMSN_DT"].notna()]

# Ensure discharge >= admission
inpatient = inpatient[
    (inpatient["NCH_BENE_DSCHRG_DT"].isna()) |
    (inpatient["NCH_BENE_DSCHRG_DT"] >= inpatient["CLM_ADMSN_DT"])
]

# Convert cost
inpatient["CLM_PMT_AMT"] = pd.to_numeric(
    inpatient["CLM_PMT_AMT"], errors="coerce"
)

# Remove negative payments
inpatient = inpatient[inpatient["CLM_PMT_AMT"] >= 0]

# Length of stay
inpatient["LOS"] = (
    inpatient["NCH_BENE_DSCHRG_DT"] -
    inpatient["CLM_ADMSN_DT"]
).dt.days

outpatient["CLM_FROM_DT"] = pd.to_datetime(
    outpatient["CLM_FROM_DT"], errors="coerce"
)

outpatient["CLM_PMT_AMT"] = pd.to_numeric(
    outpatient["CLM_PMT_AMT"], errors="coerce"
)

outpatient = outpatient[
    outpatient["CLM_FROM_DT"].notna() &
    (outpatient["CLM_PMT_AMT"] >= 0)
]

# Convert date
carrier_all["CLM_FROM_DT"] = pd.to_datetime(
    carrier_all["CLM_FROM_DT"], errors="coerce"
)

carrier_all = carrier_all[
    carrier_all["CLM_FROM_DT"].notna()
]

# Identify line payment columns
line_payment_cols = [
    col for col in carrier_all.columns
    if col.startswith("LINE_NCH_PMT_AMT_")
]

# Convert line payments to numeric
carrier_all[line_payment_cols] = carrier_all[line_payment_cols].apply(
    pd.to_numeric, errors="coerce"
)

# Remove rows where all line payments are missing
carrier_all = carrier_all[
    carrier_all[line_payment_cols].notna().any(axis=1)
]

# Calculate total cost
carrier_all["TOTAL_COST"] = carrier_all[line_payment_cols].sum(
    axis=1, skipna=True
)

pde["SRVC_DT"] = pd.to_datetime(
    pde["SRVC_DT"], errors="coerce"
)

pde["TOT_RX_CST_AMT"] = pd.to_numeric(
    pde["TOT_RX_CST_AMT"], errors="coerce"
)

pde = pde[
    pde["SRVC_DT"].notna() &
    (pde["TOT_RX_CST_AMT"] >= 0)
]

inpatient_clean = inpatient.assign(
    EVENT_DATE=inpatient["CLM_ADMSN_DT"],
    EVENT_TYPE="INPATIENT",
    TOTAL_COST=inpatient["CLM_PMT_AMT"]
)[["DESYNPUF_ID", "EVENT_DATE", "EVENT_TYPE", "TOTAL_COST"]]

outpatient_clean = outpatient.assign(
    EVENT_DATE=outpatient["CLM_FROM_DT"],
    EVENT_TYPE="OUTPATIENT",
    TOTAL_COST=outpatient["CLM_PMT_AMT"]
)[["DESYNPUF_ID", "EVENT_DATE", "EVENT_TYPE", "TOTAL_COST"]]

carrier_clean = carrier_all.assign(
    EVENT_DATE=carrier_all["CLM_FROM_DT"],
    EVENT_TYPE="PHYSICIAN"
)[["DESYNPUF_ID", "EVENT_DATE", "EVENT_TYPE", "TOTAL_COST"]]

pde_clean = pde.assign(
    EVENT_DATE=pde["SRVC_DT"],
    EVENT_TYPE="DRUG",
    TOTAL_COST=pde["TOT_RX_CST_AMT"]
)[["DESYNPUF_ID", "EVENT_DATE", "EVENT_TYPE", "TOTAL_COST"]]

all_events = pd.concat(
    [inpatient_clean,
     outpatient_clean,
     carrier_clean,
     pde_clean],
    ignore_index=True
)

all_events = all_events.sort_values(
    ["DESYNPUF_ID", "EVENT_DATE"]
)

print("Final shape:", all_events.shape)
print(all_events.head())
print(all_events["TOTAL_COST"].describe())

