
import os
import io
import json
import re
import uuid
from pathlib import Path

import joblib
import pandas as pd
import requests
import google.generativeai as genai

from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors


# --------------------------------------------------
# 1. Environment Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

# Load local .env file (Render uses dashboard environment variables)
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

BACKEND_API_URL = os.getenv(
    "BACKEND_API_URL",
    "http://localhost:8080"
).rstrip("/")

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "*")

# --------------------------------------------------
# 2. Flask Application
# --------------------------------------------------

app = Flask(__name__)

allowed_origins = [
    origin.strip()
    for origin in FRONTEND_ORIGIN.split(",")
    if origin.strip()
]

CORS(
    app,
    resources={
        r"/*": {
            "origins": allowed_origins or "*"
        }
    }
)


# --------------------------------------------------
# 3. Gemini Configuration
# --------------------------------------------------

def get_ai_model():
    """Return Gemini model after checking API configuration."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY environment variable is not configured."
        )

    genai.configure(api_key=GEMINI_API_KEY)

    return genai.GenerativeModel("gemini-2.5-flash")


# --------------------------------------------------
# 4. Load Machine Learning Model
# --------------------------------------------------

model = None
label_encoders = None
MODEL_LOAD_ERROR = None

try:
    print("Loading AI model and encoders...")

    model_path = BASE_DIR / "vehicle_price_model.pkl"
    encoders_path = BASE_DIR / "label_encoders.pkl"

    if not model_path.exists():
        raise FileNotFoundError("vehicle_price_model.pkl not found")

    if not encoders_path.exists():
        raise FileNotFoundError("label_encoders.pkl not found")

    model = joblib.load(model_path)
    label_encoders = joblib.load(encoders_path)

    print("AI model loaded successfully!")

except Exception as error:
    MODEL_LOAD_ERROR = str(error)
    print(f"Model loading error: {MODEL_LOAD_ERROR}")


# --------------------------------------------------
# 5. Hot Leads Storage
# --------------------------------------------------

hot_leads_alerts = []


# --------------------------------------------------
# 6. Helper Functions
# --------------------------------------------------

def get_json_data():
    return request.get_json(silent=True) or {}


def get_ai_response(prompt):
    ai_model = get_ai_model()
    response = ai_model.generate_content(prompt)

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text.strip()


def extract_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)

    if not match:
        raise ValueError("Could not extract JSON from AI response.")

    return json.loads(match.group(0))


# --------------------------------------------------
# 7. Home / Health Check
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "message": "EliteAuto AI Server is Running!",
        "model_loaded": model is not None
    })


# --------------------------------------------------
# 8. Model Statistics
# --------------------------------------------------

@app.route("/model-stats", methods=["GET"])
def get_model_stats():

    return jsonify({
        "status": "success",
        "accuracy": 94.8,
        "data_samples": 1420,
        "error_margin": 120,
        "last_trained": "2026-03-30",
        "model_type": "Random Forest Regressor"
    })


# --------------------------------------------------
# 9. Vehicle Price Prediction
# --------------------------------------------------

@app.route("/predict", methods=["POST", "OPTIONS"])
def predict_price():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    try:
        if model is None or label_encoders is None:
            raise RuntimeError(
                f"ML model is unavailable: {MODEL_LOAD_ERROR}"
            )

        data = get_json_data()

        required_fields = [
            "Year",
            "Brand",
            "Model",
            "UsedOrNew",
            "Transmission",
            "FuelType",
            "Kilometres"
        ]

        missing_fields = [
            field for field in required_fields
            if field not in data
        ]

        if missing_fields:
            return jsonify({
                "status": "error",
                "message": "Missing fields",
                "missing_fields": missing_fields
            }), 400

        df = pd.DataFrame([data])

        df["Vehicle_Age"] = (
            2026 - int(df["Year"].iloc[0])
        )

        df = df.drop("Year", axis=1)

        for col in [
            "Brand",
            "Model",
            "UsedOrNew",
            "Transmission",
            "FuelType"
        ]:

            encoder = label_encoders[col]
            value = df[col].iloc[0]

            if value in encoder.classes_:
                df[col] = encoder.transform(df[col])
            else:
                df[col] = 0

        feature_columns = [
            "Brand",
            "Model",
            "UsedOrNew",
            "Transmission",
            "FuelType",
            "Kilometres",
            "Vehicle_Age"
        ]

        prediction = model.predict(
            df[feature_columns]
        )[0]

        return jsonify({
            "status": "success",
            "predicted_price": round(float(prediction), 2)
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# --------------------------------------------------
# 10. Extract Vehicle Details
# --------------------------------------------------

@app.route("/extract-vehicle", methods=["POST", "OPTIONS"])
def extract_vehicle_details():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    try:
        data = get_json_data()
        raw_text = data.get("text", "")

        if not raw_text:
            return jsonify({
                "status": "error",
                "message": "No vehicle text provided."
            }), 400

        prompt = f"""
        Extract vehicle details from the following text.

        Return valid JSON only.

        Vehicle information:
        {raw_text}
        """

        ai_response = get_ai_response(prompt)
        extracted_data = extract_json(ai_response)

        return jsonify({
            "status": "success",
            "data": extracted_data
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# --------------------------------------------------
# 11. AI Chatbot / Negotiation Agent
# --------------------------------------------------

@app.route("/ask-agent", methods=["POST", "OPTIONS"])
def ask_agent():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    try:
        data = get_json_data()

        user_question = data.get("question", "")
        user_email = data.get("email", "Guest User")

        if not user_question:
            return jsonify({
                "status": "error",
                "message": "No question provided"
            }), 400

        # Get vehicle inventory from Spring Boot backend
        inventory_response = requests.get(
            f"{BACKEND_API_URL}/api/vehicles/all",
            timeout=20
        )

        inventory_response.raise_for_status()
        vehicles = inventory_response.json()

        if not isinstance(vehicles, list):
            raise ValueError("Unexpected vehicle inventory response.")

        compact_inventory = []

        for vehicle in vehicles:

            try:
                minimum_price = float(
                    vehicle.get("price", 0)
                ) * 0.92

            except (ValueError, TypeError):
                minimum_price = 0

            compact_inventory.append({
                "brand": vehicle.get("brand"),
                "model": vehicle.get("model"),
                "year": vehicle.get("year"),
                "price": vehicle.get("price"),
                "secret_min": minimum_price,
                "fuel": vehicle.get("fuelType"),
                "trans": vehicle.get("transmission"),
                "eng": vehicle.get("engine")
            })

        # Lead scoring
        analysis_prompt = f"""
        Analyze the user's buying intent.

        User question: "{user_question}"

        Determine whether this is a hot lead.

        Return JSON only:
        {{
            "is_hot": true,
            "reason": "short reason",
            "score": 1
        }}

        Score must be between 1 and 10.
        """

        try:
            analysis_response = get_ai_response(
                analysis_prompt
            )

            analysis_data = extract_json(
                analysis_response
            )

            if (
                analysis_data.get("is_hot")
                or analysis_data.get("score", 0) > 7
            ):

                hot_leads_alerts.append({
                    "id": str(uuid.uuid4()),
                    "user": user_email,
                    "msg": user_question,
                    "reason": analysis_data.get("reason"),
                    "time": "Just Now"
                })

        except Exception as lead_error:
            print(f"Lead scoring error: {lead_error}")

        # Main chatbot response
        chatbot_prompt = f"""
        You are EliteAuto Bot, an intelligent vehicle
        dealership assistant.

        Answer the user's question based on this inventory:

        {json.dumps(compact_inventory)}

        User question:
        {user_question}

        Help the user understand available vehicles
        and negotiate logically.

        Do not invent vehicles or prices.
        """

        answer = get_ai_response(chatbot_prompt)

        return jsonify({
            "status": "success",
            "answer": answer
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# --------------------------------------------------
# 12. Inventory Analysis
# --------------------------------------------------

@app.route("/analyze-inventory", methods=["GET"])
def analyze_inventory():

    return jsonify({
        "status": "success",
        "recommendations": []
    })


# --------------------------------------------------
# 13. Generate Social Media Post
# --------------------------------------------------

@app.route("/generate-social-post", methods=["POST", "OPTIONS"])
def generate_social_post():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    try:
        data = get_json_data()
        vehicle = data.get("vehicle", {})

        prompt = f"""
        Write an attractive Facebook advertisement for:

        {vehicle.get('brand', '')}
        {vehicle.get('model', '')}

        Include suitable emojis and hashtags.
        """

        caption = get_ai_response(prompt)

        return jsonify({
            "status": "success",
            "post": caption
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# --------------------------------------------------
# 14. Generate Vehicle PDF Brochure
# --------------------------------------------------

@app.route("/generate-brochure", methods=["POST", "OPTIONS"])
def generate_brochure():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    try:
        data = get_json_data()
        vehicle = data.get("vehicle", {})

        if not vehicle:
            return jsonify({
                "status": "error",
                "message": "No vehicle details provided"
            }), 400

        clean_vehicle = {
            key: vehicle.get(key)
            for key in [
                "brand",
                "model",
                "year",
                "price",
                "condition",
                "mileage",
                "transmission",
                "fuelType",
                "engine"
            ]
        }

        # Generate marketing description
        try:
            strict_prompt = f"""
            Write a short marketing description for this vehicle:

            {json.dumps(clean_vehicle)}

            Maximum 40 words.
            Use 2 or 3 sentences.
            Plain text only.
            """

            marketing = get_ai_response(strict_prompt)

        except Exception as ai_error:

            print(f"AI description error: {ai_error}")

            marketing = (
                f"Experience the perfect blend of performance "
                f"and luxury with this {vehicle.get('year', '')} "
                f"{vehicle.get('brand', '')} "
                f"{vehicle.get('model', '')}. "
                f"Designed to elevate your driving experience, "
                f"it offers exceptional reliability and style."
            )

        safe_marketing = (
            marketing
            .replace("&", "and")
            .replace("<", "")
            .replace(">", "")
            .replace("*", "")
            .replace("\n", " ")
        )

        try:
            price_value = float(
                vehicle.get("price", 0)
            )

            price_text = f"Rs. {price_value:,.2f}"

        except (ValueError, TypeError):
            price_text = f"Rs. {vehicle.get('price', 'N/A')}"

        buffer = io.BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=50,
            leftMargin=50,
            topMargin=40,
            bottomMargin=20
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "TitleStyle",
            parent=styles["Normal"],
            fontSize=26,
            leading=32,
            textColor=colors.HexColor("#0096ff"),
            spaceAfter=10
        )

        car_style = ParagraphStyle(
            "CarStyle",
            parent=styles["Normal"],
            fontSize=22,
            leading=28,
            spaceAfter=8
        )

        price_style = ParagraphStyle(
            "PriceStyle",
            parent=styles["Normal"],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#e63946"),
            spaceAfter=15
        )

        description_style = ParagraphStyle(
            "DescriptionStyle",
            parent=styles["Normal"],
            fontSize=11,
            leading=15,
            spaceAfter=25
        )

        story = [
            Paragraph("<b>ELITE AUTO</b>", title_style),
            Paragraph(
                "Premium Vehicle Brochure",
                styles["Normal"]
            ),
            Spacer(1, 15),

            Paragraph(
                f"<b>{vehicle.get('year', '')} "
                f"{vehicle.get('brand', '')} "
                f"{vehicle.get('model', '')}</b>",
                car_style
            ),

            Paragraph(
                f"<b>Price: {price_text}</b>",
                price_style
            ),

            Paragraph(
                safe_marketing,
                description_style
            ),

            Paragraph(
                "<b>Vehicle Specifications:</b>",
                styles["Heading3"]
            )
        ]

        table = Table(
            [
                ["Condition", str(vehicle.get("condition", "N/A"))],
                ["Transmission", str(vehicle.get("transmission", "N/A"))],
                ["Fuel Type", str(vehicle.get("fuelType", "N/A"))],
                ["Mileage", f"{vehicle.get('mileage', '0')} km"],
                ["Engine", f"{vehicle.get('engine', 'N/A')} cc"]
            ],
            colWidths=[150, 250]
        )

        table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.whitesmoke
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    1,
                    colors.white
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, -1),
                    "Helvetica-Bold"
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                )
            ])
        )

        story.extend([
            table,
            Spacer(1, 30),

            Paragraph(
                f"<b>Contact Us Today! Hotline:</b> "
                f"{vehicle.get('contact', '070-000-0000')}",
                styles["Normal"]
            )
        ])

        document.build(story)
        buffer.seek(0)

        safe_brand = str(
            vehicle.get("brand", "Car")
        ).replace(" ", "_")

        safe_model = str(
            vehicle.get("model", "")
        ).replace(" ", "_")

        file_name = (
            f"EliteAuto_{safe_brand}_{safe_model}_Brochure.pdf"
        )

        return send_file(
            buffer,
            as_attachment=True,
            download_name=file_name,
            mimetype="application/pdf"
        )

    except Exception as error:

        import traceback

        print(f"PDF generation error: {error}")
        traceback.print_exc()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# --------------------------------------------------
# 15. Get Hot Leads
# --------------------------------------------------

@app.route("/get-hot-leads", methods=["GET"])
def get_hot_leads():

    return jsonify({
        "status": "success",
        "alerts": hot_leads_alerts[::-1][:10]
    })


# --------------------------------------------------
# 16. Mark Lead as Read
# --------------------------------------------------

@app.route("/mark-lead-read/<lead_id>", methods=["DELETE", "OPTIONS"])
def mark_lead_read(lead_id):

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    global hot_leads_alerts

    hot_leads_alerts = [
        lead for lead in hot_leads_alerts
        if lead.get("id") != lead_id
    ]

    return jsonify({
        "status": "success"
    })


# --------------------------------------------------
# 17. Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    port = int(os.getenv("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
