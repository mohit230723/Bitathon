# Set library path (conceptually, in R we often just load into memory)
# libname mydata "C:\Bitathon";

# Function to convert numeric dates (YYYYMMDD) to Date objects
convert_sas_date_num <- function(date_num) {
  as.Date(as.character(date_num), format = "%Y%m%d")
}

# --- Import Data ---

# Beneficiary Data
beneficiary <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_Beneficiary_Summary_File_Sample_20.csv")
beneficiary2 <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2009_Beneficiary_Summary_File_Sample_20.csv")
beneficiary3 <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2010_Beneficiary_Summary_File_Sample_20.csv")

# Inpatient Data
inpatient <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Inpatient_Claims_Sample_20.csv")

# Outpatient Data
outpatient <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Outpatient_Claims_Sample_20.csv")

# Carrier Data
carrierA <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Carrier_Claims_Sample_20A.csv")
carrierB <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Carrier_Claims_Sample_20B.csv")

# Prescription Drug Events
pde <- read.csv("C:/Users/Susmita Pradhan/Desktop/data/DE1_0_2008_to_2010_Prescription_Drug_Events_Sample_20.csv")


# --- Combine Datasets ---

# mydata.beneficiary_all
beneficiary_all <- rbind(beneficiary, beneficiary2, beneficiary3)

# mydata.carrier_all
carrier_all <- rbind(carrierA, carrierB)


# --- Data Cleaning & Feature Engineering ---

# mydata.inpatient_clean
inpatient_clean <- inpatient
inpatient_clean$ADMIT_DATE <- convert_sas_date_num(inpatient_clean$CLM_ADMSN_DT)
inpatient_clean$DISCH_DATE <- convert_sas_date_num(inpatient_clean$CLM_DSCHRG_DT)
inpatient_clean$LOS <- as.numeric(inpatient_clean$DISCH_DATE - inpatient_clean$ADMIT_DATE)
inpatient_clean$EVENT_DATE <- inpatient_clean$ADMIT_DATE
inpatient_clean$EVENT_TYPE <- "INPATIENT"


# mydata.outpatient_clean
outpatient_clean <- outpatient
outpatient_clean$EVENT_DATE <- convert_sas_date_num(outpatient_clean$CLM_FROM_DT)
outpatient_clean$EVENT_TYPE <- "OUTPATIENT"


# mydata.carrier_clean
carrier_clean <- carrier_all
carrier_clean$EVENT_DATE <- convert_sas_date_num(carrier_clean$CLM_FROM_DT)
carrier_clean$EVENT_TYPE <- "PHYSICIAN"


# mydata.pde_clean
pde_clean <- pde
pde_clean$EVENT_DATE <- convert_sas_date_num(pde_clean$SRVC_DT)
pde_clean$EVENT_TYPE <- "DRUG"

# Print summary to verify
print("Data processing complete.")
print(paste("Beneficiary count:", nrow(beneficiary_all)))
print(paste("Inpatient claims:", nrow(inpatient_clean)))
print(paste("Outpatient claims:", nrow(outpatient_clean)))
print(paste("Carrier claims:", nrow(carrier_clean)))
print(paste("Drug events:", nrow(pde_clean)))
