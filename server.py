
from flask import Flask, render_template, request, redirect, url_for, flash
import csv
import os

app = Flask(__name__)
app.secret_key = "school-project-key"

# CSV file location
CSV_FILE = "dataset/LoginData.csv"


# Create CSV file if it doesn't exist
def create_csv():
    os.makedirs("dataset", exist_ok=True)

    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["email", "password"])


# SIGN UP
@app.route("/signup", methods=["GET", "POST"])
def signup():
    create_csv()

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        # Check if account already exists
        with open(CSV_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row["email"] == email:
                    flash("Account already exists!")
                    return redirect(url_for("signup"))

        # Save new account
        with open(CSV_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([email, password])

        flash("Account created successfully! Please log in.")
        return redirect(url_for("login"))

    return render_template("signup.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    create_csv()

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        with open(CSV_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row["email"] == email and row["password"] == password:
                    return redirect(url_for("home"))

        flash("Invalid email or password!")
        return redirect(url_for("login"))

    return render_template("login.html")


# HOME
@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html")


if __name__ == "__main__":
    create_csv()
    app.run(debug=True, host="127.0.0.1", port=5000)
