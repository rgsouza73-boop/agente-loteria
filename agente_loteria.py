"""
Agente de Conferência de Loteria
=================================
Lê jogos ativos (status "X") da planilha Excel, busca os resultados
na API da Caixa Econômica Federal e envia o resultado por WhatsApp via Evolution API.

Autor: gerado por Claude / Cowork
"""

import os
import time
import requests
import openpyxl
from datetime import datetime
from dotenv import load_dotenv
from whatsapp_sender import enviar_whatsapp

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

PLANILHA = os.getenv("CAMINHO_PLANILHA", r"D:\Meu Drive\Jogos lotericos\Jogos da  lotofacil_v1.xlsx")

# URLs da API da Caixa Econômica Federal
API_BASE = "https://servicebus2.caixa.gov.br/portaldeloterias/api"

LOTERIAS = {
    "lotofacil": {
        "api_path": "lotofacil",
        "aba": "Tabela_Jogos Lotofacil",
        "col_inicio": 3,   # Coluna C
        "col_fim": 17,     # Coluna Q  (C até Q = 15 números)
        "linha_inicio": 6,
        "linha_fim": 25,
        "col_status": 2,   # Coluna B
        "numeros_sorteados_key": "listaDezenas",
        "total_numeros": 15,
        "nome_exibicao": "Lotofácil",
    },
    "megasena": {
        "api_path": "megasena",
        "aba": "Tabela_Jogos MegaSena",
        "col_inicio": 3,   # Coluna C
        "col_fim": 8,      # Coluna H  (C até H = 6 números)
        "linha_inicio": 6,
        "linha_fim": 25,
        "col_status": 2,   # Coluna B
        "numeros_sorteados_key": "listaDezenas",
        "total_numeros": 6,
        "nome_exibicao": "Mega-Sena",
    },
}


def get_numero_concurso(ws) -> str:
    """Lê o número do concurso da célula B1."""
    valor = ws["B1"].value
    if valor is None:
        raise ValueError("Número do concurso não encontrado na célula B1!")
    return str(int(valor))


def get_data_sorteio(ws) -> str:
    """Lê a data do sorteio da célula B3."""
    valor = ws["B3"].value
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y")
    return str(valor) if valor else "N/D"


def buscar_resultado_caixa(loteria: str, concurso: str, max_tentativas: int = 5) -> dict:
    """
    Busca resultado do concurso na API da Caixa.
    Tenta até max_tentativas vezes com intervalo de 30s (resultado pode demorar).
    """
    api_path = LOTERIAS[loteria]["api_path"]
    url = f"{API_BASE}/{api_path}/{concurso}"

    for tentativa in range(1, max_tentativas + 1):
        try:
            print(f"[{loteria.upper()}] Buscando resultado concurso {concurso} (tentativa {tentativa}/{max_tentativas})...")
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(url, headers=headers, timeout=15)

            if resp.status_code == 200:
                dados = resp.json()
                print(f"[{loteria.upper()}] Resultado obtido com sucesso!")
                return dados
            elif resp.status_code == 404:
                print(f"[{loteria.upper()}] Concurso {concurso} ainda não disponível. Aguardando 30s...")
                time.sleep(30)
            else:
                print(f"[{loteria.upper()}] Erro HTTP {resp.status_code}. Aguardando 30s...")
                time.sleep(30)

        except requests.RequestException as e:
            print(f"[{loteria.upper()}] Erro de conexão: {e}. Aguardando 30s...")
            time.sleep(30)

    raise RuntimeError(f"Não foi possível obter resultado do {loteria} concurso {concurso} após {max_tentativas} tentativas.")


def extrair_numeros_sorteados(dados: dict, loteria: str) -> list[int]:
    """Extrai e ordena os números sorteados do JSON da Caixa."""
    key = LOTERIAS[loteria]["numeros_sorteados_key"]
    numeros = dados.get(key, [])
    return sorted([int(n) for n in numeros])


def ler_jogos_ativos(ws, loteria: str) -> list[dict]:
    """
    Lê todos os jogos com status 'X' na planilha.
    Retorna lista de dicts com linha e números de cada jogo ativo.
    """
    cfg = LOTERIAS[loteria]
    jogos_ativos = []

    for linha in range(cfg["linha_inicio"], cfg["linha_fim"] + 1):
        status = ws.cell(row=linha, column=cfg["col_status"]).value

        if str(status).strip().upper() == "X":
            numeros = []
            for col in range(cfg["col_inicio"], cfg["col_fim"] + 1):
                val = ws.cell(row=linha, column=col).value
                if val is not None:
                    try:
                        numeros.append(int(val))
                    except (ValueError, TypeError):
                        pass

            if numeros:
                jogos_ativos.append({
                    "linha": linha,
                    "numeros": sorted(numeros),
                })

    return jogos_ativos


def conferir_jogo(jogo: dict, sorteados: list[int]) -> dict:
    """Compara os números do jogo com os sorteados e retorna estatísticas."""
    acertos = sorted(set(jogo["numeros"]) & set(sorteados))
    return {
        "linha": jogo["linha"],
        "numeros_jogo": jogo["numeros"],
        "sorteados": sorteados,
        "acertos": acertos,
        "qtd_acertos": len(acertos),
    }


def formatar_numeros(numeros: list[int]) -> str:
    """Formata lista de números com zero à esquerda."""
    return "  ".join(f"{n:02d}" for n in numeros)


def gerar_mensagem(loteria: str, concurso: str, data_sorteio: str,
                   resultados: list[dict]) -> str:
    """Gera o texto da mensagem WhatsApp."""
    cfg = LOTERIAS[loteria]
    nome = cfg["nome_exibicao"]
    total = cfg["total_numeros"]

    linhas = [
        f"🎲 *{nome} — Concurso {concurso}*",
        f"📅 Data: {data_sorteio}",
        f"",
        f"🔢 *Números Sorteados:*",
        f"`{formatar_numeros(resultados[0]['sorteados'])}`",
        f"",
        f"━━━━━━━━━━━━━━━━━━━━",
    ]

    for i, res in enumerate(resultados, start=1):
        qtd = res["qtd_acertos"]
        emoji = "🏆" if qtd >= total - 2 else ("✅" if qtd >= total - 4 else "❌")

        linhas.append(f"{emoji} *Jogo {i}* (linha {res['linha']}):")
        linhas.append(f"   Seus números: `{formatar_numeros(res['numeros_jogo'])}`")
        linhas.append(f"   Acertos: *{qtd}* → {formatar_numeros(res['acertos']) if res['acertos'] else 'nenhum'}")
        linhas.append("")

    linhas.append(f"Total de jogos conferidos: {len(resultados)}")
    return "\n".join(linhas)


def processar_loteria(loteria: str):
    """Fluxo completo: ler planilha → buscar API → comparar → enviar WhatsApp."""
    cfg = LOTERIAS[loteria]
    nome = cfg["nome_exibicao"]

    print(f"\n{'='*50}")
    print(f"Processando: {nome}")
    print(f"{'='*50}")

    # Abre a planilha
    try:
        wb = openpyxl.load_workbook(PLANILHA, data_only=True)
    except FileNotFoundError:
        print(f"ERRO: Planilha não encontrada em: {PLANILHA}")
        return
    except Exception as e:
        print(f"ERRO ao abrir planilha: {e}")
        return

    # Verifica se a aba existe
    if cfg["aba"] not in wb.sheetnames:
        print(f"ERRO: Aba '{cfg['aba']}' não encontrada na planilha.")
        print(f"Abas disponíveis: {wb.sheetnames}")
        return

    ws = wb[cfg["aba"]]

    # Lê número do concurso e data
    try:
        concurso = get_numero_concurso(ws)
        data_sorteio = get_data_sorteio(ws)
    except ValueError as e:
        print(f"ERRO: {e}")
        return

    print(f"Concurso: {concurso} | Data: {data_sorteio}")

    # Lê jogos ativos
    jogos_ativos = ler_jogos_ativos(ws, loteria)
    if not jogos_ativos:
        print(f"Nenhum jogo com status 'X' encontrado na aba {cfg['aba']}.")
        return

    print(f"Jogos ativos encontrados: {len(jogos_ativos)}")

    # Busca resultado na API da Caixa
    try:
        dados_caixa = buscar_resultado_caixa(loteria, concurso)
    except RuntimeError as e:
        print(f"ERRO: {e}")
        return

    sorteados = extrair_numeros_sorteados(dados_caixa, loteria)
    print(f"Números sorteados: {formatar_numeros(sorteados)}")

    # Confere cada jogo
    resultados = [conferir_jogo(jogo, sorteados) for jogo in jogos_ativos]

    # Gera e envia mensagem
    mensagem = gerar_mensagem(loteria, concurso, data_sorteio, resultados)
    print("\n--- Prévia da mensagem ---")
    print(mensagem)
    print("--------------------------\n")

    enviar_whatsapp(mensagem)
    print(f"✅ Mensagem enviada para WhatsApp!")


def main():
    """Ponto de entrada: processa as duas loterias."""
    print(f"\n🎯 Agente de Loteria iniciado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    for loteria in LOTERIAS:
        try:
            processar_loteria(loteria)
        except Exception as e:
            print(f"ERRO inesperado ao processar {loteria}: {e}")

    print(f"\n✅ Agente concluído em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")


if __name__ == "__main__":
    main()
