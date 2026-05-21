import io
import os
from typing import Any

import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash")
MAX_IMAGE_SIZE_MB = int(os.getenv("MAX_IMAGE_SIZE_MB", "10"))

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel(GEMINI_MODEL)

app = FastAPI(
    title="NutriFit AI Calorie Tracker Backend",
    description="Food image analysis API powered by Gemini.",
    version="1.0.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


ANALYSIS_PROMPT = """
You are a certified Food & Nutrition Expert and Diet Analyst.
Analyze the uploaded food image and provide a complete nutritional and health evaluation.

Your response must include the following:

1. Total number of food items visible in the image
2. Name and identification of each food item
3. Estimated portion size and serving quantity of each item
4. Estimated calories per item and total calories of the whole plate
5. Macronutrient breakdown for each item (Carbohydrates, Protein, Fats)
6. Micronutrient estimation (Vitamins, Minerals - mention key ones)
7. Ingredients used in each item (list major and common ingredients)
8. Cooking method detected (fried, baked, grilled, raw, etc.)
9. Sugar, Saturated Fat, Sodium level estimation (Low/Moderate/High)
10. Dietary classification (Vegetarian, Vegan, Non-Veg, Gluten-Free, etc.)
11. Health Impact Analysis:
    - Benefits of consuming this meal
    - Potential health risks or negative effects
12. Suitability for different health conditions/diets:
    - Diabetes
    - Weight loss
    - Cholesterol/Heart health
    - High BP/Hypertension
13. Recommended serving frequency (Daily / Occasionally / Rarely)
14. Healthy improvement suggestions:
    - Ingredients to replace
    - Better cooking alternatives
15. Hydration recommendation (if the meal is heavy/spicy/salty)

Return the result as clear markdown with concise bullet points and tables where useful.
Mention that all calorie and nutrition values are visual estimates, not medical advice.
"""


def _validate_api_key() -> None:
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured on the server.",
        )


def _open_image(image_bytes: bytes) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.verify()
        return Image.open(io.BytesIO(image_bytes))
    except UnidentifiedImageError as exc:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is not a valid image.",
        ) from exc


def analyze_food_attributes(image: Image.Image) -> str:
    result = model.generate_content([ANALYSIS_PROMPT, image])
    if not result.text:
        raise HTTPException(
            status_code=502,
            detail="Gemini returned an empty analysis.",
        )
    return result.text.strip()


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "NutriFit AI Calorie Tracker Backend",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "gemini_configured": bool(GEMINI_API_KEY),
        "model": GEMINI_MODEL,
    }


@app.post("/api/analyze-food")
async def analyze_food(file: UploadFile = File(...)) -> dict[str, Any]:
    _validate_api_key()

    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and WEBP images are supported.",
        )

    image_bytes = await file.read()
    max_bytes = MAX_IMAGE_SIZE_MB * 1024 * 1024

    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    if len(image_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Image is too large. Max size is {MAX_IMAGE_SIZE_MB} MB.",
        )

    image = _open_image(image_bytes)

    try:
        analysis = analyze_food_attributes(image)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Food analysis failed: {exc}",
        ) from exc

    return {
        "success": True,
        "filename": file.filename,
        "content_type": file.content_type,
        "analysis": analysis,
    }
