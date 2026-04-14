import os
from dotenv import load_dotenv
from app import app
from models import db, Admin, Configuracao

username = os.getenv("ADMIN_USERNAME")
password = os.getenv("ADMIN_PASSWORD")

with app.app_context():
    if not Admin.query.filter_by(username="admin").first():  #Se não existir usuário com nome admin, cria um na tabela Admin e configura a senha.

        novo_admin = Admin(username=username)
        novo_admin.set_password(password)

        db.session.add(novo_admin)
        db.session.commit()

        print("Admin criado com sucesso!")
    else:
        print("Admin já existe.")

    if not Configuracao.query.filter_by(chave="hero_img").first():
        
        db.session.add(Configuracao(chave="hero_img", valor=None))
        db.session.commit()
        print("Configuração hero_img criada!")
    else:
        print("hero_img já existe.")
