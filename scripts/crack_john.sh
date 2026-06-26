#!/usr/bin/env bash
# ============================================================
#  crack_john.sh — Quebra de Hashes MD5 com John the Ripper
#  Atividade: Segurança de Credenciais e Autenticação — IFTM
#
#  ATENÇÃO: Execute APENAS em ambiente de laboratório isolado.
# ============================================================

VERDE='\033[0;32m'
AMARELO='\033[1;33m'
AZUL='\033[0;34m'
VERMELHO='\033[0;31m'
RESET='\033[0m'

HASHES_FILE="hashes.txt"
WORDLIST="wordlists/wordlist.txt"
JOHN_POT="john_lab.pot"    # Arquivo de resultados isolado (não mistura com ~/.john)

echo -e "${AMARELO}"
echo "  ╔══════════════════════════════════════════╗"
echo "  ║   John the Ripper — Demo Educacional     ║"
echo "  ║   Quebra de Hashes MD5 — Lab IFTM        ║"
echo "  ╚══════════════════════════════════════════╝"
echo -e "${RESET}"

# ── Verificar dependências ──────────────────────────────────
if ! command -v john &>/dev/null; then
  echo -e "${VERMELHO}[!] John the Ripper não encontrado.${RESET}"
  echo "    Ubuntu/Debian: sudo apt install john"
  echo "    Kali Linux:    já vem pré-instalado"
  exit 1
fi

# ── Verificar arquivos necessários ─────────────────────────
if [ ! -f "$HASHES_FILE" ]; then
  echo -e "${AZUL}[*] Arquivo de hashes não encontrado. Gerando...${RESET}"
  python3 scripts/gerar_hashes.py
fi

if [ ! -f "$WORDLIST" ]; then
  echo -e "${VERMELHO}[!] Wordlist não encontrada em: ${WORDLIST}${RESET}"
  echo "    Baixe rockyou.txt: /usr/share/wordlists/rockyou.txt (Kali Linux)"
  exit 1
fi

echo -e "${AZUL}[*] Arquivo de hashes: ${HASHES_FILE}${RESET}"
echo -e "${AZUL}[*] Wordlist: ${WORDLIST} ($(wc -l < "$WORDLIST") entradas)${RESET}"
echo ""

# ── ETAPA 1: Exibir hashes a serem quebrados ───────────────
echo -e "${AMARELO}━━━━ HASHES MD5 ALVO ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
cat "$HASHES_FILE"
echo ""

# ── ETAPA 2: Ataque via wordlist ────────────────────────────
echo -e "${AMARELO}━━━━ ETAPA 1: Dictionary Attack (Wordlist) ━━━━━━━━━━━${RESET}"
echo -e "${AZUL}[*] Iniciando às $(date '+%H:%M:%S')...${RESET}"

INICIO=$(date +%s)

john \
  --format=raw-md5 \
  --wordlist="$WORDLIST" \
  --pot="$JOHN_POT" \
  "$HASHES_FILE"

FIM=$(date +%s)
echo -e "${VERDE}[+] Etapa 1 concluída em $((FIM - INICIO))s${RESET}"

# ── ETAPA 3: Exibir senhas descobertas ─────────────────────
echo ""
echo -e "${AMARELO}━━━━ ETAPA 2: Resultados — Senhas Descobertas ━━━━━━━━${RESET}"
john --show --format=raw-md5 --pot="$JOHN_POT" "$HASHES_FILE"

# ── ETAPA 4: Ataque com regras (mangling) ──────────────────
echo ""
echo -e "${AMARELO}━━━━ ETAPA 3: Ataque com Regras (mangling) ━━━━━━━━━━${RESET}"
echo -e "${AZUL}[*] Aplicando transformações: maiúsculas, sufixos numéricos, l33t speak...${RESET}"

john \
  --format=raw-md5 \
  --wordlist="$WORDLIST" \
  --rules=best64 \
  --pot="$JOHN_POT" \
  "$HASHES_FILE" 2>/dev/null || true

echo ""
echo -e "${AMARELO}━━━━ RESULTADO FINAL ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
john --show --format=raw-md5 --pot="$JOHN_POT" "$HASHES_FILE"

echo ""
echo -e "${VERDE}[+] Arquivo de resultados: ${JOHN_POT}${RESET}"
echo -e "${VERDE}[+] Demonstração: Hashes MD5 sem salt são trivialmente quebráveis.${RESET}"
echo -e "${AMARELO}[!] A senha 'auditor' (forte) NÃO deve aparecer nos resultados.${RESET}"
