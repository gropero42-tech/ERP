# BarangayServe – Admin Analytics Dashboard (Streamlit)

Sample data is already included in `data/`, so the dashboard opens right away. No CSV upload is needed.

## Run
1. Install Python 3.9 or newer.
2. In this folder:
   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```
   (Windows: you can also double-click `run_windows.bat`.)
3. The browser opens at http://localhost:8501

## What is inside
- **Overview** – KPIs (registered residents, pending requests, released certificates, fees collected, blotter alerts), requests per month, status, certificate types, fees, purok, processing time
- **Demographics** – age group, gender, purok/zone, civil status, voter status, senior/PWD/indigent, verification
- **Requests** – search, blotter warning for Barangay Clearance, CSV download
- **Residents** – searchable list with filters
- **Verify Certificate** – simulates the QR verification page
- Sidebar filters: date range, purok, certificate type, status

## Data (`data/`)
`residents.csv`, `certificate_types.csv`, `certificate_requests.csv`, `users.csv` follow the ERD in the report.
All names, numbers, and fees are **SAMPLE data**. To use real data, replace the CSV files (keep the same column names).
`python generate_data.py` recreates the sample data.
