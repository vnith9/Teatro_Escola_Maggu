from flask import Flask, render_template #Importando Flask e render_template para o html.

app = Flask(__name__)

@app.route("/")
def home ():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")