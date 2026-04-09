"""
Flask web app for 3D health data visualization digital twin.
Backend API that fetches live health data and serves static files.
"""
import os
import json
import re
import requests
from flask import Flask, render_template, jsonify, send_from_directory, request
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

app = Flask(__name__)

# Health API configuration
HEALTH_API_BASE = "https://health-api-production-f082.up.railway.app"
HEALTH_API_TOKEN = os.environ.get("HEALTH_API_TOKEN", "")
MINERAL_NOTES_PATH = os.path.join(app.root_path, "data", "mineral_notes.json")

GOAL_TARGETS = {
    "steps": 10000,
    "sleepHours": 8,
    "waterMl": 2000,
    "activeCalories": 500
}

MINERALS = [
    {
        "symbol": "Ca",
        "name": "Calcium",
        "category": "Macro-mineral",
        "row": 4,
        "col": 2,
        "description": "Supports bones, teeth, muscle contraction, and nerve signaling.",
        "research": [
            {
                "title": "NIH ODS: Calcium Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/calcium-HealthProfessional/"
            },
            {
                "title": "PubMed: Calcium supplementation bone health (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=calcium+supplementation+bone+health+systematic+review"
            }
        ]
    },
    {
        "symbol": "P",
        "name": "Phosphorus",
        "category": "Macro-mineral",
        "row": 3,
        "col": 15,
        "description": "Essential for ATP energy production, bones, teeth, and cell membranes.",
        "research": [
            {
                "title": "NIH ODS: Phosphorus Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Phosphorus-HealthProfessional/"
            },
            {
                "title": "PubMed: Phosphorus intake and health outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=phosphorus+intake+health+outcomes+systematic+review"
            }
        ]
    },
    {
        "symbol": "K",
        "name": "Potassium",
        "category": "Macro-mineral",
        "row": 4,
        "col": 1,
        "description": "Helps regulate fluid balance, nerve impulses, heart rhythm, and blood pressure.",
        "research": [
            {
                "title": "Effect of increased potassium intake on cardiovascular risk factors and disease",
                "url": "https://pubmed.ncbi.nlm.nih.gov/23558164/"
            },
            {
                "title": "NIH ODS: Potassium Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Potassium-HealthProfessional/"
            }
        ]
    },
    {
        "symbol": "Na",
        "name": "Sodium",
        "category": "Macro-mineral",
        "row": 3,
        "col": 1,
        "description": "Maintains fluid balance and supports nerve transmission and muscle function.",
        "research": [
            {
                "title": "PubMed: Sodium intake and cardiovascular risk (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=sodium+intake+cardiovascular+risk+meta-analysis"
            },
            {
                "title": "PubMed: Sodium-potassium ratio and blood pressure (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=sodium+potassium+ratio+blood+pressure+meta-analysis"
            }
        ]
    },
    {
        "symbol": "Mg",
        "name": "Magnesium",
        "category": "Macro-mineral",
        "row": 3,
        "col": 2,
        "description": "Required for hundreds of enzyme reactions, muscle/nerve function, and energy metabolism.",
        "research": [
            {
                "title": "NIH ODS: Magnesium Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/magnesium-healthprofessional/"
            },
            {
                "title": "PubMed: Magnesium supplementation blood pressure RCT meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=magnesium+supplementation+blood+pressure+randomized+meta-analysis"
            }
        ]
    },
    {
        "symbol": "Fe",
        "name": "Iron",
        "category": "Trace mineral",
        "row": 4,
        "col": 8,
        "description": "Key for oxygen transport in hemoglobin and supports energy and cognition.",
        "research": [
            {
                "title": "NIH ODS: Iron Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Iron-HealthProfessional/"
            },
            {
                "title": "PubMed: Iron supplementation fatigue randomized trial (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=iron+supplementation+fatigue+randomized+trial"
            }
        ]
    },
    {
        "symbol": "Zn",
        "name": "Zinc",
        "category": "Trace mineral",
        "row": 4,
        "col": 12,
        "description": "Supports immunity, wound healing, DNA/protein synthesis, and taste/smell.",
        "research": [
            {
                "title": "Zinc for prevention and treatment of the common cold (Cochrane, PubMed)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/38719213/"
            },
            {
                "title": "NIH ODS: Zinc Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/zinc-healthprofessional/"
            }
        ]
    },
    {
        "symbol": "Cu",
        "name": "Copper",
        "category": "Trace mineral",
        "row": 4,
        "col": 11,
        "description": "Involved in iron metabolism, connective tissue formation, and antioxidant enzymes.",
        "research": [
            {
                "title": "NIH ODS: Copper Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Copper-HealthProfessional/"
            },
            {
                "title": "PubMed: Copper status and human health (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=copper+status+human+health+review"
            }
        ]
    },
    {
        "symbol": "Se",
        "name": "Selenium",
        "category": "Trace mineral",
        "row": 4,
        "col": 16,
        "description": "Supports antioxidant defenses, thyroid hormone metabolism, and immune function.",
        "research": [
            {
                "title": "NIH ODS: Selenium Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Selenium-HealthProfessional/"
            },
            {
                "title": "PubMed: Selenium supplementation and chronic disease prevention (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=selenium+supplementation+chronic+disease+prevention+trial"
            }
        ]
    },
    {
        "symbol": "I",
        "name": "Iodine",
        "category": "Trace mineral",
        "row": 5,
        "col": 17,
        "description": "Needed to produce thyroid hormones that regulate metabolism and development.",
        "research": [
            {
                "title": "NIH ODS: Iodine Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Iodine-HealthProfessional/"
            },
            {
                "title": "PubMed: Iodine supplementation and thyroid outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=iodine+supplementation+thyroid+systematic+review"
            }
        ]
    },
    {
        "symbol": "Mn",
        "name": "Manganese",
        "category": "Trace mineral",
        "row": 4,
        "col": 7,
        "description": "Supports bone formation, metabolism, and antioxidant enzyme systems.",
        "research": [
            {
                "title": "NIH ODS: Manganese Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Manganese-HealthProfessional/"
            },
            {
                "title": "PubMed: Manganese exposure and health outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=manganese+health+outcomes+review"
            }
        ]
    },
    {
        "symbol": "Cr",
        "name": "Chromium",
        "category": "Trace mineral",
        "row": 4,
        "col": 6,
        "description": "May support insulin action and carbohydrate, lipid, and protein metabolism.",
        "research": [
            {
                "title": "NIH ODS: Chromium Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Chromium-HealthProfessional/"
            },
            {
                "title": "PubMed: Chromium supplementation glucose control meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=chromium+supplementation+glucose+control+meta-analysis"
            }
        ]
    },
    {
        "symbol": "Mo",
        "name": "Molybdenum",
        "category": "Trace mineral",
        "row": 5,
        "col": 6,
        "description": "Cofactor for enzymes that break down sulfur-containing amino acids and toxins.",
        "research": [
            {
                "title": "NIH ODS: Molybdenum Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Molybdenum-HealthProfessional/"
            },
            {
                "title": "PubMed: Molybdenum in human metabolism (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=molybdenum+human+metabolism+review"
            }
        ]
    },
    {
        "symbol": "Cl",
        "name": "Chloride",
        "category": "Macro-mineral",
        "row": 3,
        "col": 17,
        "description": "Works with sodium and potassium for fluid balance and is part of stomach acid.",
        "research": [
            {
                "title": "NIH ODS: Chloride Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Chloride-HealthProfessional/"
            },
            {
                "title": "PubMed: Chloride and acid-base balance (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=chloride+acid-base+balance+clinical+review"
            }
        ]
    },
    {
        "symbol": "F",
        "name": "Fluoride",
        "category": "Trace mineral",
        "row": 5,
        "col": 17,
        "description": "Helps protect tooth enamel and supports dental mineralization.",
        "research": [
            {
                "title": "NIH ODS: Fluoride Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Fluoride-HealthProfessional/"
            },
            {
                "title": "PubMed: Fluoride oral health systematic review (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=fluoride+oral+health+systematic+review"
            }
        ]
    },
    {
        "symbol": "A",
        "name": "Vitamin A",
        "category": "Vitamin",
        "row": 6,
        "col": 1,
        "description": "Supports vision, immune function, skin integrity, and cell growth.",
        "research": [
            {
                "title": "NIH ODS: Vitamin A Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminA-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin A deficiency and immune outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+a+deficiency+immune+function+systematic+review"
            }
        ]
    },
    {
        "symbol": "C",
        "name": "Vitamin C",
        "category": "Vitamin",
        "row": 6,
        "col": 2,
        "description": "Needed for collagen synthesis, antioxidant defense, and immune support.",
        "research": [
            {
                "title": "NIH ODS: Vitamin C Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminC-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin C and common cold meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+c+common+cold+meta-analysis"
            }
        ]
    },
    {
        "symbol": "D",
        "name": "Vitamin D",
        "category": "Vitamin",
        "row": 6,
        "col": 3,
        "description": "Regulates calcium/phosphorus metabolism, bone health, and immune signaling.",
        "research": [
            {
                "title": "NIH ODS: Vitamin D Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminD-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin D supplementation outcomes meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+d+supplementation+meta-analysis+randomized"
            }
        ]
    },
    {
        "symbol": "E",
        "name": "Vitamin E",
        "category": "Vitamin",
        "row": 6,
        "col": 4,
        "description": "Acts as a lipid-soluble antioxidant that protects cell membranes.",
        "research": [
            {
                "title": "NIH ODS: Vitamin E Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminE-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin E supplementation chronic disease meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+e+supplementation+meta-analysis"
            }
        ]
    },
    {
        "symbol": "K1",
        "name": "Vitamin K",
        "category": "Vitamin",
        "row": 6,
        "col": 5,
        "description": "Required for normal blood clotting and contributes to bone metabolism.",
        "research": [
            {
                "title": "NIH ODS: Vitamin K Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminK-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin K and bone health meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+k+bone+health+meta-analysis"
            }
        ]
    },
    {
        "symbol": "B1",
        "name": "Thiamin (B1)",
        "category": "Vitamin",
        "row": 6,
        "col": 7,
        "description": "Supports carbohydrate metabolism and neural function.",
        "research": [
            {
                "title": "NIH ODS: Thiamin Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Thiamin-HealthProfessional/"
            },
            {
                "title": "PubMed: Thiamine deficiency neurological outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=thiamine+deficiency+neurological+outcomes+review"
            }
        ]
    },
    {
        "symbol": "B2",
        "name": "Riboflavin (B2)",
        "category": "Vitamin",
        "row": 6,
        "col": 8,
        "description": "Supports energy metabolism and redox enzyme function.",
        "research": [
            {
                "title": "NIH ODS: Riboflavin Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Riboflavin-HealthProfessional/"
            },
            {
                "title": "PubMed: Riboflavin migraine prevention randomized trials (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=riboflavin+migraine+prevention+randomized+trial"
            }
        ]
    },
    {
        "symbol": "B3",
        "name": "Niacin (B3)",
        "category": "Vitamin",
        "row": 6,
        "col": 9,
        "description": "Required for NAD/NADP coenzymes in cellular energy metabolism.",
        "research": [
            {
                "title": "NIH ODS: Niacin Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Niacin-HealthProfessional/"
            },
            {
                "title": "PubMed: Niacin lipid outcomes randomized trials (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=niacin+lipid+randomized+trial"
            }
        ]
    },
    {
        "symbol": "B5",
        "name": "Pantothenic Acid (B5)",
        "category": "Vitamin",
        "row": 7,
        "col": 1,
        "description": "Component of coenzyme A and central to fatty acid metabolism.",
        "research": [
            {
                "title": "NIH ODS: Pantothenic Acid Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/PantothenicAcid-HealthProfessional/"
            },
            {
                "title": "PubMed: Pantothenic acid human metabolism review (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=pantothenic+acid+human+metabolism+review"
            }
        ]
    },
    {
        "symbol": "B6",
        "name": "Vitamin B6",
        "category": "Vitamin",
        "row": 7,
        "col": 2,
        "description": "Important for amino acid metabolism, neurotransmitter synthesis, and hemoglobin.",
        "research": [
            {
                "title": "NIH ODS: Vitamin B6 Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminB6-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin B6 and cognition or mood outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+b6+cognition+mood+trial"
            }
        ]
    },
    {
        "symbol": "B7",
        "name": "Biotin (B7)",
        "category": "Vitamin",
        "row": 7,
        "col": 3,
        "description": "Cofactor for carboxylase enzymes in fatty acid and glucose metabolism.",
        "research": [
            {
                "title": "NIH ODS: Biotin Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Biotin-HealthProfessional/"
            },
            {
                "title": "PubMed: Biotin supplementation evidence review (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=biotin+supplementation+clinical+evidence+review"
            }
        ]
    },
    {
        "symbol": "B9",
        "name": "Folate (B9)",
        "category": "Vitamin",
        "row": 7,
        "col": 4,
        "description": "Needed for DNA synthesis, cell division, and methylation reactions.",
        "research": [
            {
                "title": "NIH ODS: Folate Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Folate-HealthProfessional/"
            },
            {
                "title": "PubMed: Folic acid supplementation and outcomes meta-analysis (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=folic+acid+supplementation+meta-analysis"
            }
        ]
    },
    {
        "symbol": "B12",
        "name": "Vitamin B12",
        "category": "Vitamin",
        "row": 7,
        "col": 5,
        "description": "Critical for red blood cell formation, neurological function, and DNA synthesis.",
        "research": [
            {
                "title": "NIH ODS: Vitamin B12 Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/VitaminB12-HealthProfessional/"
            },
            {
                "title": "PubMed: Vitamin B12 deficiency neurological outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=vitamin+b12+deficiency+neurological+outcomes+review"
            }
        ]
    },
    {
        "symbol": "Cho",
        "name": "Choline",
        "category": "Essential nutrient",
        "row": 7,
        "col": 7,
        "description": "Supports cell membranes, methylation pathways, and acetylcholine synthesis.",
        "research": [
            {
                "title": "NIH ODS: Choline Health Professional Fact Sheet",
                "url": "https://ods.od.nih.gov/factsheets/Choline-HealthProfessional/"
            },
            {
                "title": "PubMed: Choline intake and health outcomes (search)",
                "url": "https://pubmed.ncbi.nlm.nih.gov/?term=choline+intake+health+outcomes+review"
            }
        ]
    }
]
MINERAL_SYMBOLS = {item["symbol"] for item in MINERALS}

LAB_RESULTS = [
    {
        "key": "hemoglobin",
        "name": "Hemoglobin (HB)",
        "date": "2024-12-27",
        "value": 14.6,
        "unit": "g/dL",
        "symbols": ["Fe"]
    },
    {
        "key": "esr",
        "name": "Erythrocyte Sedimentation Rate (ESR)",
        "date": "2024-12-27",
        "value": 6.0,
        "unit": "mm/hr",
        "symbols": ["Fe"]
    },
    {
        "key": "glucose_fasting",
        "name": "Glucose Plasma Fasting",
        "date": "2024-12-27",
        "value": 86.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "urea",
        "name": "Urea",
        "date": "2024-12-27",
        "value": 23.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "creatinine",
        "name": "Creatinine",
        "date": "2024-12-27",
        "value": 0.8,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "uric_acid",
        "name": "Uric Acid",
        "date": "2024-12-27",
        "value": 5.1,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "cholesterol_total",
        "name": "Total Cholesterol",
        "date": "2024-12-27",
        "value": 169.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "triglycerides",
        "name": "Triglycerides",
        "date": "2024-12-27",
        "value": 199.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "hdl",
        "name": "HDL Cholesterol",
        "date": "2024-12-27",
        "value": 36.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "ldl",
        "name": "LDL Cholesterol",
        "date": "2024-12-27",
        "value": 93.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "vldl",
        "name": "VLDL Cholesterol",
        "date": "2024-12-27",
        "value": 40.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "calcium",
        "name": "Calcium",
        "date": "2024-12-27",
        "value": 9.3,
        "unit": "mg/dL",
        "symbols": ["Ca"]
    },
    {
        "key": "sodium",
        "name": "Sodium",
        "date": "2024-12-27",
        "value": 138.0,
        "unit": "mEq/L",
        "symbols": ["Na"]
    },
    {
        "key": "potassium",
        "name": "Potassium",
        "date": "2024-12-27",
        "value": 3.9,
        "unit": "mEq/L",
        "symbols": ["K"]
    },
    {
        "key": "sgot",
        "name": "SGOT",
        "date": "2024-12-27",
        "value": 19.0,
        "unit": "U/L",
        "symbols": []
    },
    {
        "key": "sgpt",
        "name": "SGPT",
        "date": "2024-12-27",
        "value": 15.0,
        "unit": "U/L",
        "symbols": []
    },
    {
        "key": "t3_total",
        "name": "Total Triiodothyronine (T3)",
        "date": "2024-12-27",
        "value": 103.66,
        "unit": "ng/dL",
        "symbols": ["I"]
    },
    {
        "key": "t4_total",
        "name": "Total Thyroxine (T4)",
        "date": "2024-12-27",
        "value": 8.16,
        "unit": "µg/dL",
        "symbols": ["I"]
    },
    {
        "key": "tsh",
        "name": "Thyroid Stimulating Hormone (TSH)",
        "date": "2024-12-27",
        "value": 1.504,
        "unit": "µIU/mL",
        "symbols": ["I"]
    },
    {
        "key": "vitamin_d_25oh",
        "name": "25 OH Vitamin D Total",
        "date": "2024-12-27",
        "value": 24.5,
        "unit": "ng/mL",
        "symbols": ["D"]
    },
    {
        "key": "hemoglobin",
        "name": "Hemoglobin (HB)",
        "date": "2025-12-18",
        "value": 14.0,
        "unit": "g/dL",
        "symbols": ["Fe"]
    },
    {
        "key": "esr",
        "name": "Erythrocyte Sedimentation Rate (ESR)",
        "date": "2025-12-18",
        "value": 7.0,
        "unit": "mm/hr",
        "symbols": ["Fe"]
    },
    {
        "key": "glucose_fasting",
        "name": "Glucose Plasma Fasting",
        "date": "2025-12-18",
        "value": 77.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "hba1c",
        "name": "HbA1c",
        "date": "2025-12-18",
        "value": 5.3,
        "unit": "%",
        "symbols": []
    },
    {
        "key": "avg_blood_glucose",
        "name": "Average Blood Glucose",
        "date": "2025-12-18",
        "value": 105.4,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "urea",
        "name": "Urea",
        "date": "2025-12-18",
        "value": 20.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "creatinine",
        "name": "Creatinine",
        "date": "2025-12-18",
        "value": 0.85,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "uric_acid",
        "name": "Uric Acid",
        "date": "2025-12-18",
        "value": 4.3,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "cholesterol_total",
        "name": "Total Cholesterol",
        "date": "2025-12-18",
        "value": 155.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "triglycerides",
        "name": "Triglycerides",
        "date": "2025-12-18",
        "value": 122.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "hdl",
        "name": "HDL Cholesterol",
        "date": "2025-12-18",
        "value": 39.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "ldl",
        "name": "LDL Cholesterol",
        "date": "2025-12-18",
        "value": 92.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "vldl",
        "name": "VLDL Cholesterol",
        "date": "2025-12-18",
        "value": 24.0,
        "unit": "mg/dL",
        "symbols": []
    },
    {
        "key": "t3_total",
        "name": "Total Triiodothyronine (T3)",
        "date": "2025-12-18",
        "value": 74.07,
        "unit": "ng/dL",
        "symbols": ["I"]
    },
    {
        "key": "t4_total",
        "name": "Total Thyroxine (T4)",
        "date": "2025-12-18",
        "value": 6.76,
        "unit": "µg/dL",
        "symbols": ["I"]
    },
    {
        "key": "tsh",
        "name": "Thyroid Stimulating Hormone (TSH)",
        "date": "2025-12-18",
        "value": 1.301,
        "unit": "µIU/mL",
        "symbols": ["I"]
    },
    {
        "key": "vitamin_d_25oh",
        "name": "25 OH Vitamin D Total",
        "date": "2025-12-18",
        "value": 75.6,
        "unit": "ng/mL",
        "symbols": ["D"]
    }
]

LAB_SNAPSHOT_KEYS = [
    "vitamin_d_25oh",
    "hba1c",
    "glucose_fasting",
    "ldl",
    "hdl",
    "triglycerides",
    "cholesterol_total",
    "creatinine",
    "tsh",
    "calcium",
    "sodium",
    "potassium",
    "hemoglobin"
]

LAB_EXPECTED_RANGES = {
    "vitamin_d_25oh": "30.0-100.0 ng/mL",
    "hba1c": "4.0-5.6 %",
    "glucose_fasting": "70-99 mg/dL",
    "ldl": "<100 mg/dL",
    "hdl": ">=40 mg/dL",
    "triglycerides": "<150 mg/dL",
    "creatinine": "0.74-1.35 mg/dL",
    "tsh": "0.4-4.0 µIU/mL"
}


def _default_health_data(error=None):
    data = {
        "heartRate": 72,
        "steps": 5000,
        "sleepHours": 7.5,
        "waterMl": 1500,
        "activeCalories": 300,
        "weightKg": 75.0,
        "timestamp": datetime.now().isoformat()
    }
    if error:
        data["error"] = error
    data["summary"] = {
        "heart": {
            "current": data["heartRate"],
            "min": data["heartRate"],
            "max": data["heartRate"],
            "avg": data["heartRate"],
            "samples": 1,
            "status": "normal"
        },
        "steps": {
            "total": data["steps"],
            "samples": 1,
            "activityLevel": "moderate"
        }
    }
    return data


def _latest_value(series, fallback):
    """Extract the most recent numeric value from a time-series list."""
    if not isinstance(series, list) or not series:
        return fallback

    samples = [
        sample for sample in series
        if isinstance(sample, dict) and sample.get("value") is not None
    ]
    if not samples:
        return fallback

    latest = max(samples, key=lambda sample: sample.get("timestamp", ""))
    return latest.get("value", fallback)


def _sum_values(series, fallback):
    """Sum numeric values from a time-series list."""
    if not isinstance(series, list) or not series:
        return fallback

    values = [
        sample.get("value", 0) for sample in series
        if isinstance(sample, dict) and isinstance(sample.get("value"), (int, float))
    ]
    if not values:
        return fallback

    return sum(values)


def _numeric_values(series):
    """Return numeric values from time-series list."""
    if not isinstance(series, list):
        return []
    return [
        sample.get("value") for sample in series
        if isinstance(sample, dict) and isinstance(sample.get("value"), (int, float))
    ]


def _to_number(value, default):
    """Safely coerce scalar values to number with fallback."""
    if isinstance(value, (int, float)):
        return value
    return default


def _heart_status(value):
    """Classify heart rate zones."""
    if value > 100:
        return "high"
    if value < 60:
        return "low"
    return "normal"


def _activity_level(steps_total):
    """Classify activity level from daily steps."""
    if steps_total >= 10000:
        return "high"
    if steps_total >= 5000:
        return "moderate"
    return "low"


def _normalize_health_payload(data):
    """Map the remote API payload into the scalar fields used by the frontend."""
    if not isinstance(data, dict):
        return _default_health_data("Unexpected health API response format")

    heart_series = data.get("heartRate")
    step_series = data.get("steps")

    heart_values = _numeric_values(heart_series)
    step_values = _numeric_values(step_series)

    heart_rate = _latest_value(heart_series, 72)
    heart_rate = _to_number(heart_rate, 72)

    steps_total = _sum_values(step_series, 5000)
    steps_total = _to_number(steps_total, 5000)

    heart_avg = (sum(heart_values) / len(heart_values)) if heart_values else heart_rate
    heart_min = min(heart_values) if heart_values else heart_rate
    heart_max = max(heart_values) if heart_values else heart_rate

    summary = {
        "heart": {
            "current": round(float(heart_rate), 1),
            "min": round(float(heart_min), 1),
            "max": round(float(heart_max), 1),
            "avg": round(float(heart_avg), 1),
            "samples": len(heart_values) if heart_values else (1 if isinstance(heart_rate, (int, float)) else 0),
            "status": _heart_status(float(heart_rate)) if isinstance(heart_rate, (int, float)) else "normal"
        },
        "steps": {
            "total": int(round(steps_total)) if isinstance(steps_total, (int, float)) else 5000,
            "samples": len(step_values) if step_values else (1 if isinstance(steps_total, (int, float)) else 0),
            "activityLevel": _activity_level(float(steps_total)) if isinstance(steps_total, (int, float)) else "moderate"
        }
    }

    return {
        "heartRate": int(round(heart_rate)) if isinstance(heart_rate, (int, float)) else 72,
        "steps": summary["steps"]["total"],
        "sleepHours": data.get("sleepHours") if data.get("sleepHours") is not None else 7.5,
        "waterMl": data.get("waterMl") if data.get("waterMl") is not None else 1500,
        "activeCalories": data.get("activeCalories") if data.get("activeCalories") is not None else 300,
        "weightKg": data.get("weightKg") if data.get("weightKg") is not None else 75.0,
        "timestamp": data.get("updatedAt") or data.get("createdAt") or datetime.now().isoformat(),
        "sourceDate": data.get("date"),
        "summary": summary
    }


def fetch_health_data():
    """Fetch today's health data from the health API."""
    if not HEALTH_API_TOKEN:
        return _default_health_data("No API token configured")

    try:
        today_url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}/today"
        response = requests.get(today_url, timeout=10)

        if response.status_code == 404:
            latest_url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}/latest"
            response = requests.get(latest_url, timeout=10)

        response.raise_for_status()
        return _normalize_health_payload(response.json())
    except Exception as e:
        return _default_health_data(str(e))


def _fetch_health_for_date(date_str, timeout=3):
    """Fetch raw health payload for a specific date."""
    if not HEALTH_API_TOKEN:
        return None

    url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}?date={date_str}"
    response = requests.get(url, timeout=timeout)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        return None
    return payload


def _goal_score_for_day(payload):
    """Compute goal completion score and intensity for a day payload."""
    if not payload:
        return {
            "score": 0.0,
            "intensity": 0,
            "goalsMet": 0,
            "goalsTotal": 5,
            "metrics": {}
        }

    normalized = _normalize_health_payload(payload)
    heart_status = normalized["summary"]["heart"]["status"]
    heart_score = 1.0 if heart_status == "normal" else (0.45 if heart_status == "low" else 0.25)

    steps = normalized.get("steps", 0) or 0
    sleep_hours = payload.get("sleepHours")
    water_ml = payload.get("waterMl")
    active_cal = payload.get("activeCalories")

    def ratio(value, target):
        if value is None:
            return 0.0
        return min(float(value) / float(target), 1.0)

    steps_score = ratio(steps, GOAL_TARGETS["steps"])
    sleep_score = ratio(sleep_hours, GOAL_TARGETS["sleepHours"])
    water_score = ratio(water_ml, GOAL_TARGETS["waterMl"])
    calories_score = ratio(active_cal, GOAL_TARGETS["activeCalories"])

    scores = [heart_score, steps_score, sleep_score, water_score, calories_score]
    score = sum(scores) / len(scores)

    goals_met = 0
    goals_met += 1 if heart_status == "normal" else 0
    goals_met += 1 if steps >= GOAL_TARGETS["steps"] else 0
    goals_met += 1 if (sleep_hours or 0) >= GOAL_TARGETS["sleepHours"] else 0
    goals_met += 1 if (water_ml or 0) >= GOAL_TARGETS["waterMl"] else 0
    goals_met += 1 if (active_cal or 0) >= GOAL_TARGETS["activeCalories"] else 0

    if score >= 0.85:
        intensity = 4
    elif score >= 0.65:
        intensity = 3
    elif score >= 0.45:
        intensity = 2
    elif score > 0:
        intensity = 1
    else:
        intensity = 0

    return {
        "score": round(score, 3),
        "intensity": intensity,
        "goalsMet": goals_met,
        "goalsTotal": 5,
        "metrics": {
            "heartStatus": heart_status,
            "steps": int(steps),
            "sleepHours": sleep_hours,
            "waterMl": water_ml,
            "activeCalories": active_cal
        }
    }


def _build_goals_grid(days=84):
    """Build a daily goals heatmap dataset."""
    days = max(14, min(int(days), 180))
    today = datetime.utcnow().date()
    date_list = [(today - timedelta(days=offset)).isoformat() for offset in range(days - 1, -1, -1)]

    if not HEALTH_API_TOKEN:
        demo = []
        for index, date_str in enumerate(date_list):
            intensity = [0, 1, 2, 3, 4][(index * 7) % 5]
            demo.append({
                "date": date_str,
                "score": round(intensity / 4, 3),
                "intensity": intensity,
                "goalsMet": min(intensity + 1, 5),
                "goalsTotal": 5,
                "metrics": {}
            })
        return demo

    raw_by_date = {}
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(_fetch_health_for_date, date_str): date_str for date_str in date_list}
        for future in as_completed(futures):
            date_str = futures[future]
            try:
                raw_by_date[date_str] = future.result()
            except Exception:
                raw_by_date[date_str] = None

    grid = []
    for date_str in date_list:
        scored = _goal_score_for_day(raw_by_date.get(date_str))
        scored["date"] = date_str
        grid.append(scored)
    return grid


def _load_mineral_notes():
    if not os.path.exists(MINERAL_NOTES_PATH):
        return []
    try:
        with open(MINERAL_NOTES_PATH, "r", encoding="utf-8") as handle:
            notes = json.load(handle)
        return notes if isinstance(notes, list) else []
    except Exception:
        return []


def _save_mineral_notes(notes):
    os.makedirs(os.path.dirname(MINERAL_NOTES_PATH), exist_ok=True)
    with open(MINERAL_NOTES_PATH, "w", encoding="utf-8") as handle:
        json.dump(notes, handle, indent=2)


def _serialize_note(note):
    return {
        "id": note.get("id"),
        "mineral": note.get("mineral"),
        "testType": note.get("testType", ""),
        "result": note.get("result", ""),
        "feeling": note.get("feeling", ""),
        "note": note.get("note", ""),
        "entryDate": note.get("entryDate"),
        "createdAt": note.get("createdAt"),
        "source": note.get("source", "user")
    }


def _extract_first_number(value):
    if value is None:
        return None
    text = str(value)
    match = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group())
    except Exception:
        return None


def _build_lab_note(result, symbol):
    return {
        "id": f"lab-{result['key']}-{result['date']}",
        "mineral": symbol,
        "testType": result["name"],
        "result": f"{result['value']} {result['unit']}".strip(),
        "feeling": "",
        "note": "Imported from lab report",
        "entryDate": result["date"],
        "createdAt": f"{result['date']}T12:00:00",
        "source": "lab"
    }


def _notes_for_symbol(symbol):
    notes = [note for note in _load_mineral_notes() if note.get("mineral") == symbol]
    lab_notes = [
        _build_lab_note(result, symbol)
        for result in LAB_RESULTS
        if symbol in result.get("symbols", [])
    ]
    return notes + lab_notes


def _build_symbol_timeline(symbol):
    grouped = {}
    for result in LAB_RESULTS:
        if symbol in result.get("symbols", []) and isinstance(result.get("value"), (int, float)):
            key = result.get("key", result["name"])
            grouped.setdefault(key, {
                "key": key,
                "label": result["name"],
                "unit": result.get("unit", ""),
                "points": []
            })
            grouped[key]["points"].append({
                "date": result["date"],
                "value": float(result["value"]),
                "source": "lab"
            })

    for note in _load_mineral_notes():
        if note.get("mineral") != symbol:
            continue
        numeric = _extract_first_number(note.get("result", ""))
        if numeric is None:
            continue
        label = note.get("testType") or "Journal observation"
        key = f"journal:{label.lower()}"
        grouped.setdefault(key, {
            "key": key,
            "label": label,
            "unit": "",
            "points": []
        })
        grouped[key]["points"].append({
            "date": note.get("entryDate") or note.get("createdAt", "")[:10],
            "value": float(numeric),
            "source": "journal"
        })

    series = []
    for entry in grouped.values():
        points = [point for point in entry["points"] if point.get("date")]
        points.sort(key=lambda point: point.get("date", ""))
        if not points:
            continue
        latest = points[-1]
        delta = None
        if len(points) >= 2:
            delta = round(points[-1]["value"] - points[-2]["value"], 3)
        series.append({
            "key": entry["key"],
            "label": entry["label"],
            "unit": entry["unit"],
            "points": points,
            "latest": latest,
            "delta": delta
        })

    series.sort(key=lambda item: item["label"])

    return {
        "symbol": symbol,
        "series": series
    }


def _build_lab_snapshot():
    grouped = {}
    metadata = {}
    for result in LAB_RESULTS:
        key = result.get("key")
        if not key:
            continue
        grouped.setdefault(key, []).append({
            "date": result["date"],
            "value": float(result["value"])
        })
        metadata[key] = {
            "title": result["name"],
            "unit": result.get("unit", ""),
            "expectedRange": LAB_EXPECTED_RANGES.get(key)
        }

    slices = []
    for key in LAB_SNAPSHOT_KEYS:
        series = grouped.get(key, [])
        series.sort(key=lambda item: item["date"])
        if not series:
            continue
        latest = series[-1]
        previous = series[-2] if len(series) > 1 else None
        delta = None
        if previous:
            delta = round(latest["value"] - previous["value"], 3)
        slices.append({
            "key": key,
            "title": metadata[key]["title"],
            "unit": metadata[key]["unit"],
            "expectedRange": metadata[key]["expectedRange"],
            "latest": latest,
            "timeline": series,
            "delta": delta
        })
    return slices


@app.route('/')
def index():
    """Serve the main page with Three.js visualization."""
    return render_template('index.html')


@app.route('/minerals')
def minerals():
    """Serve the minerals periodic-style explorer page."""
    return render_template('minerals.html')


@app.route('/ai')
def ai_page():
    """Serve the AI workspace page."""
    return render_template('ai.html')


@app.route('/api/health')
def get_health():
    """API endpoint to get current health data."""
    data = fetch_health_data()
    return jsonify(data)


@app.route('/api/health/today')
def get_health_today():
    """API endpoint for today's health data (alias)."""
    data = fetch_health_data()
    return jsonify(data)


@app.route('/api/health/goals-grid')
def get_goals_grid():
    """API endpoint for GitHub-style daily goals heatmap."""
    days = 84
    try:
        days = int(request.args.get("days", days))
    except Exception:
        days = 84

    grid = _build_goals_grid(days=days)
    return jsonify({
        "days": len(grid),
        "targets": GOAL_TARGETS,
        "cells": grid
    })


@app.route('/api/minerals')
def get_minerals():
    """Return mineral table data."""
    return jsonify({
        "count": len(MINERALS),
        "minerals": MINERALS
    })


@app.route('/api/mineral-notes', methods=['GET', 'POST'])
def mineral_notes():
    """Get or create user notes for mineral-related tests and symptoms."""
    if request.method == 'GET':
        symbol = request.args.get("mineral", "").strip()
        notes = _load_mineral_notes()
        if symbol:
            notes = _notes_for_symbol(symbol)
        notes.sort(key=lambda note: note.get("createdAt", ""), reverse=True)
        return jsonify({"notes": [_serialize_note(note) for note in notes]})

    payload = request.get_json(silent=True) or {}
    symbol = str(payload.get("mineral", "")).strip()
    if symbol not in MINERAL_SYMBOLS:
        return jsonify({"error": "Unknown mineral symbol"}), 400

    entry_date = str(payload.get("entryDate", "")).strip() or datetime.now().date().isoformat()
    note = {
        "id": int(datetime.now().timestamp() * 1000),
        "mineral": symbol,
        "testType": str(payload.get("testType", "")).strip(),
        "result": str(payload.get("result", "")).strip(),
        "feeling": str(payload.get("feeling", "")).strip(),
        "note": str(payload.get("note", "")).strip(),
        "entryDate": entry_date,
        "createdAt": datetime.now().isoformat()
    }
    notes = _load_mineral_notes()
    notes.append(note)
    _save_mineral_notes(notes)
    return jsonify({"note": _serialize_note(note)}), 201


@app.route('/api/mineral-timeline')
def mineral_timeline():
    symbol = request.args.get("mineral", "").strip()
    if symbol not in MINERAL_SYMBOLS:
        return jsonify({"error": "Unknown mineral symbol"}), 400
    return jsonify(_build_symbol_timeline(symbol))


@app.route('/api/health/lab-snapshot')
def get_lab_snapshot():
    return jsonify({
        "reportDate": "2025-12-18",
        "slices": _build_lab_snapshot()
    })


@app.route('/api/ai/context')
def get_ai_context():
    """Aggregate data from all app views for AI workflows."""
    days = 30
    try:
        days = int(request.args.get("days", days))
    except Exception:
        days = 30

    notes = _load_mineral_notes()
    notes.sort(key=lambda note: note.get("createdAt", ""), reverse=True)
    return jsonify({
        "generatedAt": datetime.now().isoformat(),
        "health": fetch_health_data(),
        "goalsGrid": {
            "days": days,
            "targets": GOAL_TARGETS,
            "cells": _build_goals_grid(days=days)
        },
        "labSnapshot": {
            "reportDate": "2025-12-18",
            "slices": _build_lab_snapshot()
        },
        "minerals": {
            "count": len(MINERALS),
            "minerals": MINERALS
        },
        "mineralNotes": {
            "count": len(notes),
            "notes": [_serialize_note(note) for note in notes]
        }
    })


@app.route('/api/ai/health-raw')
def get_ai_health_raw():
    """Proxy raw health API responses for AI workflows."""
    if not HEALTH_API_TOKEN:
        return jsonify({"error": "No API token configured"}), 503

    mode = (request.args.get("mode") or "today").strip().lower()
    date_str = (request.args.get("date") or "").strip()

    if mode not in {"today", "latest", "date"}:
        return jsonify({"error": "Invalid mode. Use today, latest, or date."}), 400
    if mode == "date" and not date_str:
        return jsonify({"error": "date is required when mode=date (YYYY-MM-DD)."}), 400

    try:
        if mode == "today":
            url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}/today"
        elif mode == "latest":
            url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}/latest"
        else:
            url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}?date={date_str}"

        response = requests.get(url, timeout=10)
        if response.status_code == 404:
            return jsonify({"error": "No data found", "mode": mode, "date": date_str}), 404
        response.raise_for_status()
        payload = response.json()
        normalized = _normalize_health_payload(payload)
        return jsonify({
            "mode": mode,
            "date": date_str if mode == "date" else normalized.get("sourceDate"),
            "raw": payload,
            "normalized": normalized
        })
    except requests.RequestException as exc:
        return jsonify({"error": str(exc), "mode": mode, "date": date_str}), 502
    except Exception as exc:
        return jsonify({"error": str(exc), "mode": mode, "date": date_str}), 500


@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files."""
    return send_from_directory('static', filename)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
