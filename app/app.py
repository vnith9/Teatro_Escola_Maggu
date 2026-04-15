import os
from flask import Flask, render_template, redirect, url_for, request, flash
from dotenv import load_dotenv
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from PIL import Image, UnidentifiedImageError
import uuid

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///maggu.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

from models import db, Admin, Configuracao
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

# ===== Funções ===== #

EXTENSOES_PERMITIDAS = {"jpg", "jpeg", "png", "webp"}

def extensao_permitida(nome_arquivo):
    return ("." in nome_arquivo and nome_arquivo.rsplit(".", 1)[1].lower() in EXTENSOES_PERMITIDAS)

def salvar_imagem(arquivo, nome_chave, largura=1200): #Pega imagem enviado pelo formulário, redimensiona, converte e salva em uploads.
    if not arquivo or arquivo.filename == "":
        return None, "vazio"
    
    if not extensao_permitida(arquivo.filename):
        return None, "extensao"
    
    pasta = os.path.join(app.root_path, "static", "uploads")
    
    try:
        imagem = Image.open(arquivo)

        if imagem.mode in ("RGBA", "P"):
            imagem = imagem.convert("RGB")

        imagem.thumbnail((largura, largura))

        nome_arquivo = f"{nome_chave}_{uuid.uuid4().hex[:8]}.webp"
        caminho_completo = os.path.join(pasta, nome_arquivo)
        imagem.save(caminho_completo, "WEBP", quality=85)

        return f"uploads/{nome_arquivo}", None  #Caminho para o banco de dados.
    
    except UnidentifiedImageError:
        return None, "corrompida"


def salvar_config(chave, valor):
    config = Configuracao.query.filter_by(chave=chave).first() #Atualiza ou cria e salva no banco de dados.

    if config: #Atualiza se já existir a chave.
        config.valor = valor
    else:
        config = Configuracao(chave=chave, valor=valor)  #Cria o registro e salva no banco de dados.
        db.session.add(config)
    db.session.commit()

    

#--- Rotas públicas ---#

@app.route("/")
def home():
    config = {c.chave: c.valor for c in Configuracao.query.all()} #Pega as configurações da tabela Configuracao
    return render_template("index.html", config=config)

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

#Página do painel admin.
@app.route("/admin")
@login_required
def admin_painel():
    config = {c.chave: c.valor for c in Configuracao.query.all()}
    return render_template("admin/index.html", config=config)

#Rota que recebe o upload do hero
@app.route("/admin/upload-imagem", methods=["POST"])
@login_required
def admin_upload_imagem():
    secao = request.form.get("secao")
    chave = request.form.get("chave")
    try:
        largura = int(request.form.get("largura", 1200))
    except (ValueError, TypeError):
        largura = 1200

    caminho, erro = salvar_imagem(request.files.get("imagem"), secao, largura=largura )

    if caminho is None:
        if erro =="vazio":
            flash("Nenhuma imagem foi selecionada.", "erro")
        elif erro == "corrompida":
            flash("Não foi possível abrir a imagem. O arquivo pode estar corrompido.", "erro")
        else:
            flash("Formato de imagem inválido. Use JPG, PNG, ou WebP.", "erro")
        return redirect(url_for("admin_painel"))
    
    salvar_config(chave, caminho)
    flash ("Imagem atualizada!", "sucesso")
    return redirect(url_for("admin_painel"))

#--- Página de alterar senha do admin ---#

@app.route("/admin/alterar_senha", methods=["GET", "POST"])
@login_required
def admin_alterar_senha():
    if request.method == "POST":
        senha_atual = request.form.get("senha_atual")
        senha_nova = request.form.get("senha_nova")
        confirmar_senha = request.form.get("confirmar_senha")

        if not current_user.check_password(senha_atual):
            flash("Senha atual incorreta.", "erro")
            return render_template("admin/alterar_senha.html")
    
        if senha_nova != confirmar_senha:
            flash("A nova senha e a confirmação não coincidem.", "erro")
            return render_template("admin/alterar_senha.html")
    
        if len(senha_nova) < 6:
            flash("A nova senha deve ter pelo menos 6 caracteres.", "erro")
            return render_template("admin/alterar_senha.html")
    
        current_user.set_password(senha_nova)
        db.session.commit()
        flash("Senha alterada com sucesso!", "sucesso")
        return redirect(url_for("admin_painel"))
    return render_template("admin/alterar_senha.html")
    


#--- --- --- --- --- ---#

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug, host="0.0.0.0")