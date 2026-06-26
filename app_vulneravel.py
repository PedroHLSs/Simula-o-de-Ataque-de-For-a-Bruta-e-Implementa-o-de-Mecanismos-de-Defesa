#!/usr/bin/env python3
"""
app_vulneravel.py — Aplicação de login INTENCIONALMENTE VULNERÁVEL
Atividade Prática: Segurança de Credenciais e Autenticação
IFTM — Uso exclusivo em ambiente controlado de laboratório.

VULNERABILIDADES PRESENTES (INTENCIONAIS):
  - Senhas armazenadas em MD5 puro (sem salt)
  - Sem limite de tentativas de login
  - Sem bloqueio por IP
  - Sem 2FA / MFA
  - Secret key fraca e hardcoded
"""

from flask import Flask, request, render_template_string, redirect, session
import hashlib
import logging
from datetime import datetime

app = Flask(__name__)
app.secret_key = "senha123"          # ← SECRET KEY FRACA (vulnerabilidade intencional)

# ─────────────────────────────────────────────────────────
#  BANCO DE USUÁRIOS SIMULADO — Hashes MD5 sem salt
#  Gerado com: echo -n "<senha>" | md5sum
# ─────────────────────────────────────────────────────────
USUARIOS = {
    "admin":  hashlib.md5(b"admin123").hexdigest(),      # 0192023a7bbd73250516f069df18b500
    "pedro":  hashlib.md5(b"pedro2024").hexdigest(),     # Senha fraca
    "joao":   hashlib.md5(b"123456").hexdigest(),        # e10adc3949ba59abbe56e057f20f883e
    "maria":  hashlib.md5(b"qwerty").hexdigest(),        # d8578edf8458ce06fbc5bb76a58c5ca4
    "gestor": hashlib.md5(b"empresa@1").hexdigest(),     # Senha moderada
}

# Logging mínimo (apenas arquivo)
logging.basicConfig(
    filename="logs_vulneravel.log",
    level=logging.INFO,
    format="%(asctime)s %(message)s",
)

# ─────────────────────────────────────────────────────────
#  TEMPLATES HTML
# ─────────────────────────────────────────────────────────
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>Login — Sistema Vulnerável</title>
  <style>
    body { font-family: Arial, sans-serif; display:flex; justify-content:center;
           align-items:center; height:100vh; margin:0; background:#f0f0f0; }
    .box { background:#fff; padding:40px; border-radius:8px; box-shadow:0 2px 12px rgba(0,0,0,.15);
           width:320px; }
    h2 { margin-top:0; color:#333; text-align:center; }
    .badge { background:#ff4444; color:#fff; padding:4px 8px; border-radius:4px;
             font-size:11px; text-align:center; margin-bottom:16px; }
    label { display:block; margin-bottom:4px; font-size:14px; color:#555; }
    input[type=text], input[type=password] {
      width:100%; padding:10px; box-sizing:border-box; border:1px solid #ccc;
      border-radius:4px; margin-bottom:16px; font-size:14px; }
    button { width:100%; padding:12px; background:#2563eb; color:#fff;
             border:none; border-radius:4px; font-size:15px; cursor:pointer; }
    .erro { color:#dc2626; font-size:13px; margin-bottom:12px; text-align:center; }
  </style>
</head>
<body>
  <div class="box">
    <div class="badge">⚠️ AMBIENTE VULNERÁVEL — LAB ONLY</div>
    <h2>Acesso ao Sistema</h2>
    {% if erro %}<div class="erro">{{ erro }}</div>{% endif %}
    <form method="POST" action="/login">
      <label>Usuário</label>
      <input type="text" name="usuario" placeholder="Digite o usuário" required>
      <label>Senha</label>
      <input type="password" name="senha" placeholder="Digite a senha" required>
      <button type="submit">Entrar</button>
    </form>
  </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8"><title>Dashboard</title>
  <style>
    body { font-family:Arial,sans-serif; max-width:600px; margin:80px auto; padding:0 20px; }
    .alerta { background:#fef9c3; border:1px solid #fde047; border-radius:8px; padding:20px; }
    h2 { color:#166534; }
    a { color:#2563eb; }
  </style>
</head>
<body>
  <div class="alerta">
    <h2>✅ Login realizado com sucesso!</h2>
    <p>Usuário autenticado: <strong>{{ usuario }}</strong></p>
    <p><em>Esta página demonstra que o ataque de força bruta foi eficaz.<br>
    Nenhum mecanismo de defesa estava ativo.</em></p>
    <p><a href="/logout">Sair</a></p>
  </div>
</body>
</html>
"""

# ─────────────────────────────────────────────────────────
#  ROTAS
# ─────────────────────────────────────────────────────────
@app.route("/")
def index():
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    erro = ""
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha   = request.form.get("senha", "")
        senha_hash = hashlib.md5(senha.encode()).hexdigest()

        logging.info(
            f"TENTATIVA | IP={request.remote_addr} | user={usuario} | hash={senha_hash}"
        )

        if usuario in USUARIOS and USUARIOS[usuario] == senha_hash:
            session["usuario"] = usuario
            logging.info(f"SUCESSO   | IP={request.remote_addr} | user={usuario}")
            return redirect("/dashboard")
        else:
            erro = "Usuário ou senha inválidos."
            logging.info(f"FALHA     | IP={request.remote_addr} | user={usuario}")

    return render_template_string(LOGIN_HTML, erro=erro)


@app.route("/dashboard")
def dashboard():
    if "usuario" not in session:
        return redirect("/login")
    return render_template_string(DASHBOARD_HTML, usuario=session["usuario"])


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    print("=" * 60)
    print("  APP VULNERÁVEL — Porta 5000")
    print("  Acesse: http://127.0.0.1:5000/login")
    print("  SOMENTE para uso em laboratório isolado!")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False)
