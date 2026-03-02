from flask import Flask, request, jsonify, render_template, Response
from flask_cors import CORS
import mysql.connector
from datetime import date, timedelta
import csv
import io

app = Flask(__name__)
CORS(app)

ADMIN_PASSWORD = "tiger@73"

# DATABASE CONNECTION
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Tiger@73",
        database="dairy_system"
    )

# FRONTEND
@app.route("/")
def home():
    return render_template("main.html")

# LOGIN
@app.route("/api/login", methods=["POST"])
def login():
    data = request.json

    if data["password"] == ADMIN_PASSWORD:
        return jsonify({"role":"admin"})
    else:
        return jsonify({"role":"user"})


# ADD FARMER (PHONE = ID)
@app.route("/api/add_farmer", methods=["POST"])
def add_farmer():

    data = request.json

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO farmers VALUES (%s,%s,%s,%s)
    """,(
        data["phone"],   # phone is ID
        data["name"],
        data["phone"],
        data["address"]
    ))

    db.commit()
    db.close()

    return jsonify({"message":"Farmer added"})


# ADD MILK
@app.route("/api/add_milk", methods=["POST"])
def add_milk():

    data = request.json

    amount = float(data["liters"]) * float(data["rate"])

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO milk_entries
        (farmer_id, liters, fat, snf, rate, amount, shift, entry_date)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """,(
        data["farmer_id"],
        data["liters"],
        data["fat"],
        data["snf"],
        data["rate"],
        amount,
        data["shift"],
        date.today()
    ))

    db.commit()
    db.close()

    return jsonify({"message":"Milk added"})


# VIEW ALL RECORDS
@app.route("/api/all_records")
def all_records():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT farmers.name, farmers.phone,
        milk_entries.*
        FROM milk_entries
        JOIN farmers ON farmers.farmer_id = milk_entries.farmer_id
        ORDER BY entry_date DESC
    """)

    data = cursor.fetchall()
    db.close()

    return jsonify(data)


# DAILY REPORT
@app.route("/api/daily")
def daily():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT farmers.name, milk_entries.liters,
        milk_entries.amount, entry_date
        FROM milk_entries
        JOIN farmers ON farmers.farmer_id=milk_entries.farmer_id
        WHERE entry_date = CURDATE()
    """)

    data = cursor.fetchall()
    db.close()

    return jsonify(data)


# WEEKLY REPORT
@app.route("/api/weekly")
def weekly():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT farmers.name,
        SUM(liters) as liters,
        SUM(amount) as amount
        FROM milk_entries
        JOIN farmers ON farmers.farmer_id=milk_entries.farmer_id
        WHERE entry_date >= CURDATE() - INTERVAL 7 DAY
        GROUP BY farmers.farmer_id
    """)

    data = cursor.fetchall()
    db.close()

    return jsonify(data)


# MONTHLY REPORT
@app.route("/api/monthly")
def monthly():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT farmers.name,
        SUM(liters) as liters,
        SUM(amount) as amount
        FROM milk_entries
        JOIN farmers ON farmers.farmer_id=milk_entries.farmer_id
        WHERE MONTH(entry_date)=MONTH(CURDATE())
        GROUP BY farmers.farmer_id
    """)

    data = cursor.fetchall()
    db.close()

    return jsonify(data)


# CSV EXPORT
@app.route("/api/export_csv")
def export_csv():

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT farmers.name, farmers.phone,
        milk_entries.liters, milk_entries.amount, entry_date
        FROM milk_entries
        JOIN farmers ON farmers.farmer_id=milk_entries.farmer_id
    """)

    data = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Name","Phone","Liters","Amount","Date"])

    for row in data:
        writer.writerow(row)

    output.seek(0)

    return Response(output, mimetype="text/csv",
        headers={"Content-Disposition":"attachment;filename=milk_data.csv"})


if __name__ == "__main__":
    app.run(debug=True)
