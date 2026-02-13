import pandas as pd
import numpy as np
import logging
from pathlib import Path
from typing import List, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class BitathonDataPipeline:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.beneficiary_data = None
        self.cohort = None
        self.claims_data = [] # List to hold dataframes before concatenation
        
        if not self.data_dir.exists():
            raise FileNotFoundError(f"Data directory not found: {self.data_dir}")

    def load_beneficiaries(self, years: List[int] = [2008, 2009, 2010], sample_suffix: str = "20") -> pd.DataFrame:
        """
        Loads and combines beneficiary data from multiple years.
        
        Args:
            years: List of years to load.
            sample_suffix: Suffix of the sample file (e.g., '20' or '1').
            
        Returns:
            pd.DataFrame: Combined beneficiary data.
        """
        dfs = []
        for year in years:
            filename = f"DE1_0_{year}_Beneficiary_Summary_File_Sample_{sample_suffix}.csv"
            file_path = self.data_dir / filename
            
            if not file_path.exists():
                logger.warning(f"File not found: {file_path}. Skipping.")
                continue
                
            logger.info(f"Loading {filename}...")
            
            # Optimization: 
            # - Use category for low cardinality columns (Sex, Race, State)
            # - Use optimized coding for SP_CHRNKIDN if possible (though int is usually fine)
            
            try:
                df = pd.read_csv(file_path)
                df['YEAR'] = year # specific year tag
                dfs.append(df)
            except Exception as e:
                logger.error(f"Error loading {filename}: {e}")
                
        if not dfs:
            raise ValueError("No beneficiary files loaded.")
            
        logger.info("Concatenating beneficiary files...")
        self.beneficiary_data = pd.concat(dfs, ignore_index=True)
        
        logger.info(f"Total records loaded: {len(self.beneficiary_data)}")
        return self.beneficiary_data

    def filter_cohort(self, conditions: dict = {"SP_CHRNKIDN": 1}) -> pd.DataFrame:
        """
        Filters the loaded data for a cohort defined by multiple conditions AND logic.
        Example: {"SP_CHRNKIDN": 1, "SP_CHF": 1} means patient must have BOTH.
        """
        if self.beneficiary_data is None:
            raise ValueError("Beneficiary data not loaded. Call load_beneficiaries() first.")
            
        logger.info(f"Filtering for conditions: {conditions}...")
        
        # Start with all IDs
        valid_ids = set(self.beneficiary_data['DESYNPUF_ID'].unique())
        
        for col, val in conditions.items():
            # Find IDs that meet this specific condition
            condition_ids = set(self.beneficiary_data[
                self.beneficiary_data[col] == val
            ]['DESYNPUF_ID'].unique())
            
            # Intersection: Patient must meet THIS condition AND all previous ones
            valid_ids = valid_ids.intersection(condition_ids)
            
        logger.info(f"Found {len(valid_ids)} unique patients matching ALL conditions.")
        
        if not valid_ids:
            logger.warning("No patients found matching all criteria!")
            self.cohort = pd.DataFrame()
            return self.cohort
        
        # Filter main dataset
        cohort_history = self.beneficiary_data[
            self.beneficiary_data['DESYNPUF_ID'].isin(valid_ids)
        ].copy()
        
        self.cohort = cohort_history
        return self.cohort

    def get_cohort_stats(self):
        if self.cohort is None:
            return "No cohort defined."
            
        stats = {
            "Total Rows": len(self.cohort),
            "Unique Patients": self.cohort['DESYNPUF_ID'].nunique(),
            "Years Covered": self.cohort['YEAR'].unique().tolist()
        }
        return stats

    def load_claims(self, claim_type: str, sample_suffix: str = "20"):
        """
        Loads claims data (Inpatient, Outpatient, Carrier) and filters for the cohort.
        
        Args:
            claim_type: One of 'inpatient', 'outpatient', 'carrier'.
            sample_suffix: Suffix of the sample file (e.g., '20').
        """
        if self.cohort is None:
            raise ValueError("Cohort not defined. valid_ids needed for filtering.")
            
        valid_ids = set(self.cohort['DESYNPUF_ID'].unique())
        
        # Define file mapping and column standardization
        file_configs = {
            'inpatient': {
                'pattern': f"DE1_0_2008_to_2010_Inpatient_Claims_Sample_{sample_suffix}.csv",
                'date_col': 'CLM_ADMSN_DT',
                'cost_col': 'CLM_PMT_AMT',
                'diag_col': 'ICD9_DGNS_CD_1'
            },
            'outpatient': {
                'pattern': f"DE1_0_2008_to_2010_Outpatient_Claims_Sample_{sample_suffix}.csv",
                'date_col': 'CLM_FROM_DT',
                'cost_col': 'CLM_PMT_AMT',
                'diag_col': 'ICD9_DGNS_CD_1'
            },
            'carrier_a': {
                'pattern': f"DE1_0_2008_to_2010_Carrier_Claims_Sample_{sample_suffix}A.csv",
                'date_col': 'CLM_FROM_DT',
                'cost_col': 'CLM_PMT_AMT',
                'diag_col': 'ICD9_DGNS_CD_1'
            },
            'carrier_b': {
                'pattern': f"DE1_0_2008_to_2010_Carrier_Claims_Sample_{sample_suffix}B.csv",
                'date_col': 'CLM_FROM_DT',
                'cost_col': 'CLM_PMT_AMT',
                'diag_col': 'ICD9_DGNS_CD_1'
            }
        }

        # Handle 'carrier' as both A and B
        target_configs = []
        if claim_type == 'carrier':
            target_configs.append(('carrier_a', file_configs['carrier_a']))
            target_configs.append(('carrier_b', file_configs['carrier_b']))
        elif claim_type in file_configs:
            target_configs.append((claim_type, file_configs[claim_type]))
        else:
            raise ValueError(f"Unknown claim type: {claim_type}")

        for name, config in target_configs:
            file_path = self.data_dir / config['pattern']
            if not file_path.exists():
                logger.warning(f"File not found: {file_path}. Skipping.")
                continue
                
            logger.info(f"Loading {name} claims from {file_path}...")
            
            # Use chunks to handle large files
            chunk_size = 100000
            chunks = []
            
            try:
                # Define dtype to silence warnings
                dtype_spec = {
                    'DESYNPUF_ID': str,
                    'CLM_ADMSN_DT': str, 
                    'CLM_FROM_DT': str,
                    'CLM_PMT_AMT': float,
                    'ICD9_DGNS_CD_1': str,
                    'PRVDR_NUM': str,
                    'PRF_PHYSN_NPI_1': str
                }
                # augment with config cols if needed
                
                for chunk in pd.read_csv(file_path, chunksize=chunk_size, dtype=dtype_spec, low_memory=False):
                    # optimize memory for filtering
                    # Filter
                    filtered_chunk = chunk[chunk['DESYNPUF_ID'].isin(valid_ids)].copy()
                    
                    if not filtered_chunk.empty:
                        # Standardize columns immediately to save memory
                        # We need: ID, Date, Type, Cost, Provider?
                        # Handle varied column names if necessary
                        
                        # Basic standardization
                        std_df = pd.DataFrame()
                        std_df['DESYNPUF_ID'] = filtered_chunk['DESYNPUF_ID']
                        
                        # Date parsing (robust)
                        std_df['EVENT_DATE'] = pd.to_datetime(filtered_chunk[config['date_col']], format='%Y%m%d', errors='coerce')
                        
                        # Cost parsing
                        std_df['COST'] = pd.to_numeric(filtered_chunk[config['cost_col']], errors='coerce').fillna(0)
                        
                        std_df['TYPE'] = name.upper() # e.g., INPATIENT, CARRIER_A
                        
                        # Diagnosis
                        if config['diag_col'] in filtered_chunk.columns:
                            std_df['DIAGNOSIS_CODE'] = filtered_chunk[config['diag_col']]
                        else:
                            std_df['DIAGNOSIS_CODE'] = None 

                        
                        # Keep original Claim ID for linkage if needed later
                        if 'CLM_ID' in filtered_chunk.columns:
                            std_df['CLM_ID'] = filtered_chunk['CLM_ID']
                            
                        # Keep Provider ID for Fragmentation
                        # Inpatient/Outpatient: PRVDR_NUM
                        # Carrier: PRF_PHYSN_NPI_1 or similar? (Prompt says PRVDR_NUM or PRF_PHYSN_NPI_1)
                        # Let's try PRVDR_NUM first, fall back to PRF_PHYSN_NPI_1
                        if 'PRVDR_NUM' in filtered_chunk.columns:
                             std_df['PROVIDER_ID'] = filtered_chunk['PRVDR_NUM']
                        elif 'PRF_PHYSN_NPI_1' in filtered_chunk.columns:
                             std_df['PROVIDER_ID'] = filtered_chunk['PRF_PHYSN_NPI_1']
                        else:
                             std_df['PROVIDER_ID'] = np.nan

                        chunks.append(std_df)
                        
                if chunks:
                    type_df = pd.concat(chunks, ignore_index=True)
                    self.claims_data.append(type_df)
                    logger.info(f"Loaded {len(type_df)} records for {name}.")
                else:
                    logger.info(f"No matching records found for {name}.")

            except Exception as e:
                logger.error(f"Error loading {name}: {e}")

    def construct_pathway(self) -> pd.DataFrame:
        """
        Merges all loaded claims and sorts by ID and Date.
        """
        if not self.claims_data:
            raise ValueError("No claims data loaded.")
            
        logger.info("Concatenating all claims...")
        full_history = pd.concat(self.claims_data, ignore_index=True)
        
        logger.info("Sorting patient journeys...")
        full_history.sort_values(by=['DESYNPUF_ID', 'EVENT_DATE'], inplace=True)
        
        # Reset index
        full_history.reset_index(drop=True, inplace=True)
        
        logger.info(f"constructed pathway with {len(full_history)} events.")
        
        # Remove events without valid dates?
        # Maybe keep them for cost summing but they break the 'sequence'
        # For now, let's keep them but warn
        missing_dates = full_history['EVENT_DATE'].isna().sum()
        if missing_dates > 0:
            logger.warning(f"{missing_dates} events have missing dates.")
            
        self.patient_pathway = full_history
        return self.patient_pathway

    def engineer_features(self) -> pd.DataFrame:
        """
        Calculates advanced features:
        1. Care_Fragmentation_Index (CFI)
        2. Provider_Switching_Velocity
        3. Cost_Accumulation_Rate (Slope)
        4. Diagnostic_Latency
        """
        if not hasattr(self, 'patient_pathway') or self.patient_pathway is None:
            raise ValueError("Patient pathway not constructed. Call construct_pathway() first.")
            
        logger.info("Engineering features...")
        
        df = self.patient_pathway.copy()
        
        # Group by Patient
        features = []
        
        # Iterate over unique patients (optimization: use apply or customized aggregation)
        # Using loop for clarity on complex logic, or groupby applied
        
        # Pre-calc aggregates
        # 1. Total Visits
        total_visits = df.groupby('DESYNPUF_ID').size().rename('TOTAL_VISITS')
        
        # 2. Unique Providers
        unique_providers = df.groupby('DESYNPUF_ID')['PROVIDER_ID'].nunique().rename('UNIQUE_PROVIDERS')
        
        # 3. CFI = Unique / Total
        cfi = (unique_providers / total_visits).rename('CARE_FRAGMENTATION_INDEX')

        # 3b. Continuity of Care Index (COCI)
        # Formula: (Sum(visits_per_prov^2) - Total_Visits) / (Total_Visits * (Total_Visits - 1))
        # Requires deeper groupby: Patient -> Provider -> Count
        prov_counts = df.groupby(['DESYNPUF_ID', 'PROVIDER_ID']).size()
        prov_counts_sq = (prov_counts ** 2).groupby('DESYNPUF_ID').sum()
        
        numerator = prov_counts_sq - total_visits
        denominator = total_visits * (total_visits - 1)
        
        # Handle N=1 edge case where denominator is 0. If 1 visit, COCI = 1.
        coci = (numerator / denominator).fillna(1.0).rename('CONTINUITY_OF_CARE_INDEX')
        
        # 4. Diagnostic Latency (Vectorized)
        # Find Date of First Claim per patient
        first_claim_date = df.groupby('DESYNPUF_ID')['EVENT_DATE'].min()
        
        # Find Date of First '585' Diagnosis
        # Filter rows with 585
        ckd_claims = df[df['DIAGNOSIS_CODE'].astype(str).str.startswith('585', na=False)]
        first_diag_date = ckd_claims.groupby('DESYNPUF_ID')['EVENT_DATE'].min()
        
        # Latency = Diag - First Claim. FillNa with -1 (or 0) for those not found in claims
        # Align indexes
        latency = (first_diag_date - first_claim_date).dt.days
        latency = latency.reindex(total_visits.index).fillna(-1).rename('DIAGNOSTIC_LATENCY')
        
        # 5. Switching Velocity (Vectorized)
        # Sort is guaranteed by construct_pathway
        # Identify switches: Provider != Prev_Provider
        # We need to handle the first record of each group (not a switch)
        
        # Shift provider within group
        df['PREV_PROV'] = df.groupby('DESYNPUF_ID')['PROVIDER_ID'].shift(1)
        
        # A switch is where Provider != Prev AND Prev is not Na (first row) AND Provider is not Na
        # Treating 'NaN' provider as a valid 'Unknown' entity? 
        # Let's fillna to enable comparison
        df_filled = df.copy()
        df_filled['PROVIDER_ID'] = df_filled['PROVIDER_ID'].fillna('Unknown')
        df_filled['PREV_PROV'] = df_filled['PREV_PROV'].fillna('Unknown')
        
        # Identify change rows. 
        # We must exclude the first row of each patient. 
        # Shift(1) makes first row NaN in PREV_PROV (if we didn't fillna on the shifted col, but we did)
        # Actually proper way:
        # P1, P1 -> False
        # P1, P2 -> True
        # NaN, P1 -> Is this a switch? No, start.
        
        # Re-do:
        grouped = df.groupby('DESYNPUF_ID')
        
        # Count unique providers is already done.
        # Strict "Switching" events:
        # We can use: Sum(Provider_i != Provider_{i-1})
        
        # Using shift on whole DF is risky if not strictly sorted by ID. It is sorted.
        # But let's be safe with groupby shift
        # Vectorized Switch Count
        # We assume df is sorted by DESYNPUF_ID, EVENT_DATE
        
        # Mask for first row of each patient
        # df.index is RangeIndex. 
        # Let's use checking ID vs Prev ID
        df['PREV_ID'] = df['DESYNPUF_ID'].shift(1)
        df['IS_NEW_PATIENT'] = df['DESYNPUF_ID'] != df['PREV_ID']
        
        df['PREV_PROV_GLOBAL'] = df['PROVIDER_ID'].shift(1).fillna('Unknown')
        df['CURR_PROV_GLOBAL'] = df['PROVIDER_ID'].fillna('Unknown')
        
        # Switch if: Same Patient AND Provider Diff
        df['IS_SWITCH'] = (~df['IS_NEW_PATIENT']) & (df['CURR_PROV_GLOBAL'] != df['PREV_PROV_GLOBAL'])
        
        switch_counts = df.groupby('DESYNPUF_ID')['IS_SWITCH'].sum()
        
        # Time Span
        min_dates = df.groupby('DESYNPUF_ID')['EVENT_DATE'].min()
        max_dates = df.groupby('DESYNPUF_ID')['EVENT_DATE'].max()
        time_span_days = (max_dates - min_dates).dt.days
        time_span_days = time_span_days.replace(0, 1) # Avoid div by zero
        
        switching_velocity = (switch_counts / time_span_days).rename('PROVIDER_SWITCHING_VELOCITY')
        
        # 6. Cost Slope (Vectorized Linear Regression)
        # Formula: m = (N*Sum(xy) - Sum(x)*Sum(y)) / (N*Sum(xx) - Sum(x)^2)
        # x = Days from Start, y = Cum Cost
        
        # Calculate CUM_COST and DAYS
        # This part requires groupby operations
        
        # Start Date map
        df['START_DATE'] = df['DESYNPUF_ID'].map(min_dates)
        df['DAYS_X'] = (df['EVENT_DATE'] - df['START_DATE']).dt.days
        
        # Cum Cost
        df['CUM_COST_Y'] = df.groupby('DESYNPUF_ID')['COST'].cumsum()
        
        # Terms
        df['XY'] = df['DAYS_X'] * df['CUM_COST_Y']
        df['XX'] = df['DAYS_X'] * df['DAYS_X']
        
        # Aggregates
        aggs = df.groupby('DESYNPUF_ID')[['DAYS_X', 'CUM_COST_Y', 'XY', 'XX']].sum()
        aggs['N'] = df.groupby('DESYNPUF_ID').size()
        
        # Calculate Slope
        numerator = (aggs['N'] * aggs['XY']) - (aggs['DAYS_X'] * aggs['CUM_COST_Y'])
        denominator = (aggs['N'] * aggs['XX']) - (aggs['DAYS_X'] ** 2)
        
        # Handle zero denominator (vertical line or single point or all same days)
        # Replace 0 with NaN then fill 0
        slope = (numerator / denominator.replace(0, np.nan)).fillna(0.0).rename('COST_ACCUMULATION_RATE')
        
        logger.info("Vectorized feature calculation complete.")
        
        complex_features = pd.concat([latency, switching_velocity, slope], axis=1)
        
        # 7. Total Cost (needed for labeling)
        total_cost = df.groupby('DESYNPUF_ID')['COST'].sum().rename('TOTAL_COST')
        
        # Combine all
        final_features = pd.concat([cfi, coci, unique_providers, total_visits, total_cost, complex_features], axis=1)
        
        # Join with Cohort demographic info? (Age, Sex, Race)
        # Assuming cohort is loaded
        if self.cohort is not None:
             # Merge demographics
             # We want one row per patient from cohort
             cohort_demo = self.cohort.drop_duplicates('DESYNPUF_ID')[['DESYNPUF_ID', 'BENE_SEX_IDENT_CD', 'BENE_RACE_CD']].set_index('DESYNPUF_ID')
             final_features = final_features.join(cohort_demo)
             
        self.features = final_features
        return final_features

    def define_inefficiency_label(self, features_df: pd.DataFrame = None) -> pd.DataFrame:
        """
        Defines the IS_INEFFICIENT target variable based on a composite score.
        Score = Norm(Cost)*0.5 + Norm(CFI)*0.3 + Norm(Latency)*0.2
        Top 20% = 1
        """
        if features_df is None:
            features_df = self.features
            
        if features_df is None:
             raise ValueError("No features dataframe provided or loaded.")
             
        df = features_df.copy()
        
        # Normalize columns (Min-Max or Z-Score? Let's use Percentile Rank for robustness against outliers)
        # Using Rank Percentage (0 to 1)
        
        df['RANK_COST'] = df['TOTAL_COST'].rank(pct=True).fillna(0.5)
        df['RANK_CFI'] = df['CARE_FRAGMENTATION_INDEX'].rank(pct=True).fillna(0.5)
        if 'CONTINUITY_OF_CARE_INDEX' in df.columns:
             # COCI High is Good (Continuity). Low is Bad (Inefficient).
             # So we invert it: 1 - COCI for "Inefficiency Score"
             df['RANK_COCI_INV'] = (1 - df['CONTINUITY_OF_CARE_INDEX']).rank(pct=True).fillna(0.5)
        else:
             df['RANK_COCI_INV'] = 0.5
        
        # Latency: -1 means no diagnosis found in claims. 
        # For inefficiency, is late diagnosis bad? Yes.
        # But -1 might mean "diagnosed before START" or "never diagnosed". 
        # If never diagnosed but flagged, maybe very late? Or very early?
        # Let's treat -1 as median for neutrality, or 0 if we assume "already known".
        # Prompt says "Diagnostic_Latency (Days from first symptom to final diagnosis)".
        # High latency = Bad. 
        # Let's replace -1 with 0 (assuming pre-existing) for ranking, OR median.
        # Actually, let's treat -1 as 0 (efficient/already known).
        
        latency_clean = df['DIAGNOSTIC_LATENCY'].replace(-1, 0)
        df['RANK_LATENCY'] = latency_clean.rank(pct=True).fillna(0.5)
        
        # Composite Score
        # Weights: Cost (0.5), CFI (0.3), Latency (0.2)
        df['INEFFICIENCY_SCORE'] = (
            (df['RANK_COST'] * 0.4) +
            (df['RANK_CFI'] * 0.2) +
            (df['RANK_COCI_INV'] * 0.2) +
            (df['RANK_LATENCY'] * 0.2)
        )
        
        # Threshold: Top 20%
        threshold = df['INEFFICIENCY_SCORE'].quantile(0.8)
        df['IS_INEFFICIENT'] = (df['INEFFICIENCY_SCORE'] >= threshold).astype(int)
        
        logger.info(f"Inefficiency defined. Threshold score: {threshold:.4f}. Count: {df['IS_INEFFICIENT'].sum()}")
        
        self.features = df
        return df

if __name__ == "__main__":
    # Example usage
    pipeline = BitathonDataPipeline("C:/Users/Susmita Pradhan/Desktop/data")
    # pipeline.load_beneficiaries() # Commented out to prevent auto-run on import
