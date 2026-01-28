import joblib
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer
import numpy as np

def verticalEcommerceAnalytics():
    # Load model and calibrator
    model = joblib.load("lightgbm_model_vertical_ecommerce.pkl")
    calibrator = joblib.load("calibration_vertical.pkl")
    
    # Load and preprocess dataset
    df = pd.read_csv("processed_advertiser_1458.csv")
    
    categorical_columns = [
        'hour', 'day_of_the_week', 'is_weekend', 'part_of_the_day',
        'ip_subnet_hash', 'Domain_Cat',
        'os_family', 'browser_family', 'device_type', 'Region_ID',
        'City_ID', 'Ad_Exchange', 'Ad_Slot_ID_grouped', 'ad_slot_visibility',
        'Ad_Slot_Format', 'Creative_ID'
    ]
    
    # Multi-hot encode User_Profile_IDs
    df['User_Profile_IDs'] = df['User_Profile_IDs'].fillna("")
    df['User_Profile_IDs'] = df['User_Profile_IDs'].apply(lambda x: [i.strip() for i in x.split(',') if i.strip()])
    
    mlb = MultiLabelBinarizer()
    user_profile_encoded = pd.DataFrame(
        mlb.fit_transform(df['User_Profile_IDs']),
        columns=[f"User_Profile_{id_}" for id_ in mlb.classes_],
        index=df.index
    )
    
    # Convert categoricals to category dtype
    for col in categorical_columns:
        df[col] = df[col].astype('category')
    
    # Merge encoded user profiles back into main DataFrame
    df = pd.concat([df.drop('User_Profile_IDs', axis=1), user_profile_encoded], axis=1)
    
    # Split into features and target
    X = df.drop(columns=["Click"])
    y = df["Click"]
    
    # Predict probabilities
    raw_preds = model.predict(X)
    calibrated_preds = calibrator.predict_proba(X)[:, 1]

    # Compute average CTR (clicks / impressions)
    avg_ctr = y.mean()
    print("Average CTR:", avg_ctr)

    # Calculate bid price
    base_bid = 0.1
    bids = base_bid * (1 + np.log1p(calibrated_preds / calibrated_preds.mean()))

    # Summarize results
    print("Raw prediction example:", raw_preds[:5])
    print("Calibrated prediction example:", calibrated_preds[:5])
    print("Bids example:", bids[:5])
    print("Mean bid:", np.mean(bids))
    print("Max bid:", np.max(bids))
    print("Min bid:", np.min(bids))

    # You can also return these as JSON in an API later
    return {
        "avg_ctr": float(avg_ctr),
        "avg_bid": float(np.mean(bids)),
        "max_bid": float(np.max(bids)),
        "min_bid": float(np.min(bids)),
        "bid_distribution": bids.tolist()[:100],  # truncate if needed
    }
