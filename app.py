
import logging
import os
import pandas as pd

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "campus-energy-project"

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DATA_FILE = os.path.join(UPLOAD_FOLDER, "campus_energy.csv")

DEMO_DATA = [
    {"Date": "2026-01-01", "Building": "Library", "Energy_kWh": 120},
    {"Date": "2026-01-01", "Building": "Computer Lab", "Energy_kWh": 250},
    {"Date": "2026-01-01", "Building": "Hostel", "Energy_kWh": 300},
    {"Date": "2026-01-02", "Building": "Library", "Energy_kWh": 130},
    {"Date": "2026-01-02", "Building": "Computer Lab", "Energy_kWh": 270},
    {"Date": "2026-01-02", "Building": "Hostel", "Energy_kWh": 320},
    {"Date": "2026-01-03", "Building": "Library", "Energy_kWh": 110},
    {"Date": "2026-01-03", "Building": "Computer Lab", "Energy_kWh": 240},
    {"Date": "2026-01-03", "Building": "Hostel", "Energy_kWh": 310},
    {"Date": "2026-01-04", "Building": "Library", "Energy_kWh": 125},
    {"Date": "2026-01-04", "Building": "Computer Lab", "Energy_kWh": 260},
    {"Date": "2026-01-04", "Building": "Hostel", "Energy_kWh": 305},
    {"Date": "2026-01-05", "Building": "Library", "Energy_kWh": 115},
    {"Date": "2026-01-05", "Building": "Computer Lab", "Energy_kWh": 255},
    {"Date": "2026-01-05", "Building": "Hostel", "Energy_kWh": 330},
]


def save_demo_data():
    pd.DataFrame(DEMO_DATA).to_csv(DATA_FILE, index=False)


def load_data():
    if not os.path.exists(DATA_FILE):
        save_demo_data()

    df = pd.read_csv(DATA_FILE)

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Energy_kWh"] = pd.to_numeric(
        df["Energy_kWh"], errors="coerce"
    )
    df["Building"] = df["Building"].astype(str).str.strip()

    df = df.dropna(subset=["Date", "Energy_kWh"])
    df = df[
        (df["Energy_kWh"] >= 0) &
        (df["Building"] != "")
    ]

    return df


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/dashboard")
def dashboard_data():
    try:
        df = load_data()

        start = request.args.get("start")
        end = request.args.get("end")

        if start:
            df = df[df["Date"] >= pd.to_datetime(start)]

        if end:
            df = df[df["Date"] <= pd.to_datetime(end)]

        if df.empty:
            return jsonify({"empty": True})

        total = df["Energy_kWh"].sum()

        daily = df.groupby(
            df["Date"].dt.strftime("%Y-%m-%d")
        )["Energy_kWh"].sum().sort_index()

        buildings = df.groupby(
            "Building"
        )["Energy_kWh"].sum().sort_values(ascending=False)

        return jsonify({
            "empty": False,
            "total_energy": round(float(total), 2),
            "average_daily": round(float(daily.mean()), 2),
            "building_count": int(df["Building"].nunique()),
            "highest_building": str(buildings.index[0]),
            "building_labels": buildings.index.tolist(),
            "building_values": buildings.tolist(),
            "date_labels": daily.index.tolist(),
            "daily_values": daily.tolist(),
            "records": [
                {
                    "date": row["Date"].strftime("%Y-%m-%d"),
                    "building": row["Building"],
                    "energy": float(row["Energy_kWh"])
                }
                for _, row in df.sort_values(
                    "Date", ascending=False
                ).head(12).iterrows()
            ]
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 400


@app.route("/upload", methods=["POST"])
def upload_file():
    file = request.files.get("file")

    if not file or file.filename == "":
        flash("Please select a CSV file.", "error")
        return redirect("/")

    if not file.filename.lower().endswith(".csv"):
        flash("Only CSV files are allowed.", "error")
        return redirect("/")

    temp_path = os.path.join(
        UPLOAD_FOLDER,
        secure_filename(file.filename)
    )

    try:
        file.save(temp_path)
        df = pd.read_csv(temp_path)

        required = {"Date", "Building", "Energy_kWh"}

        if not required.issubset(df.columns):
            raise ValueError("CSV columns are incorrect.")

        df["Date"] = pd.to_datetime(
            df["Date"], errors="coerce"
        )
        df["Energy_kWh"] = pd.to_numeric(
            df["Energy_kWh"], errors="coerce"
        )

        df = df.dropna(
            subset=["Date", "Energy_kWh"]
        )

        df = df[df["Energy_kWh"] >= 0]

        if df.empty:
            raise ValueError("No valid data found.")

        df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
        df.to_csv(DATA_FILE, index=False)

        flash("Dataset uploaded successfully!", "success")

    except Exception as error:
        flash(str(error), "error")

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return redirect("/")


@app.route("/reset")
def reset_data():
    save_demo_data()
    flash("Demo data restored.", "success")
    return redirect("/")


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    app.run(debug=True, use_reloader=False)
