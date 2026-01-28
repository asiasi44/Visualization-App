from flask import jsonify, request
import pandas as pd
import joblib

# Load trained LightGBM models
verticalEcommerceModel = joblib.load("lightgbm_model_vertical_ecommerce.pkl")
oilModel = joblib.load("lightgbm_model_oil.pkl")
tireModel = joblib.load("lightgbm_model_tire.pkl")

# Load calibration models (trained separately)
verticalCalib = joblib.load("calibration_vertical.pkl")
oilCalib = joblib.load("calibration_oil.pkl")
tireCalib = joblib.load("calibration_tire.pkl")

# Mapping dictionaries
REGION_NAME_TO_ID = {
    "unknown": "0",
    "beijing": "1",
    "tianjin": "2",
    "hebei": "3",
    "shanxi": "15"
}

INTEREST_NAME_TO_PROFILE = {
    "entertainment": "10063",
    "eduation": "13678",
    "automobile": "13042",
    "clothing shoes, bags": "11278",
    "IT": "10052",
    "beauty and personal care": "11379",
}

OS_NAME_TO_FAMILY = {
    "windows": "Windows",
    "ios": "iOS",
    "linux": "Linux",
    "mac": "Mac",
    "android": "Android"
}

dummy_data = {
    'hour': [1],
    'minute': [27.71],
    'day_of_the_week': [2],
    'is_weekend': [0],
    'part_of_the_day': ['afternoon'],
    'os_family': ['Mac'],
    'browser_family': ['Safari'],
    'device_type': ['desktop'],
    'ip_subnet_hash': ['Other'],
    'Region_ID': ['0'],
    'City_ID': ['0'],
    'Ad_Exchange': ['2'],
    'Domain_Cat': ['Other'],
    'Ad_Slot_ID_grouped': ['Other'],
    'ad_slot_width': [568.8276],
    'ad_slot_height': [195.131],
    'ad_slot_ratio': [5.203],
    'ad_slot_area': [79034.61],
    'ad_slot_visibility': ['0'],
    'Ad_Slot_Format': ['1'],
    'Ad_Slot_Floor_Price': [200.428],
    'Creative_ID': ['e1b0b6fb39abeb138c0b1e37c5f6d777'],
    # Multi-hot encoded user profiles
    'User_Profile_10006': [0],
    'User_Profile_10024': [0],
    'User_Profile_10031': [0],
    'User_Profile_10048': [0],
    'User_Profile_10052': [0],
    'User_Profile_10057': [0],
    'User_Profile_10059': [0],
    'User_Profile_10063': [0],
    'User_Profile_10067': [0],
    'User_Profile_10074': [0],
    'User_Profile_10075': [0],
    'User_Profile_10076': [0],
    'User_Profile_10077': [0],
    'User_Profile_10079': [0],
    'User_Profile_10083': [0],
    'User_Profile_10093': [0],
    'User_Profile_10102': [0],
    'User_Profile_10110': [0],
    'User_Profile_10111': [0],
    'User_Profile_10684': [0],
    'User_Profile_11092': [0],
    'User_Profile_11278': [0],
    'User_Profile_11379': [0],
    'User_Profile_11423': [0],
    'User_Profile_11512': [0],
    'User_Profile_11576': [0],
    'User_Profile_11632': [0],
    'User_Profile_11680': [0],
    'User_Profile_11724': [0],
    'User_Profile_11944': [0],
    'User_Profile_13042': [0],
    'User_Profile_13403': [0],
    'User_Profile_13496': [0],
    'User_Profile_13678': [0],
    'User_Profile_13776': [0],
    'User_Profile_13800': [0],
    'User_Profile_13866': [0],
    'User_Profile_13874': [0],
    'User_Profile_14273': [0],
    'User_Profile_16593': [0],
    'User_Profile_16617': [0],
    'User_Profile_16661': [0],
    'User_Profile_16706': [0],
}

categorical_cols = [
    'hour', 'day_of_the_week', 'is_weekend', 'part_of_the_day',
    'os_family', 'browser_family', 'device_type', 'ip_subnet_hash',
    'Region_ID', 'City_ID', 'Ad_Exchange', 'Domain_Cat',
    'Ad_Slot_ID_grouped', 'ad_slot_visibility', 'Ad_Slot_Format',
    'Creative_ID'
]

def predict():
    data = request.get_json()

    # Create a DataFrame from dummy_data
    input_df = pd.DataFrame(dummy_data).copy()

    # --- Update region ---
    region = data.get("region", "unknown").lower()
    input_df.at[0, "Region_ID"] = REGION_NAME_TO_ID.get(region, "0")

    # --- Update OS ---
    os_name = data.get("os", "unknown").lower()
    input_df.at[0, "os_family"] = OS_NAME_TO_FAMILY.get(os_name, "Other")

    # --- Update device type ---
    if "device_type" in data:
        input_df.at[0, "device_type"] = data["device_type"]

    # --- Update ad size (width/height/ratio/area) ---
    ad_width = float(data.get("ad_width", 568.8276))
    ad_height = float(data.get("ad_height", 195.131))
    input_df.at[0, "ad_slot_width"] = ad_width
    input_df.at[0, "ad_slot_height"] = ad_height
    input_df.at[0, "ad_slot_ratio"] = round(ad_width / ad_height, 3) if ad_height != 0 else 0
    input_df.at[0, "ad_slot_area"] = round(ad_width * ad_height, 2)

    # --- Reset and update interests ---
    for col in input_df.columns:
        if col.startswith("User_Profile_"):
            input_df.at[0, col] = 0

    interests = data.get("interests", [])
    for interest in interests:
        profile_id = INTEREST_NAME_TO_PROFILE.get(interest)
        if profile_id:
            col_name = f"User_Profile_{profile_id}"
            if col_name in input_df.columns:
                input_df.at[0, col_name] = 1

    # --- Ensure proper categorical types ---
    for col in categorical_cols:
        input_df[col] = input_df[col].astype("category")

    # Predict raw probabilities from LightGBM
    vertical_raw = verticalEcommerceModel.predict(input_df)[0]
    oil_raw = oilModel.predict(input_df)[0]
    tire_raw = tireModel.predict(input_df)[0]

    # Calibrate probabilities
    vertical_calibrated = verticalCalib.predict_proba(input_df)[0][1]
    oil_calibrated = oilCalib.predict_proba(input_df)[0][1]
    tire_calibrated = tireCalib.predict_proba(input_df)[0][1]

    return jsonify({
        "verticalEcommerceModelPredictionRaw": float(vertical_raw),
        "verticalEcommerceModelPredictionCalibrated": float(vertical_calibrated),
        "oilModelPredictionRaw": float(oil_raw),
        "oilModelPredictionCalibrated": float(oil_calibrated),
        "tireModelPredictionRaw": float(tire_raw),
        "tireModelPredictionCalibrated": float(tire_calibrated)
    })
