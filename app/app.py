import os
from flask import Flask, render_template, redirect, url_for, request, flash
from dotenv import load_dotenv
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///maggu.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

from models import db, Admin
db.init_app(app)

login_manager = LoginManager() #Cria o gerente de login, liga na aplicação e redireciona se não estiver logado.
login_manager.init_app(app)
login_manager.login_view = "login"  

# Diz ao flask como buscar um usuário pelo id sempre que precisar.
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))

with app.app_context():
    db.create_all()

#--- Rotas públicas ---#

@app.route("/")
def home():
    return render_template("index.html")

#--- Login / Logout ---#

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("admin_painel"))
    
    if request.method == "POST":
        username = request.form.get("username")
        senha = request.form.get("senha")

        admin = Admin.query.filter_by(username=username).first()

        if admin and admin.check_password(senha):
            login_user(admin)
            return redirect(url_for("admin_painel"))
        else:
            flash("Usuário ou senha incorretos.", "erro")

    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

#--- Painel Admin ---#

@app.route("/admin")
@login_required
def admin_painel():
    return render_template("admin/index.html")

#--- --- --- --- --- ---#

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")