# Teatro Escola Maggu - Site Institucional

Site institucional desenvolvido para **Teatro Escola Maggu**, escola de artes e ponto cultural. O projeto foi construído do zero e está em produção, sendo utilizado pela gestão da escola.

**[ver site](https://teatroescolamaggu.pythonanywhere.com/)**

---

## Sobre o projeto

A escola precisava de um site que pudesse ser atualizado de forma autônoma pela própria gestão. A solução foi um sistema com painel administrativo, onde o administrador gerencia o conteúdo diretamente pelo navegador.

---

## Funcionalidades

**Site público**
- Página inicial com hero, carrossel de destaques, sobre, cursos, galeria de fotos e vídeos, parcerias e rodapé.
- Páginas individuais para cada curso com informações detalhadas e botão de matrícula com formulário enviado para o WhatsApp.
- Design responsivo para mobile.

**Painel administrativo** (`/admin`)
- Autenticação por usuário e senha com sessão protegida, com opção de alteração de senha.
- Edição de todos os textos e imagens do site.
- Upload de fotos com processamento automático (conversão para WebP, redimensionamento).
- Adição de vídeos do YouTube por link.
- Gerenciamento de cursos, parceiros e informações de contato.

---

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3 + Flask |
| Templates | Jinja2 |
| Banco de dados | SQLite + SQLAlchemy ORM |
| Autenticação | Flask-Login + Werkzeug |
| Processamento de imagem | Pillow |
| Frontend | Bootstrap 5 |
| Hospedagem | PythonAnywhere |

---

## Destaques técnicos

**Pipeline de processamento de imagens**
Todo upload passa por uma função de transformação que valida o arquivo, converte para RGB se necessário, redimensiona para no máximo 1200px e salva em WebP com qualidade 85, reduzindo o tamanho de cada imagem e facilitando o armazenamento dentro do limite gratuito de 512 MB do PythonAnywhere.

**Modelagem relacional**
O banco possui 9 modelos: `Admin`, `Configuracao`, `ItemDestaque`, `FotoGaleria`, `VideoGaleria`, `Parceiro`, `BotaoParceria`, `Curso` e `SubtipoTeatro`.

**Segurança**
Senhas armazenadas com hash via Werkzeug. `SECRET_KEY` e credenciais do admin carregadas exclusivamente por variáveis de ambiente, nunca commitadas. Todas as rotas do painel exigem autenticação via `@login_required`.

---

## Como rodar localmente

```bash
# Clone o repositório
git clone https://github.com/vnith9/Teatro_Escola_Maggu.git
cd Teatro_Escola_Maggu

# Crie e ative o ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# Windows: venv\Scripts\activate

# Instale as dependências
pip install -r requirements.txt

# Configure as variáveis de ambiente
# Crie um arquivo .env com: SECRET_KEY, ADMIN_USERNAME e ADMIN_PASSWORD

# Crie o banco e o usuário admin
python app/seed.py

# Inicie o servidor
python app/app.py
```
