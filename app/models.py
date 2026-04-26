from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Admin(db.Model, UserMixin):
    __tablename__ ="admins"

    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    def set_password(self, senha):
        self.password = generate_password_hash(senha)

    def check_password(self, senha):
        return check_password_hash(self.password, senha)

class Configuracao(db.Model):
    __tablename__ ="Configuracoes"

    id       = db.Column(db.Integer, primary_key=True)
    chave    = db.Column(db.String(100), unique=True, nullable=False)
    valor    = db.Column(db.Text)

class ItemDestaque(db.Model):
    __tablename__ ="destaques"

    id = db.Column(db.Integer, primary_key=True)
    imagem = db.Column(db.String(200), nullable=False)
    sobretitulo = db.Column(db.Text, default="")
    titulo = db.Column(db.Text, default="")
    texto = db.Column(db.Text, default="")
    ordem = db.Column(db.Integer, default=0)

class FotoGaleria(db.Model):
    __tablename__ ="galeria_fotos"

    id = db.Column(db.Integer, primary_key=True)
    imagem = db.Column(db.String(200), nullable=False)
    ordem = db.Column(db.Integer, default=0)

class VideoGaleria(db.Model):
    __tablename__= "galeria_videos"

    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(100), nullable=False)
    ordem = db.Column(db.Integer, default=0)

class Parceiro(db.Model):
    __tablename__ = "parceiros"

    id = db.Column(db.Integer, primary_key=True)
    logo = db.Column(db.String(200), nullable=False)
    ordem = db.Column(db.Integer, default=0)

class BotaoParceria(db.Model):
    __tablename__ = "botoes_parceria"

    id = db.Column(db.Integer, primary_key=True)
    rotulo = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(300), nullable=False)
    ordem = db.Column(db.Integer, default=0)

class Curso(db.Model):
    __tablename__ = "cursos"

    id      = db.Column(db.Integer, primary_key=True)
    nome    = db.Column(db.String(150), nullable=False)
    slug    = db.Column(db.String(150), unique=True, nullable=False)
    valor   = db.Column(db.String(100), default="")
    duracao = db.Column(db.String(100), default="")
    turmas      = db.Column(db.Text, default="")
    imagem_capa = db.Column(db.String(255), default="")
    ordem       = db.Column(db.Integer, default=0)

class SubtipoTeatro(db.Model):
    __tablename__ = "subtipos_teatro"

    id      = db.Column(db.Integer, primary_key=True)
    nome    = db.Column(db.String(150), nullable=False)
    valor   = db.Column(db.String(100), default="")
    duracao = db.Column(db.String(100), default="")
    turmas  = db.Column(db.Text, default="")
    ordem   = db.Column(db.Integer, default=0)