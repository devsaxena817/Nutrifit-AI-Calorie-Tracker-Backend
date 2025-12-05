import streamlit as st
import google.generativeai as genai
import os
import PIL.Image
from dotenv import load_dotenv

load_dotenv()

# SET API KEY
os.environ['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY')
genai.configure(api_key=os.environ['GEMINI_API_KEY'])

# LOAD MODEL
model=genai.GenerativeModel("models/gemini-2.5-flash")

# CUSTOM FUNCTION
def analyze_food_attributes(image):
    prompt="""
    You are a certified Food & Nutrition Expert and Diet Analyst.  
    Analyze the uploaded food image and provide a complete nutritional and health evaluation.
    
    Your response must include the following:
    
    1. Total number of food items visible in the image
    2. Name and identification of each food item
    3. Estimated portion size and serving quantity of each item
    4. Estimated calories per item and total calories of the whole plate
    5. Macronutrient breakdown for each item (Carbohydrates, Protein, Fats)
    6. Micronutrient estimation (Vitamins, Minerals — mention key ones)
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
    14. Healthy improvement suggestions
        - Ingredients to replace
        - Better cooking alternatives
    15. Hydration recommendation (if the meal is heavy/spicy/salty)
    
    Format the result clearly with bullet points, tables, and concise health explanations.  
    Be accurate, practical, and informative.
    """
    result = model.generate_content([prompt,image])

    return result.text.strip()

# APP CREATION
st.title("FOOD AND ITS CALORIE DETECTOR")
st.write("upload an image of food item or plate to detect its calories")

# IMAGE UPLOAD
uploaded_file=st.file_uploader("Upload an Image",type=["jpg","jpeg","png"])

if uploaded_file:
    img=PIL.Image.open(uploaded_file)
    food_info=analyze_food_attributes(img)
    
    col1, col2 = st.columns(2)

    with col1:
        st.image(img, caption="Uploaded Food Image", use_container_width=True)
    with col2:
        st.subheader("Food Analysis Result")
        st.write(food_info)
