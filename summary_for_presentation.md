# GIM Bitathon 2026: Project Cheat Sheet

## 1. The "Elevator Pitch" (Start Here)
*   **What we built:** A machine learning system that predicts **inefficiency** (waste) in Chronic Kidney Disease (CKD) care.
*   **How it works:** It analyzes patient claims data to find "fragmented" care patterns (e.g., seeing too many different doctors too quickly).
*   **The Result:** We proved that patients who "shop around" for doctors cost **283% MORE** than loyal patients.

---

## 2. Key Metrics Explained (The Science)

### **Care Fragmentation Index (CFI)**
*   **Formula:** `Unique Providers / Total Visits`
*   **Range:** 0 to 1.
*   **Meaning:**
    *   **0.1 (Low):** Efficient. Patient sees the same doctor every time.
    *   **1.0 (High):** Chaos. Patient sees a *new* doctor every single visit.
    *   *Why it matters:* High CFI means no continuity of care.

### **Provider Switching Velocity**
*   **Formula:** `Count of Provider Changes / Total Days`
*   **Meaning:** How *fast* is the patient changing doctors?
*   **Insight:** This was our **#1 Predictor**. Speed of change matters more than just the count.

### **Diagnostic Latency**
*   **Formula:** `Date of Diagnosis - Date of First Claim`
*   **Meaning:** How long did the patient wait for a confirmed diagnosis?
*   **Insight:** Long waits = Higher costs (disease progresses unchecked).

---

## 3. Codebase Walkthrough (Your Scripts)

### **`data_pipeline.py` (The Engine)**
*   **Class:** `BitathonDataPipeline`
*   **`load_beneficiaries`**: Reads the summary files (2008-2010).
*   **`filter_cohort`**: Finds patients with `SP_CHRNKIDN == 1` (CKD).
*   **`load_claims`**: Reads Inpatient/Outpatient files. **Optimization:** We used `chunksize` and `dtype` to handle large files without crashing RAM.
*   **`construct_pathway`**: Merges all events and sorts them by time.
*   **`engineer_features`**: **The complex part.** Calculates CFI, Velocity, and Cost Slope using *Vectorization* (math on whole columns at once) for speed.

### **`run_phase_3_4.py` (The Data Generator)**
*   Runs the pipeline steps 1-5.
*   **Output:** Generates `patient_features_labeled.csv` (The training data).
*   **Labeling Logic:** Defines "Inefficient" as the Top 20% of patients based on a score of Cost + Fragmentation.

### **`model_pipeline.py` (The Brain)**
*   **Algorithm:** `RandomForestClassifier` (from Scikit-Learn).
*   **Why Random Forest?** It handles complex, non-linear relationships well and gives us "Feature Importance" (tells us *why* it predicted something).
*   **Training:** Splits data 80/20 (Train/Test).
*   **Proof:** We **excluded Total Cost** from the inputs. The model predicts inefficiency based *only* on behavior (Velocity, CFI), proving we can catch it early.

### **`insights_mining.py` (The Proof)**
*   Calculates the "Money Slides".
*   Compares the average cost of "Switchers" vs. "Loyalists".
*   **Result:** Switchers cost ~$18k, Loyalists cost ~$4.7k.

### **`generate_tableau.py` (The Visuals)**
*   Merges the features with Age, Sex, and Race.
*   Exports `tableau_start_bitathon.csv` for your dashboard.

---

## 4. Technical "Wins" to Mention
1.  **Vectorization:** We optimized the feature engineering from **3 minutes to 20 seconds** by replacing Python loops with Pandas array operations.
2.  **Robustness:** We handled missing dates, mixed data types, and zero-division errors gracefully.
3.  **Data Leakage Prevention:** We carefully excluded the target variable (Cost) from the model training features to ensure a valid prediction.

## 5. If Judges Ask...
*   *Q: "How did you define Inefficiency?"*
    *   A: "We defined it as a composite of High Cost and High Fragmentation. We wanted to capture *wasteful* spending, not just necessary expensive care."
*   *Q: "Why is Switching Velocity better than just count of providers?"*
    *   A: "Velocity captures the *rate* of chaos. Changing doctors 3 times in a month is much worse than 3 times in 3 years."
