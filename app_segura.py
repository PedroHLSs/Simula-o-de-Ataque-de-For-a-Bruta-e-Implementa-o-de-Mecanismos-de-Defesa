#!/usr/bin/env python3
"""
app_segura_v2.py — Aplicação de login COM DEFESAS (2FA por código OTP)
Atividade Prática: Segurança de Credenciais e Autenticação — IFTM

Diferença para app_segura.py:
  - Substitui o 2FA TOTP (Google/Microsoft Authenticator) por um
    código OTP de uso único entregue pelo "canal" do servidor.
  - Simula o envio por e-mail/SMS exibindo o código no terminal e no log.
  - Não depende de celular nem de sincronização de relógio da VM.

DEFESAS IMPLEMENTADAS:
  1. Hashes bcrypt com salt (via Werkzeug)
  2. Bloqueio de IP após 3 tentativas falhas (5 minutos)
  3. 2FA por código OTP de uso único (6 dígitos, válido por 90s)
  4. Logging detalhado de eventos de autenticação
  5. Secret key forte gerada aleatoriamente
  6. Throttling de resposta (sleep artificial anti-automação)
"""

from flask import Flask, request, render_template_string, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
import time
import logging
import os
from datetime import datetime

# ─────────────────────────────────────────────────────────
#  CONFIGURAÇÃO DO APP
# ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.urandom(32)

# Constantes de política
MAX_TENTATIVAS   = 3        # Tentativas antes do bloqueio
TEMPO_BLOQUEIO   = 300      # Segundos de bloqueio (5 min)
DELAY_RESPOSTA   = 0.8      # Atraso artificial em falhas (anti-automação)
OTP_VALIDADE     = 90       # Segundos de validade do código OTP

# ─────────────────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────────────────
logger = logging.getLogger("auth")
logger.setLevel(logging.DEBUG)

fh = logging.FileHandler("logs_segura.log")
fh.setLevel(logging.DEBUG)
fh.setFormatter(logging.Formatter(
    "%(asctime)s | %(levelname)-8s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))

ch = logging.StreamHandler()
ch.setLevel(logging.INFO)
ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))

logger.addHandler(fh)
logger.addHandler(ch)

# ─────────────────────────────────────────────────────────
#  BANCO DE USUÁRIOS — Bcrypt + e-mail de contato (simulado)
# ─────────────────────────────────────────────────────────
USUARIOS = {
    "admin": {
        "senha_hash": generate_password_hash("Admin@L4b$2024!"),
        "nome":       "Administrador",
        "email":      "admin@labseg.iftm",
    },
    "pedro": {
        "senha_hash": generate_password_hash("Pedro#Tcc@Segur0!"),
        "nome":       "Pedro (Aluno)",
        "email":      "pedro@labseg.iftm",
    },
}

# ─────────────────────────────────────────────────────────
#  CONTROLE DE BLOQUEIO (em memória)
# ─────────────────────────────────────────────────────────
_tentativas: dict[str, dict] = {}

# Armazena o OTP pendente por sessão de usuário
#   { usuario: {"codigo": "123456", "expira_em": 1700000000.0} }
_otp_pendente: dict[str, dict] = {}


def verificar_bloqueio(ip: str) -> tuple[bool, int]:
    estado = _tentativas.get(ip, {"count": 0, "bloqueado_ate": 0.0})
    agora = time.time()
    if estado["bloqueado_ate"] > agora:
        return True, int(estado["bloqueado_ate"] - agora)
    if estado.get("bloqueado_ate", 0) > 0 and estado["bloqueado_ate"] <= agora:
        _tentativas.pop(ip, None)
        logger.info(f"BLOQUEIO EXPIRADO | IP={ip}")
    return False, 0


def registrar_falha(ip: str, usuario: str) -> bool:
    if ip not in _tentativas:
        _tentativas[ip] = {"count": 0, "bloqueado_ate": 0.0}
    _tentativas[ip]["count"] += 1
    count = _tentativas[ip]["count"]
    logger.warning(f"FALHA LOGIN | IP={ip} | user={usuario} | tentativa={count}/{MAX_TENTATIVAS}")
    if count >= MAX_TENTATIVAS:
        _tentativas[ip]["bloqueado_ate"] = time.time() + TEMPO_BLOQUEIO
        logger.critical(f"IP BLOQUEADO | IP={ip} | tentativas={count} | desbloqueio em {TEMPO_BLOQUEIO}s")
        return True
    return False


def resetar_contador(ip: str, usuario: str):
    _tentativas.pop(ip, None)
    logger.debug(f"CONTADOR RESETADO | IP={ip} | user={usuario}")


def gerar_otp(usuario: str) -> str:
    """Gera um código OTP de 6 dígitos e simula o envio pelo canal do servidor."""
    codigo = f"{secrets.randbelow(1000000):06d}"
    _otp_pendente[usuario] = {
        "codigo": codigo,
        "expira_em": time.time() + OTP_VALIDADE,
    }
    email = USUARIOS[usuario]["email"]

    # Simula o envio — exibe em destaque no terminal do servidor
    print("\n" + "═" * 56)
    print(f"  📧 CÓDIGO 2FA ENVIADO PARA: {email}")
    print(f"  ┌──────────────────────────────────────┐")
    print(f"  │     CÓDIGO DE VERIFICAÇÃO:  {codigo}    │")
    print(f"  └──────────────────────────────────────┘")
    print(f"  Válido por {OTP_VALIDADE} segundos.")
    print("═" * 56 + "\n")

    logger.info(f"OTP GERADO | user={usuario} | enviado para {email} | codigo={codigo}")
    return codigo


def verificar_otp(usuario: str, codigo_informado: str) -> bool:
    """Valida o OTP: confere código e expiração, e consome o código."""
    pendente = _otp_pendente.get(usuario)
    if not pendente:
        return False
    if time.time() > pendente["expira_em"]:
        logger.warning(f"OTP EXPIRADO | user={usuario}")
        _otp_pendente.pop(usuario, None)
        return False
    if secrets.compare_digest(pendente["codigo"], codigo_informado.strip()):
        _otp_pendente.pop(usuario, None)   # uso único — consome o código
        return True
    return False


# ─────────────────────────────────────────────────────────
#  TEMPLATES HTML
# ─────────────────────────────────────────────────────────
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><title>Login Seguro</title>
<style>
  body{font-family:'Segoe UI',Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;background:#0f172a;}
  .box{background:#1e293b;padding:40px;border-radius:12px;width:340px;border:1px solid #334155;}
  h2{margin-top:0;color:#f8fafc;text-align:center;font-weight:600;}
  .badge{background:#065f46;color:#a7f3d0;padding:6px 10px;border-radius:6px;font-size:11px;text-align:center;margin-bottom:20px;border:1px solid #059669;}
  label{display:block;margin-bottom:4px;font-size:13px;color:#94a3b8;}
  input{width:100%;padding:11px;box-sizing:border-box;border:1px solid #475569;border-radius:6px;margin-bottom:16px;font-size:14px;background:#0f172a;color:#f8fafc;}
  button{width:100%;padding:12px;background:#3b82f6;color:#fff;border:none;border-radius:6px;font-size:15px;cursor:pointer;font-weight:600;}
  button:hover{background:#2563eb;}
  .erro{color:#f87171;font-size:13px;margin-bottom:12px;text-align:center;background:#450a0a;padding:8px;border-radius:6px;}
  .info{color:#93c5fd;font-size:12px;text-align:center;margin-top:12px;}
</style></head><body>
<div class="box">
  <div class="badge">🛡️ AMBIENTE PROTEGIDO — Bloqueio + 2FA ATIVO</div>
  <h2>Acesso Seguro</h2>
  {% if erro %}<div class="erro">{{ erro }}</div>{% endif %}
  <form method="POST" action="/login">
    <label>Usuário</label>
    <input type="text" name="usuario" placeholder="Digite o usuário" required autocomplete="off">
    <label>Senha</label>
    <input type="password" name="senha" placeholder="Digite a senha" required>
    <button type="submit">Entrar</button>
  </form>
  <div class="info">Após {{ max_tent }} tentativas falhas, o IP será bloqueado por {{ tempo_min }} minutos.</div>
</div></body></html>
"""

BLOQUEADO_HTML = """
<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><title>IP Bloqueado</title>
<style>
  body{font-family:'Segoe UI',Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;background:#0f172a;}
  .box{background:#1e293b;padding:40px;border-radius:12px;width:400px;border:1px solid #7f1d1d;text-align:center;}
  h2{color:#ef4444;}p{color:#94a3b8;}
  .timer{color:#f87171;font-size:22px;font-weight:bold;margin:16px 0;font-family:monospace;}
</style></head><body>
<div class="box">
  <h2>🚫 Acesso Bloqueado</h2>
  <p>Muitas tentativas de login falharam a partir deste IP.</p>
  <div class="timer">Aguarde {{ segundos }}s</div>
  <p>Por motivos de segurança, seu acesso foi temporariamente suspenso.</p>
</div></body></html>
"""

OTP_HTML = """
<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><title>Verificação 2FA</title>
<style>
  body{font-family:'Segoe UI',Arial,sans-serif;display:flex;justify-content:center;align-items:center;height:100vh;margin:0;background:#0f172a;}
  .box{background:#1e293b;padding:40px;border-radius:12px;width:380px;border:1px solid #334155;text-align:center;}
  h2{color:#f8fafc;margin-top:0;}
  p{color:#94a3b8;font-size:14px;}
  input{width:100%;padding:14px;box-sizing:border-box;border:1px solid #475569;border-radius:8px;margin-bottom:16px;font-size:20px;background:#0f172a;color:#f8fafc;text-align:center;letter-spacing:8px;font-family:monospace;}
  button{width:100%;padding:12px;background:#10b981;color:#fff;border:none;border-radius:6px;font-size:15px;cursor:pointer;font-weight:600;}
  .erro{color:#f87171;font-size:13px;margin-bottom:12px;}
  .instrucao{background:#172554;border:1px solid #1e40af;border-radius:6px;padding:12px;margin-bottom:16px;color:#93c5fd;font-size:12px;}
</style></head><body>
<div class="box">
  <h2>🔐 Verificação em Duas Etapas</h2>
  <div class="instrucao">
    📧 Um código de 6 dígitos foi enviado para<br>
    <strong>{{ email }}</strong><br><br>
    No laboratório, o código aparece no <strong>terminal do servidor</strong>.
  </div>
  {% if erro %}<div class="erro">{{ erro }}</div>{% endif %}
  <p>Digite o código de verificação:</p>
  <form method="POST" action="/verificar-2fa">
    <input type="text" name="codigo" placeholder="000000" maxlength="6" pattern="[0-9]{6}" required autocomplete="off" autofocus>
    <button type="submit">Verificar</button>
  </form>
</div></body></html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8"><title>Dashboard Seguro</title>
<style>
  body{font-family:'Segoe UI',Arial,sans-serif;max-width:640px;margin:80px auto;padding:0 20px;background:#0f172a;color:#f8fafc;}
  .card{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:32px;}
  h2{color:#34d399;margin-top:0;}
  .badge{background:#14532d;color:#a7f3d0;padding:8px 14px;border-radius:6px;font-size:13px;display:inline-block;margin-bottom:16px;}
  ul{color:#94a3b8;padding-left:20px;}a{color:#60a5fa;}
</style></head><body>
<div class="card">
  <div class="badge">✅ AUTENTICADO COM 2FA</div>
  <h2>Bem-vindo, {{ nome }}!</h2>
  <p>Login completo com sucesso usando autenticação de dois fatores.</p>
  <p><strong>Defesas que protegeram este acesso:</strong></p>
  <ul>
    <li>Senha armazenada com <strong>bcrypt + salt</strong></li>
    <li>Bloqueio automático após {{ max_tent }} tentativas falhas</li>
    <li>Código OTP de uso único verificado (válido por {{ otp_validade }}s)</li>
    <li>Evento registrado em log de auditoria</li>
  </ul>
  <p><a href="/logout">Sair</a></p>
</div></body></html>
"""


# ─────────────────────────────────────────────────────────
#  ROTAS
# ─────────────────────────────────────────────────────────
@app.route("/")
def index():
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    ip = request.remote_addr
    bloqueado, segundos = verificar_bloqueio(ip)
    if bloqueado:
        logger.warning(f"ACESSO BLOQUEADO | IP={ip} | restam {segundos}s")
        return render_template_string(BLOQUEADO_HTML, segundos=segundos), 429

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha   = request.form.get("senha", "")
        dados   = USUARIOS.get(usuario)

        if dados and check_password_hash(dados["senha_hash"], senha):
            resetar_contador(ip, usuario)
            session["usuario_pendente"] = usuario
            gerar_otp(usuario)   # gera e "envia" o código
            logger.info(f"CREDENCIAIS OK | IP={ip} | user={usuario} | aguardando 2FA")
            return redirect("/verificar-2fa")
        else:
            time.sleep(DELAY_RESPOSTA)
            if registrar_falha(ip, usuario):
                return render_template_string(BLOQUEADO_HTML, segundos=TEMPO_BLOQUEIO), 429
            restantes = MAX_TENTATIVAS - _tentativas.get(ip, {}).get("count", 0)
            erro = f"Credenciais inválidas. Tentativas restantes: {restantes}"
            return render_template_string(LOGIN_HTML, erro=erro,
                max_tent=MAX_TENTATIVAS, tempo_min=TEMPO_BLOQUEIO // 60)

    return render_template_string(LOGIN_HTML, erro="",
        max_tent=MAX_TENTATIVAS, tempo_min=TEMPO_BLOQUEIO // 60)


@app.route("/verificar-2fa", methods=["GET", "POST"])
def verificar_2fa():
    usuario = session.get("usuario_pendente")
    if not usuario:
        return redirect("/login")

    email = USUARIOS[usuario]["email"]

    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip()
        if verificar_otp(usuario, codigo):
            session.pop("usuario_pendente", None)
            session["usuario"] = usuario
            session["nome"]    = USUARIOS[usuario]["nome"]
            logger.info(f"2FA OK | user={usuario} | LOGIN COMPLETO")
            return redirect("/dashboard")
        else:
            logger.warning(f"2FA FALHOU | user={usuario} | codigo={codigo}")
            return render_template_string(OTP_HTML,
                erro="Código inválido ou expirado. Tente novamente.", email=email)

    return render_template_string(OTP_HTML, erro="", email=email)


@app.route("/dashboard")
def dashboard():
    if "usuario" not in session:
        return redirect("/login")
    return render_template_string(DASHBOARD_HTML,
        nome=session.get("nome", session["usuario"]),
        max_tent=MAX_TENTATIVAS, otp_validade=OTP_VALIDADE)


@app.route("/logout")
def logout():
    u = session.get("usuario", "?")
    session.clear()
    logger.info(f"LOGOUT | user={u}")
    return redirect("/login")


@app.route("/status/bloqueios")
def status_bloqueios():
    agora = time.time()
    return {
        ip: {
            "tentativas": d["count"],
            "bloqueado": d["bloqueado_ate"] > agora,
            "segundos_restantes": max(0, int(d["bloqueado_ate"] - agora)),
        }
        for ip, d in _tentativas.items()
    }


if __name__ == "__main__":
    print("=" * 60)
    print("  APP SEGURA v2 — Porta 5001")
    print(f"  Acesse: http://0.0.0.0:5001/login")
    print(f"  Bloqueio: {MAX_TENTATIVAS} tentativas -> {TEMPO_BLOQUEIO}s")
    print(f"  2FA: codigo OTP de uso unico (valido por {OTP_VALIDADE}s)")
    print(f"  >> O codigo 2FA aparece AQUI no terminal a cada login <<")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5001, debug=False)