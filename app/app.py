import os
import unicodedata
import re
from urllib.parse import urlparse, parse_qs
from flask import Flask, render_template, redirect, url_for, request, flash, send_from_directory
from dotenv import load_dotenv
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from PIL import Image, UnidentifiedImageError
import uuid

load_dotenv()

app = Flask(__name__)

secret = os.getenv("SECRET_KEY")
if not secret:
    raise RuntimeError("SECRET_KEY não definida. Configure a variável de ambiente antes de iniciar.")
app.config["SECRET_KEY"] = secret
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///maggu.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

from models import db, Admin, Configuracao, ItemDestaque, FotoGaleria, VideoGaleria, Parceiro, BotaoParceria, Curso, SubtipoTeatro
db.init_app(app)

login_manager = LoginManager() #Cria o gerente de login, liga na aplicação e redireciona se não estiver logado.
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Por favor, faça login para acessar esta página."
login_manager.login_message_category = "erro"

# Diz ao flask como buscar um usuário pelo id sempre que precisar.
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))

with app.app_context():
    db.create_all()

# ===== Funções ===== #

EXTENSOES_PERMITIDAS = {"jpg", "jpeg", "png", "webp"}

def gerar_slug(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9\s-]", "", texto)
    return re.sub(r"\s+", "-", texto.strip())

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
    except OSError:
        return None, "erro"


def salvar_config(chave, valor):
    config = Configuracao.query.filter_by(chave=chave).first() #Atualiza ou cria e salva no banco de dados.

    if config: #Atualiza se já existir a chave.
        config.valor = valor
    else:
        config = Configuracao(chave=chave, valor=valor)  #Cria o registro e salva no banco de dados.
        db.session.add(config)
    db.session.commit()

def extrair_id_youtube(url):
    if not url: 
        return None
    try:
        parsed = urlparse(url.strip())
        host = parsed.netloc.lower()
        for prefixo in ("www.", "m."):
            if host.startswith(prefixo):
                host = host[len(prefixo):]
                break
    
        if host == "youtu.be":
            segmento = parsed.path.lstrip("/").split("/")[0]
            return segmento or None
    
        if host == "youtube.com":
            if parsed.path.rstrip("/") == "/watch":
                ids = parse_qs(parsed.query).get("v", [])
                return ids[0] if ids else None
            for caminho in ("/embed/", "/shorts/"):
                if parsed.path.startswith(caminho):
                    segmento = parsed.path[len(caminho):].split("/")[0]
                    return segmento or None
                
        return None
    except (ValueError, AttributeError):
        return None

# ============== #
    

#--- Rotas públicas ---#

@app.route("/cursos")
def lista_cursos():
    config = {c.chave: c.valor for c in Configuracao.query.all()}
    cursos = Curso.query.order_by(Curso.ordem, Curso.id).all()
    return render_template("cursos.html", config=config, cursos=cursos)

@app.route("/cursos/teatro")
def pagina_teatro():
    config = {c.chave: c.valor for c in Configuracao.query.all()}
    subtipos = SubtipoTeatro.query.order_by(SubtipoTeatro.ordem, SubtipoTeatro.id).all()
    return render_template("teatro.html", config=config, subtipos=subtipos)

@app.route("/cursos/<slug>")
def pagina_curso(slug):
    config = {c.chave: c.valor for c in Configuracao.query.all()}
    curso = Curso.query.filter_by(slug=slug).first_or_404()
    return render_template("curso.html", config=config, curso=curso)

@app.route("/robots.txt")
def robots():
    return send_from_directory(app.static_folder, "robots.txt")

@app.route("/")
def home():
    config = {c.chave: c.valor for c in Configuracao.query.all()} #Pega as configurações da tabela Configuracao.
    destaques = ItemDestaque.query.order_by(ItemDestaque.ordem, ItemDestaque.id).all()
    fotos = FotoGaleria.query.order_by(FotoGaleria.ordem, FotoGaleria.id).all()
    videos = VideoGaleria.query.order_by(VideoGaleria.ordem, VideoGaleria.id).all()
    parceiros = Parceiro.query.order_by(Parceiro.ordem, Parceiro.id).all()
    botoes = BotaoParceria.query.order_by(BotaoParceria.ordem, BotaoParceria.id).all()
    return render_template("index.html", config=config, destaques=destaques, fotos=fotos, videos=videos, parceiros=parceiros, botoes=botoes)


#--- Rotas Login / Logout ---#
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

#--- Rota Painel Admin ---#

#Página do painel admin.
@app.route("/admin")
@login_required
def admin_painel():
    config = {c.chave: c.valor for c in Configuracao.query.all()}
    destaques = ItemDestaque.query.order_by(ItemDestaque.ordem, ItemDestaque.id).all()
    fotos = FotoGaleria.query.order_by(FotoGaleria.ordem, FotoGaleria.id).all()
    videos = VideoGaleria.query.order_by(VideoGaleria.ordem, VideoGaleria.id).all()
    parceiros = Parceiro.query.order_by(Parceiro.ordem, Parceiro.id).all()
    botoes = BotaoParceria.query.order_by(BotaoParceria.ordem, BotaoParceria.id).all()
    cursos = Curso.query.order_by(Curso.ordem, Curso.id).all()
    subtipos_teatro = SubtipoTeatro.query.order_by(SubtipoTeatro.ordem, SubtipoTeatro.id).all()
    return render_template("admin/index.html", config=config, destaques=destaques, fotos=fotos,
                            videos=videos, parceiros=parceiros, botoes=botoes, cursos=cursos,
                            subtipos_teatro=subtipos_teatro)

#---/ Seção Hero /---#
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
    
    config_atual = Configuracao.query.filter_by(chave=chave).first()
    if config_atual and config_atual.valor:
        caminho_antigo = os.path.join(app.root_path, "static", config_atual.valor)
        if os.path.exists(caminho_antigo):
            os.remove(caminho_antigo)

    salvar_config(chave, caminho)
    flash ("Imagem atualizada!", "sucesso")
    return redirect(url_for("admin_painel"))

#---/ Seção Destaques /---#

@app.route("/admin/destaques/salvar-texto", methods=["POST"])
@login_required
def admin_destaques_salvar_texto():
    texto = request.form.get("texto", "").strip()
    salvar_config("destaques_titulo", texto)
    flash("Texto atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="destaques"))

@app.route("/admin/destaques/adicionar", methods=["POST"])
@login_required
def admin_destaques_adicionar():
    if ItemDestaque.query.count() >= 5:
        flash("Limite de 5 destaques atingido. Remova um antes de adicionar outro.", "erro")
        return redirect(url_for("admin_painel", secao="destaques"))

    sobretitulo = request.form.get("sobretitulo", "").strip()
    titulo = request.form.get("titulo", "").strip()
    texto = request.form.get("texto", "").strip()
    caminho, erro = salvar_imagem(request.files.get("imagem"), "destaque")

    if caminho is None:
        if erro == "vazio":
            flash("Selecione uma imagem.", "erro")
        elif erro == "corrompida":
            flash("Imagem corrompida", "erro")
        else:
            flash("Formato inválido. Use JPG, PNG, ou WebP.", "erro")
        return redirect(url_for("admin_painel", secao="destaques"))
    
    max_ordem= db.session.query(db.func.max(ItemDestaque.ordem)).scalar() or 0
    novo = ItemDestaque(imagem=caminho, sobretitulo=sobretitulo, titulo=titulo, texto=texto, ordem=max_ordem + 1)
    db.session.add(novo)
    db.session.commit() 
    flash("Destaque adicionado!", "sucesso")
    return redirect(url_for("admin_painel", secao="destaques"))

@app.route("/admin/destaques/<int:destaque_id>/editar", methods=["POST"])
@login_required
def admin_destaques_editar(destaque_id):
    destaque = db.session.get(ItemDestaque, destaque_id)
    if not destaque:
        flash("Destaque não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="destaques"))
    
    destaque.sobretitulo = request.form.get("sobretitulo", "").strip()
    destaque.titulo = request.form.get("titulo", "").strip()
    destaque.texto = request.form.get("texto", "").strip()

    arquivo = request.files.get("imagem")

    if arquivo and arquivo.filename != "":
        caminho, erro = salvar_imagem(arquivo, "destaque")
        if caminho:
            if destaque.imagem:
                caminho_antigo = os.path.join(app.root_path, "static", destaque.imagem)
                if os.path.exists(caminho_antigo):
                    os.remove(caminho_antigo)
            destaque.imagem = caminho

        elif erro == "corrompida":
            flash("Imagem corrompida. Use outra imagem.", "erro")
            return redirect(url_for("admin_painel", secao="destaques"))
        else:
            flash("Formato de imagem inválido. Use JPG, PNG ou WebP.", "erro")
            return redirect(url_for("admin_painel", secao="destaques"))
        
    db.session.commit()
    flash("Destaque atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="destaques"))

@app.route("/admin/destaques/<int:destaque_id>/remover", methods=["POST"])
@login_required
def admin_destaques_remover(destaque_id):
    destaque = db.session.get(ItemDestaque, destaque_id)
    if not destaque:
        flash("Destaque não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="destaques"))
    
    if destaque.imagem:
        caminho_arquivo = os.path.join(app.root_path, "static", destaque.imagem)
        if os.path.exists(caminho_arquivo):
            os.remove(caminho_arquivo)
    
    db.session.delete(destaque)
    db.session.commit()
    flash("Destaque removido!", "sucesso")
    return redirect(url_for("admin_painel", secao="destaques"))

#---/ Seção Sobre /---#

@app.route("/admin/sobre/salvar", methods=["POST"])
@login_required
def admin_sobre_salvar():
    texto = request.form.get("texto", "").strip()
    salvar_config("sobre_texto", texto)
    flash("Texto atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="sobre"))

#---/ Seção Galeria /---#

@app.route("/admin/galeria/fotos/adicionar", methods=["POST"])
@login_required
def admin_galeria_fotos_adicionar():
    if FotoGaleria.query.count() >= 10:
        flash("Limite de 10 fotos atingido. Remova uma antes de adicionar outra.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))
    
    caminho, erro = salvar_imagem(request.files.get("imagem"), "galeria")

    if caminho is None:
        if erro == "vazio":
            flash("Selecione uma imagem.", "erro")
        elif erro == "corrompida":
            flash("Imagem corrompida.", "erro")
        else:
            flash("Formato inválido. Use JPG, PNG, ou WebP.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))
    
    max_ordem = db.session.query(db.func.max(FotoGaleria.ordem)).scalar() or 0
    nova = FotoGaleria(imagem=caminho, ordem=max_ordem + 1)
    db.session.add(nova)
    db.session.commit()
    flash("Foto adicionada!", "sucesso")
    return redirect(url_for("admin_painel", secao="galeria"))

@app.route("/admin/galeria/fotos/<int:foto_id>/remover", methods=["POST"])
@login_required
def admin_galeria_fotos_remover(foto_id):
    foto = db.session.get(FotoGaleria, foto_id)
    if not foto:
        flash("Foto não encontrada.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))

    if foto.imagem:
        caminho_arquivo = os.path.join(app.root_path, "static", foto.imagem)
        if os.path.exists(caminho_arquivo):
            os.remove(caminho_arquivo)

    db.session.delete(foto)
    db.session.commit()
    flash("Foto removida!", "sucesso")
    return redirect(url_for("admin_painel", secao="galeria"))

@app.route("/admin/galeria/videos/adicionar", methods=["POST"])
@login_required
def admin_galeria_videos_adicionar():
    if VideoGaleria.query.count() >= 10:
        flash("Limite de 10 vídeos atingido. Remova um antes de adicionar outro.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))
    
    url = request.form.get("url", "").strip()
    video_id = extrair_id_youtube(url)

    if not video_id:
        flash("URL do YouTube inválida. Verifique e tente novamente.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))

    max_ordem = db.session.query(db.func.max(VideoGaleria.ordem)).scalar() or 0
    novo = VideoGaleria(video_id=video_id, ordem=max_ordem + 1)
    db.session.add(novo)
    db.session.commit()
    flash("Vídeo adicionado!", "sucesso")
    return redirect(url_for("admin_painel", secao="galeria"))

@app.route("/admin/galeria/videos/<int:video_id>/remover", methods=["POST"])
@login_required
def admin_galeria_videos_remover(video_id):
    video = db.session.get(VideoGaleria, video_id)
    if not video:
        flash("Vídeo não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="galeria"))

    db.session.delete(video)
    db.session.commit()
    flash("Vídeo removido!", "sucesso")
    return redirect(url_for("admin_painel", secao="galeria"))

#---/ Seção Contato, Localização e Horário /---#

@app.route("/admin/contato/links/salvar", methods=["POST"])
@login_required
def admin_contato_links_salvar():
    for campo in ("whatsapp_link", "maps_link"):
        salvar_config(campo, request.form.get(campo, "").strip())
    flash("Links atualizados!", "sucesso")
    return redirect(url_for("admin_painel", secao="contato_localizacao_horario"))

@app.route("/admin/contato/rodape/salvar", methods=["POST"])
@login_required
def admin_contato_rodape_salvar():
    for campo in ("rodape_telefone", "rodape_endereco", "rodape_horario"):
        salvar_config(campo, request.form.get(campo, "").strip())
    flash("Informações do rodapé atualizadas!", "sucesso")
    return redirect(url_for("admin_painel", secao="contato_localizacao_horario"))

#---/ Seção Parcerias /---#

@app.route("/admin/parcerias/logos/adicionar", methods=["POST"])
@login_required
def admin_parcerias_logos_adicionar():
    caminho, erro = salvar_imagem(request.files.get("logo"), "parceiro", largura=400)

    if caminho is None:
        if erro == "vazio":
            flash("Selecione uma imagem.", "erro")
        elif erro == "corrompida":
            flash("Imagem corrompida.", "erro")
        else:
            flash("Formato inválido. Use JPG, PNG, ou WebP.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    max_ordem = db.session.query(db.func.max(Parceiro.ordem)).scalar() or 0
    novo = Parceiro(logo=caminho, ordem=max_ordem + 1)
    db.session.add(novo)
    db.session.commit()
    flash("Logo adicionada!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

@app.route("/admin/parcerias/logos/<int:parceiro_id>/atualizar", methods=["POST"])
@login_required
def admin_parcerias_logos_atualizar(parceiro_id):
    parceiro = db.session.get(Parceiro, parceiro_id)
    if not parceiro:
        flash("Logo não encontrada.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    caminho, erro = salvar_imagem(request.files.get("logo"), "parceiro", largura=400)
    if caminho is None:
        if erro == "vazio":
            flash("Selecione uma imagem.", "erro")
        elif erro == "corrompida":
            flash("Imagem corrompida.", "erro")
        else:
            flash("Formato inválido. Use JPG, PNG, ou WebP.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    if parceiro.logo:
        caminho_antigo = os.path.join(app.root_path, "static", parceiro.logo)
        if os.path.exists(caminho_antigo):
            os.remove(caminho_antigo)

    parceiro.logo = caminho
    db.session.commit()
    flash("Logo atualizada!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

@app.route("/admin/parcerias/logos/<int:parceiro_id>/remover", methods=["POST"])
@login_required
def admin_parcerias_logos_remover(parceiro_id):
    parceiro = db.session.get(Parceiro, parceiro_id)
    if not parceiro:
        flash("Logo não encontrada.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    if parceiro.logo:
        caminho_arquivo = os.path.join(app.root_path, "static", parceiro.logo)
        if os.path.exists(caminho_arquivo):
            os.remove(caminho_arquivo)

    db.session.delete(parceiro)
    db.session.commit()
    flash("Logo removida!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

@app.route("/admin/parcerias/botoes/adicionar", methods=["POST"])
@login_required
def admin_parcerias_botoes_adicionar():
    rotulo = request.form.get("rotulo", "").strip()
    url = request.form.get("url", "").strip()

    if not rotulo or not url:
        flash("Preencha o texto e o link do botão.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    max_ordem = db.session.query(db.func.max(BotaoParceria.ordem)).scalar() or 0
    novo = BotaoParceria(rotulo=rotulo, url=url, ordem=max_ordem + 1)
    db.session.add(novo)
    db.session.commit()
    flash("Botão adicionado!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

@app.route("/admin/parcerias/botoes/<int:botao_id>/editar", methods=["POST"])
@login_required
def admin_parcerias_botoes_editar(botao_id):
    botao = db.session.get(BotaoParceria, botao_id)
    if not botao:
        flash("Botão não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    botao.rotulo = request.form.get("rotulo", "").strip()
    botao.url = request.form.get("url", "").strip()
    db.session.commit()
    flash("Botão atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

@app.route("/admin/parcerias/botoes/<int:botao_id>/remover", methods=["POST"])
@login_required
def admin_parcerias_botoes_remover(botao_id):
    botao = db.session.get(BotaoParceria, botao_id)
    if not botao:
        flash("Botão não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="parcerias"))

    db.session.delete(botao)
    db.session.commit()
    flash("Botão removido!", "sucesso")
    return redirect(url_for("admin_painel", secao="parcerias"))

#---/ Seção Cursos /---#

@app.route("/admin/cursos/adicionar", methods=["POST"])
@login_required
def admin_cursos_adicionar():
    nome = request.form.get("nome", "").strip()
    if not nome:
        flash("O nome do curso é obrigatório.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    slug = gerar_slug(nome)
    if not slug:
        flash("Nome do curso inválido. Use letras ou números.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))
    if Curso.query.filter_by(slug=slug).first():
        flash("Já existe um curso com esse nome.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    imagem_capa = ""
    arquivo = request.files.get("imagem_capa")
    if arquivo and arquivo.filename:
        caminho, erro = salvar_imagem(arquivo, "curso")
        if caminho:
            imagem_capa = caminho
        elif erro == "corrompida":
            flash("Imagem corrompida. Use outra imagem.", "erro")
            return redirect(url_for("admin_painel", secao="cursos"))
        else:
            flash("Formato de imagem inválido. Use JPG, PNG ou WebP.", "erro")
            return redirect(url_for("admin_painel", secao="cursos"))

    max_ordem = db.session.query(db.func.max(Curso.ordem)).scalar() or 0
    novo = Curso(
        nome=nome,
        slug=slug,
        valor=request.form.get("valor", "").strip(),
        duracao=request.form.get("duracao", "").strip(),
        turmas=request.form.get("turmas", "").strip(),
        imagem_capa=imagem_capa,
        ordem=max_ordem + 1
    )
    db.session.add(novo)
    db.session.commit()
    flash("Curso adicionado!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))

@app.route("/admin/cursos/<int:curso_id>/editar", methods=["POST"])
@login_required
def admin_cursos_editar(curso_id):
    curso = db.session.get(Curso, curso_id)
    if not curso:
        flash("Curso não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    curso.nome    = request.form.get("nome", "").strip()
    curso.valor   = request.form.get("valor", "").strip()
    curso.duracao = request.form.get("duracao", "").strip()
    curso.turmas  = request.form.get("turmas", "").strip()

    arquivo = request.files.get("imagem_capa")
    if arquivo and arquivo.filename:
        caminho, erro = salvar_imagem(arquivo, "curso")
        if caminho:
            if curso.imagem_capa:
                caminho_antigo = os.path.join(app.root_path, "static", curso.imagem_capa)
                if os.path.exists(caminho_antigo):
                    os.remove(caminho_antigo)
            curso.imagem_capa = caminho
        elif erro == "corrompida":
            flash("Imagem corrompida. Use outra imagem.", "erro")
            return redirect(url_for("admin_painel", secao="cursos"))
        else:
            flash("Formato de imagem inválido. Use JPG, PNG ou WebP.", "erro")
            return redirect(url_for("admin_painel", secao="cursos"))

    db.session.commit()
    flash("Curso atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))

@app.route("/admin/cursos/<int:curso_id>/remover", methods=["POST"])
@login_required
def admin_cursos_remover(curso_id):
    curso = db.session.get(Curso, curso_id)
    if not curso:
        flash("Curso não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    if curso.imagem_capa:
        caminho_arquivo = os.path.join(app.root_path, "static", curso.imagem_capa)
        if os.path.exists(caminho_arquivo):
            os.remove(caminho_arquivo)

    db.session.delete(curso)
    db.session.commit()
    flash("Curso removido!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))

#---/ Seção Teatro /---#

@app.route("/admin/teatro/adicionar", methods=["POST"])
@login_required
def admin_teatro_adicionar():
    nome = request.form.get("nome", "").strip()
    if not nome:
        flash("O nome é obrigatório.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    max_ordem = db.session.query(db.func.max(SubtipoTeatro.ordem)).scalar() or 0
    novo = SubtipoTeatro(
        nome=nome,
        valor=request.form.get("valor", "").strip(),
        duracao=request.form.get("duracao", "").strip(),
        turmas=request.form.get("turmas", "").strip(),
        ordem=max_ordem + 1
    )
    db.session.add(novo)
    db.session.commit()
    flash("Curso de teatro adicionado!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))

@app.route("/admin/teatro/<int:subtipo_id>/editar", methods=["POST"])
@login_required
def admin_teatro_editar(subtipo_id):
    subtipo = db.session.get(SubtipoTeatro, subtipo_id)
    if not subtipo:
        flash("Curso não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    subtipo.nome    = request.form.get("nome", "").strip()
    subtipo.valor   = request.form.get("valor", "").strip()
    subtipo.duracao = request.form.get("duracao", "").strip()
    subtipo.turmas  = request.form.get("turmas", "").strip()
    db.session.commit()
    flash("Curso de teatro atualizado!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))

@app.route("/admin/teatro/<int:subtipo_id>/remover", methods=["POST"])
@login_required
def admin_teatro_remover(subtipo_id):
    subtipo = db.session.get(SubtipoTeatro, subtipo_id)
    if not subtipo:
        flash("Tipo não encontrado.", "erro")
        return redirect(url_for("admin_painel", secao="cursos"))

    db.session.delete(subtipo)
    db.session.commit()
    flash("Curso de teatro removido!", "sucesso")
    return redirect(url_for("admin_painel", secao="cursos"))


#--- Página de alterar senha do admin ---#

@app.route("/admin/alterar-senha", methods=["GET", "POST"])
@login_required
def admin_alterar_senha():
    if request.method == "POST":
        senha_atual = request.form.get("senha_atual")
        senha_nova = request.form.get("senha_nova")
        confirmar_senha = request.form.get("confirmar_senha")

        if not current_user.check_password(senha_atual):
            flash("Senha atual incorreta.", "erro")
            return redirect(url_for("admin_alterar_senha"))
    
        if senha_nova != confirmar_senha:
            flash("A nova senha e a confirmação não coincidem.", "erro")
            return redirect(url_for("admin_alterar_senha"))
    
        if len(senha_nova) < 6:
            flash("A nova senha deve ter pelo menos 6 caracteres.", "erro")
            return redirect(url_for("admin_alterar_senha"))
    
        current_user.set_password(senha_nova)
        db.session.commit()
        flash("Senha alterada com sucesso!", "sucesso")
        return redirect(url_for("admin_painel"))
    return render_template("admin/alterar_senha.html")
    
#--- --- --- --- --- ---#

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug, host="0.0.0.0")