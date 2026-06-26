#!/usr/bin/env python3
"""
gerar_hashes.py — Gera arquivo de hashes MD5 para demonstração com John the Ripper
Atividade Prática: Segurança de Credenciais e Autenticação — IFTM

Uso: python3 gerar_hashes.py
Saída: hashes.txt (formato user:hash compatível com John the Ripper)
"""

import hashlib

# Mapeamento usuário → senha (como estaria em um BD comprometido)
CREDENCIAIS = {
    "admin":  "admin123",       # Senha extremamente fraca — top 10 mais usadas
    "joao":   "123456",         # Mais comum do mundo
    "maria":  "qwerty",         # Top 5 mais usadas
    "pedro":  "pedro2024",      # Padrão nome+ano
    "gestor": "empresa@1",      # Moderadamente fraca
    "auditor":"S3nh@F0rte!2024",# Senha forte — não deve ser quebrada pela wordlist
}


def md5(texto: str) -> str:
    return hashlib.md5(texto.encode()).hexdigest()


def main():
    print("=" * 55)
    print("  Gerador de Hashes MD5 para John the Ripper")
    print("  [APENAS PARA FINS EDUCACIONAIS — LAB IFTM]")
    print("=" * 55)

    hashes = []
    for usuario, senha in CREDENCIAIS.items():
        h = md5(senha)
        hashes.append(f"{usuario}:{h}")
        print(f"  {usuario:10s} | {senha:20s} | {h}")

    with open("hashes.txt", "w") as f:
        f.write("\n".join(hashes) + "\n")

    print("\n[+] Arquivo 'hashes.txt' gerado com sucesso!")
    print("[+] Para quebrar com John the Ripper:")
    print("    john --format=raw-md5 --wordlist=wordlists/wordlist.txt hashes.txt")
    print("    john --show --format=raw-md5 hashes.txt")


if __name__ == "__main__":
    main()
