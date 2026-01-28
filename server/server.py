from flask import Flask
from flask_cors import CORS
from predictRoute import predict
from verticalEcommerceRoutes import verticalEcommerceAnalytics

app = Flask(__name__)
CORS(app)

app.route("/predict", methods=["POST"])(predict)

app.route("/analytics/verticalEcommerce", methods=["GET"])(verticalEcommerceAnalytics)

if __name__ == "__main__":
    app.run(port=5000, debug=True)
