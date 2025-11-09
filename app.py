
from flask import Flask, render_template, request
import pdfplumber
import pandas as pd
import re
import os

app = Flask(__name__)

def extract_text_and_tables(pdf_path):
    text = ""
    table_data = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    cleaned_row = [cell if cell else "" for cell in row]
                    table_data.append(cleaned_row)

    return text, table_data

def get_normal_ranges(gender="male", age=30):
    ranges = {
        "HbA1c": (4.0, 5.6),
        "Haemoglobin": (13.0, 17.5) if gender == "male" else (12.0, 15.5),
        "RBC Count": (4.7, 6.1),
        "WBC Count": (4.0, 11.0),
        "Platelet Count": (150, 450),
        "MCV": (78, 100),
        "MCH": (27, 32),
        "MCHC": (32, 36),
        "RDW-CV": (11.5, 16.0),
        "Cholesterol": (125, 250),
        "LDL": (0, 190),
        "HDL": (60, 100) if gender == "male" else (50, 100),
        "Triglycerides": (0, 500),
        "Glucose Fasting": (70, 99),
        "Glucose Postprandial": (100, 140),
        "VLDL": (2, 50),
        "Non-HDL Cholesterol": (30, 160),
        "Calcium": (8.5, 10.5),
        "Vitamin B12": (200, 1000),
        "Vitamin D": (30, 100),
        "T3": (0.8, 2.0),
        "T4": (5.0, 12.0),
        "TSH": (0.4, 4.0),
        "PCV": (42, 52),
        "ESR": (0, 15),
        "MPV": (6, 9.5),
        "PDW": (9, 17),
        "PCT": (0.2, 0.5),
        "Absolute Neutrophil Count": (2000, 7000),
        "Absolute Lymphocyte Count": (1000, 3000),
        "Absolute Monocyte Count": (200, 1000),
        "Absolute Eosinophil Count": (20, 500),
        "Absolute Basophil Count": (20, 100),
        "Total Protein": (6.4, 8.3),
        "Albumin": (3.5, 5.2),
        "Globulin": (1.8, 3.6),
        "A/G Ratio": (1.1, 2.2),
        "Bilirubin Total": (0.2, 1.2),
        "Bilirubin Direct": (0.0, 0.3),
        "Bilirubin Indirect": (0.1, 1.0),
        "SGPT": (0, 45),
        "SGOT": (0, 35),
        "ALP": (40, 130),
        "GGT": (8, 61),
        "Uric Acid": (3.4, 7.0),
        "Phosphorous": (2.5, 4.5),
        "LDL/HDL Ratio": (2.5, 3.5),
        "CHOL/HDL Ratio": (3.5, 5.0)
    }
    return ranges

# Parameter variants
parameter_variants = {
    "HbA1c": ["HbA1c", "HbA1C", "Glycated Hemoglobin", "HbA1C (Whole Blood - W/HPLC)"],
    "Haemoglobin": ["Haemoglobin", "Hemoglobin", "Hb"],
    "RBC Count": ["RBC Count", "Red Blood Cell Count"],
    "WBC Count": ["WBC Count", "White Blood Cell Count"],
    "Platelet Count": ["Platelet Count", "Platelet"],
    "MCV": ["MCV", "Mean Corpuscular Volume"],
    "MCH": ["MCH", "Mean Corpuscular Hemoglobin"],
    "MCHC": ["MCHC", "Mean Corpuscular Hemoglobin Concentration"],
    "RDW-CV": ["RDW-CV", "Red Cell Distribution Width"],
    "Cholesterol": ["Cholesterol", "Total Cholesterol"],
    "LDL": ["LDL", "LDL-C", "Low Density Lipoprotein"],
    "HDL": ["HDL", "HDL Cholesterol", "HDL-C"],
    "Triglycerides": ["Triglycerides", "Triglyceride"],
    "Glucose Fasting": ["Glucose Fasting", "Fasting Glucose", "FBS"],
    "Glucose Postprandial": ["Glucose Postprandial", "Postprandial Glucose", "PPBS"],
    "VLDL": ["VLDL", "Very Low Density Lipoprotein"],
    "Non-HDL Cholesterol": ["Non-HDL Cholesterol", "Non-HDL Cholesterol (Serum/Calculated)", "Non-HDL-C"],
    "Calcium": ["Calcium", "Serum Calcium", "Calcium (Serum/Plasma)"],
    "Vitamin B12": ["Vitamin B12", "Vit B12", "Vitamin B12 (Serum)"],
    "Vitamin D": ["Vitamin D", "25-Hydroxy Vitamin D", "25(OH)D", "Vitamin D (25-Hydroxy Vit D)", "Vitamin D3"],
    "T3": ["T3", "Triiodothyronine"],
    "T4": ["T4", "Thyroxine"],
    "TSH": ["TSH", "Thyroid Stimulating Hormone", "T.S.H"],
    "PCV": ["PCV", "Packed Cell Volume"],
    "ESR": ["ESR", "Erythrocyte Sedimentation Rate"],
    "MPV": ["MPV", "Mean Platelet Volume"],
    "PDW": ["PDW", "Platelet Distribution Width"],
    "PCT": ["PCT", "Plateletcrit", "Platelet Haematocrit"],
    "Absolute Neutrophil Count": ["Absolute Neutrophil Count"],
    "Absolute Lymphocyte Count": ["Absolute Lymphocyte Count"],
    "Absolute Monocyte Count": ["Absolute Monocyte Count"],
    "Absolute Eosinophil Count": ["Absolute Eosinophil Count"],
    "Absolute Basophil Count": ["Absolute Basophil Count"],
    "Total Protein": ["Total Protein", "Total Proteins"],
    "Albumin": ["Albumin", "Albumin,Serum"],
    "Globulin": ["Globulin"],
    "A/G Ratio": ["A/G Ratio"],
    "Bilirubin Total": ["Bilirubin-Total", "Total Bilirubin"],
    "Bilirubin Direct": ["Bilirubin-Direct", "Direct Bilirubin"],
    "Bilirubin Indirect": ["Bilirubin- Indirect", "Indirect Bilirubin"],
    "SGPT": ["SGPT", "ALT"],
    "SGOT": ["SGOT", "AST"],
    "ALP": ["ALP", "Alkaline Phosphatase"],
    "GGT": ["GGT", "Gamma GT", "GGTP"],
    "Uric Acid": ["Uric Acid"],
    "Phosphorous": ["Phosphorous", "Phosphorus"],
    "LDL/HDL Ratio": ["LDL/HDL Ratio", "LDL/HDL RATIO"],
    "CHOL/HDL Ratio": ["CHOL/HDL Ratio", "CHOL/HDL RATIO"]
}

# Feedback messages
parameter_feedback = {
    "PCV": {"High": "Elevated PCV. Could suggest dehydration or polycythemia.",
            "Low": "Low PCV. Possible anemia or blood loss.",
            "Normal": "Normal PCV."},
    "ESR": {"High": "High ESR. Indicates possible inflammation or chronic disease.",
            "Low": "Low ESR. Often not significant clinically.",
            "Normal": "Normal ESR."},
    # ... (your other feedback entries unchanged)
}

# Precaution messages
parameter_precautions = {
    "HbA1c": {
        "High": "Reduce sugar and refined carbs, exercise daily, consult a diabetologist.",
        "Normal": "Maintain balanced diet and regular exercise.",
        "Low": "Check for hypoglycemia causes, consult doctor."
    },
    "Cholesterol": {
        "High": "Adopt a low-fat diet, avoid fried foods, exercise at least 30 mins daily.",
        "Borderline High": "Monitor cholesterol regularly, increase fiber intake.",
        "Normal": "Maintain a balanced lifestyle."
    },
    "Vitamin D": {
        "Low": "Increase sunlight exposure, eat Vitamin D-rich foods (fish, eggs, milk), consult doctor for supplements.",
        "Normal": "Continue healthy lifestyle.",
        "High": "Avoid excess supplements, consult doctor."
    },
    "Vitamin B12": {
        "Low": "Eat more eggs, dairy, fish, or take supplements after consulting doctor.",
        "Normal": "Maintain balanced nutrition."
    },
    "Glucose Fasting": {
        "High": "Avoid sugary foods, monitor blood sugar, consult doctor for diabetes check.",
        "Normal": "Maintain balanced diet."
    },
    "Triglycerides": {
        "High": "Avoid alcohol and fried foods, exercise regularly, eat high-fiber foods.",
        "Borderline High": "Exercise and eat more vegetables and whole grains.",
        "Normal": "Continue active lifestyle."
    }
}

# Classifier
def classify_parameter(parameter, value, gender, age, normal_ranges, detailed_thresholds):
    low, high = normal_ranges.get(parameter, (None, None))
    if parameter == "Haemoglobin" and gender == "female":
        if value < 12.0:
            return "Low"
        elif 12.0 <= value < 12.5:
            return "Borderline Low"
        elif value <= high:
            return "Normal"
        else:
            return "High"
    if parameter in detailed_thresholds:
        for min_val, max_val, label in detailed_thresholds[parameter]:
            if min_val <= value < max_val:
                return label
    if low is not None and high is not None:
        if value < low:
            return "Low"
        elif value > high:
            return "High"
        else:
            return "Normal"
    return "Unknown"

# Analyze function
def analyze_report(text, table_data, gender="male", age=30):
    normal_ranges = get_normal_ranges(gender, age)
    analysis = {}
    detailed_thresholds = {
        "Cholesterol": [(0, 200, "Normal"), (200, 239, "Borderline High"), (240, float('inf'), "High")],
        "LDL": [(0, 100, "Optimal"), (100, 129, "Above Optimal"), (130, 159, "Borderline High"), (160, 189, "High"), (190, float('inf'), "Very High")],
        "Triglycerides": [(0, 150, "Normal"), (150, 199, "Borderline High"), (200, 499, "High"), (500, float('inf'), "Very High")],
        "HDL": [(0, 40 if gender == "male" else 50, "Low"), (40 if gender == "male" else 50, 60, "Borderline"), (60, float('inf'), "High")],
        "VLDL": [(0, 30, "Normal"), (30, float('inf'), "High")],
        "Non-HDL Cholesterol": [(0, 130, "Optimal"), (130, 159, "Above Optimal"), (160, 189, "Borderline High"), (190, 219, "High"), (220, float('inf'), "Very High")]
    }

    for parameter, (low, high) in normal_ranges.items():
        variants = parameter_variants.get(parameter, [parameter])
        found = False

        for variant in variants:
            match = re.search(rf"{variant}.*?(\b\d+\.?\d*\b)", text, re.IGNORECASE)
            if match:
                try:
                    value = float(match.group(1))
                    status = classify_parameter(parameter, value, gender, age, normal_ranges, detailed_thresholds)
                    feedback = parameter_feedback.get(parameter, {}).get(status, "")
                    precaution = parameter_precautions.get(parameter, {}).get(status, "")
                    if precaution:
                        analysis[parameter] = f"{status} ({value}) - {feedback} Precaution: {precaution}"
                    else:
                        analysis[parameter] = f"{status} ({value}) - {feedback}"
                    found = True
                except ValueError:
                    continue
                break

        if found:
            continue

        for row in table_data:
            for i, cell in enumerate(row):
                if isinstance(cell, str):
                    for variant in variants:
                        if variant.lower() in cell.lower():
                            try:
                                value_match = re.search(r"(\b\d+\.?\d*\b)", row[i + 1])
                                if value_match:
                                    value = float(value_match.group(1))
                                    status = classify_parameter(parameter, value, gender, age, normal_ranges, detailed_thresholds)
                                    feedback = parameter_feedback.get(parameter, {}).get(status, "")
                                    precaution = parameter_precautions.get(parameter, {}).get(status, "")
                                    if precaution:
                                        analysis[parameter] = f"{status} ({value}) - {feedback} Precaution: {precaution}"
                                    else:
                                        analysis[parameter] = f"{status} ({value}) - {feedback}"
                                    found = True
                            except (IndexError, AttributeError, ValueError):
                                continue
            if found:
                break

    return analysis

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        pdf_file = request.files['pdf_file']
        gender = request.form['gender']
        age = int(request.form['age'])

        if pdf_file:
            pdf_path = os.path.join('uploads', pdf_file.filename)
            pdf_file.save(pdf_path)

            extracted_text, table_data = extract_text_and_tables(pdf_path)
            report_analysis = analyze_report(extracted_text, table_data, gender, age)

            # Save analysis to CSV
            df_out = pd.DataFrame(report_analysis.items(), columns=["Parameter", "Status / Feedback"])
            df_out.to_csv("analysis_output.csv", index=False)

            return render_template('result.html', analysis=report_analysis)

    return render_template('index.html')

if __name__ == '__main__':
    import webbrowser
    webbrowser.open_new('http://127.0.0.1:5000/')
    app.run(debug=True)
