import csv
import io
import os
import requests
import re

from flask import Flask, render_template #Importando Flask e render_template para o html.
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

def ler_planilha(url):
    try:
        resposta = requests.get(url, timeout=10)
        leitor = csv.reader(io.StringIO(resposta.text))
        dados = {}
        for linha in leitor:
            if len(linha)>=2:
                dados[linha[0].strip()] = linha[1].strip()
        return dados
    except Exception as e:
        print(f"Erro ao ler planilha: {e}")
        return{}

def converter_link_drive(url):
    if not url:
        return ""
    
    # Procura o ID no padrão /d/XXXXXXX/
    match = re.search(r'/d/([a-zA-Z0-9_-]+)', url)
    
    if match:
        file_id = match.group(1)
        # Formato lh3 é mais confiável que uc?export=view
        return f"https://lh3.googleusercontent.com/d/{file_id}"
    
    return url

SHEET_CONFIG_URL = os.getenv("SHEET_CONFIG_URL", "")

@app.route("/")
def home():
    config = ler_planilha(SHEET_CONFIG_URL)
    print(config)

    hero_image = converter_link_drive(config.get("imagem_inicial", ""))  # ← converte aqui
    print("Link convertido:", hero_image)  # para confirmar no terminal

    return render_template("index.html", hero_image=hero_image)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")