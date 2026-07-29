from flask import Flask, render_template, request, jsonify
import os
import json
import requests
import base64
from datetime import datetime
from urllib.parse import quote

app = Flask(__name__)

# =====================================================
# Configuration
# =====================================================

DEPLOYMENT_FOLDER = "deployments"
os.makedirs(DEPLOYMENT_FOLDER, exist_ok=True)

AZDO_ORG = "yitcorp"
AZDO_PROJECT = "YIT Azure Infra"
AZDO_PIPELINE_ID = 515

# Replace with NEW PAT
# AZDO_PAT = ""


# =====================================================
# Trigger Azure DevOps Pipeline
# =====================================================
def trigger_pipeline(data):

    project_name = quote(AZDO_PROJECT)

    url = (
        f"https://dev.azure.com/"
        f"{AZDO_ORG}/"
        f"{project_name}/"
        f"_apis/pipelines/"
        f"{AZDO_PIPELINE_ID}/runs"
        f"?api-version=7.1-preview.1"
    )

    auth = base64.b64encode(
        f":{AZDO_PAT}".encode()
    ).decode()

    headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/json"
    }

    payload = {
        "templateParameters": {
            "resourceGroupName":
                data["resourceGroupName"],

            "location":
                data["location"],

            "tags":
                json.dumps(data["tags"])
        }
    }

    print("\n=== PIPELINE PAYLOAD ===")
    print(json.dumps(payload, indent=4))

    response = requests.post(
        url,
        headers=headers,
        json=payload
    )

    print("\n=== PIPELINE RESPONSE ===")
    print(response.status_code)
    print(response.text)

    return response


# =====================================================
# UI Route
# =====================================================

@app.route("/")
def home():
    return render_template("index.html")


# =====================================================
# Save Deployment
# =====================================================

@app.route("/save-deployment", methods=["POST"])
def save_deployment():

    try:

        data = request.get_json()

        print("\n========== DEPLOYMENT REQUEST ==========")
        print(json.dumps(data, indent=4))
        print("========================================")

        rg_name = data.get(
            "resourceGroupName",
            "resource-group"
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        filename = f"{rg_name}_{timestamp}.json"

        filepath = os.path.join(
            DEPLOYMENT_FOLDER,
            filename
        )

        with open(filepath, "w") as file:
            json.dump(
                data,
                file,
                indent=4
            )

        print(
            f"JSON saved successfully: {filepath}"
        )

        # Trigger Azure DevOps Pipeline

        pipeline_response = trigger_pipeline(data)

        run_id = None

        try:

            response_json = (
                pipeline_response.json()
            )

            print(
                "\n========== FULL RESPONSE =========="
            )

            print(
                json.dumps(
                    response_json,
                    indent=4
                )
            )

            run_id = response_json.get("id")

            print(
                f"\nPipeline Run ID: {run_id}"
            )

        except Exception as ex:

            print(
                "\nUnable to parse JSON response"
            )

            print(str(ex))

        return jsonify({
            "success": True,
            "file": filename,
            "pipelineRunId": run_id
        })

    except Exception as ex:

        print(
            "\nERROR:",
            str(ex)
        )

        return jsonify({
            "success": False,
            "error": str(ex)
        }), 500


# =====================================================
# Main
# =====================================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )