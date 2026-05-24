"""
Módulo de Envio WhatsApp via Evolution API (gratuito, local)
=============================================================
Envia mensagens WhatsApp usando a Evolution API rodando no seu computador.
Sem custo nenhum — você usa seu próprio número de WhatsApp.

Configuração necessária no arquivo .env:
  EVOLUTION_API_URL      = http://localhost:8080        (URL do servidor local)
  EVOLUTION_API_KEY      = sua-chave-secreta            (definida no docker-compose)
  EVOLUTION_INSTANCE     = loteria                      (nome da instância/sessão)
  MEU_WHATSAPP           = 5511999999999                (seu número, só dígitos, sem + ou espaço)
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

EVOLUTION_URL      = os.getenv("EVOLUTION_API_URL", "http://localhost:8080")
EVOLUTION_API_KEY  = os.getenv("EVOLUTION_API_KEY", "")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "loteria")
MEU_NUMERO         = os.getenv("MEU_WHATSAPP", "")


def _headers() -> dict:
    """Cabeçalhos HTTP para autenticação na Evolution API."""
    return {
        "Content-Type": "application/json",
        "apikey": EVOLUTION_API_KEY,
    }


def criar_instancia() -> bool:
    """
    Cria a instância/sessão na Evolution API (apenas na primeira vez).
    Retorna True se criada com sucesso ou se já existir.
    """
    url = f"{EVOLUTION_URL}/instance/create"
    payload = {
        "instanceName": EVOLUTION_INSTANCE,
        "qrcode": True,
        "integration": "WHATSAPP-BAILEYS",
    }
    resp = requests.post(url, json=payload, headers=_headers(), timeout=15)
    if resp.status_code in (200, 201):
        print(f"[Evolution] Instância '{EVOLUTION_INSTANCE}' criada!")
        return True
    elif resp.status_code == 409:
        print(f"[Evolution] Instância '{EVOLUTION_INSTANCE}' já existe.")
        return True
    else:
        print(f"[Evolution] Erro ao criar instância: {resp.status_code} — {resp.text}")
        return False


def obter_qrcode() -> str | None:
    """
    Obtém o QR Code para conectar seu WhatsApp à instância.
    Retorna a string base64 do QR ou None em caso de erro.
    """
    url = f"{EVOLUTION_URL}/instance/connect/{EVOLUTION_INSTANCE}"
    resp = requests.get(url, headers=_headers(), timeout=15)
    if resp.status_code == 200:
        dados = resp.json()
        # O QR pode estar em 'qrcode' ou 'base64'
        return dados.get("qrcode") or dados.get("base64")
    else:
        print(f"[Evolution] Erro ao obter QR: {resp.status_code} — {resp.text}")
        return None


def verificar_conexao() -> bool:
    """
    Verifica se a instância está conectada ao WhatsApp.
    Retorna True se conectado.
    """
    url = f"{EVOLUTION_URL}/instance/connectionState/{EVOLUTION_INSTANCE}"
    try:
        resp = requests.get(url, headers=_headers(), timeout=10)
        if resp.status_code == 200:
            estado = resp.json().get("instance", {}).get("state", "")
            conectado = estado == "open"
            print(f"[Evolution] Estado da conexão: {estado} ({'✅ conectado' if conectado else '❌ desconectado'})")
            return conectado
    except requests.RequestException as e:
        print(f"[Evolution] Erro ao verificar conexão: {e}")
    return False


def enviar_whatsapp(mensagem: str) -> str:
    """
    Envia uma mensagem de texto via WhatsApp usando a Evolution API local.

    Parâmetros:
        mensagem: Texto a ser enviado (suporta formatação WhatsApp: *negrito*, _itálico_).

    Retorna:
        ID da mensagem enviada.

    Lança:
        ValueError: Se as configurações não estiverem preenchidas.
        RuntimeError: Se o envio falhar.
    """
    if not EVOLUTION_API_KEY:
        raise ValueError(
            "EVOLUTION_API_KEY não configurada!\n"
            "Preencha no arquivo .env."
        )
    if not MEU_NUMERO:
        raise ValueError(
            "MEU_WHATSAPP não configurado!\n"
            "Ex: MEU_WHATSAPP=5511999999999 (só dígitos, sem + ou espaço)"
        )

    # Resolve o JID correto consultando a API (lida com o 9º dígito do Brasil)
    numero_limpo = MEU_NUMERO.strip().lstrip("+").replace(" ", "")
    try:
        r_check = requests.post(
            f"{EVOLUTION_URL}/chat/whatsappNumbers/{EVOLUTION_INSTANCE}",
            json={"numbers": [numero_limpo]},
            headers={**_headers()},
            timeout=10,
        )
        if r_check.status_code == 200:
            resultado = r_check.json()
            if resultado and resultado[0].get("exists"):
                numero_formatado = resultado[0]["jid"]
            else:
                numero_formatado = f"{numero_limpo}@s.whatsapp.net"
        else:
            numero_formatado = f"{numero_limpo}@s.whatsapp.net"
    except Exception:
        numero_formatado = f"{numero_limpo}@s.whatsapp.net"

    url = f"{EVOLUTION_URL}/message/sendText/{EVOLUTION_INSTANCE}"
    payload = {
        "number": numero_formatado,
        "textMessage": {"text": mensagem},
    }

    resp = requests.post(url, json=payload, headers=_headers(), timeout=15)

    if resp.status_code in (200, 201):
        dados = resp.json()
        msg_id = dados.get("key", {}).get("id", "N/D")
        print(f"[Evolution] ✅ Mensagem enviada! ID: {msg_id}")
        return msg_id
    else:
        raise RuntimeError(
            f"Erro ao enviar mensagem: HTTP {resp.status_code}\n"
            f"Resposta: {resp.text}"
        )


def configurar_e_conectar():
    """
    Utilitário interativo para primeira configuração:
    cria a instância e exibe o QR Code para conectar o WhatsApp.
    """
    print("=" * 50)
    print("  Configuração inicial — Evolution API")
    print("=" * 50)

    # Verifica se o servidor está acessível pelo endpoint correto
    try:
        resp = requests.get(f"{EVOLUTION_URL}/instance/fetchInstances", headers=_headers(), timeout=10)
        print(f"✅ Servidor Evolution API acessível em {EVOLUTION_URL}")
    except requests.RequestException as e:
        print(f"❌ Servidor não encontrado em {EVOLUTION_URL}")
        print(f"   Erro: {e}")
        print("   Certifique-se que o Docker está rodando: docker compose up -d")
        return

    # Cria a instância
    criar_instancia()

    # Verifica se já está conectado
    if verificar_conexao():
        print("✅ WhatsApp já está conectado! Pronto para enviar mensagens.")
        return

    # Obtém QR Code
    print("\n📱 Escaneie o QR Code abaixo com seu WhatsApp:")
    print("   (WhatsApp → ⋮ → Aparelhos conectados → Conectar aparelho)\n")
    qr = obter_qrcode()
    if qr:
        # Salva o QR como arquivo de imagem para facilitar a leitura
        import base64, os
        qr_data = qr.split(",")[-1]  # Remove prefixo "data:image/png;base64,"
        qr_path = os.path.join(os.path.dirname(__file__), "qrcode_whatsapp.png")
        with open(qr_path, "wb") as f:
            f.write(base64.b64decode(qr_data))
        print(f"✅ QR Code salvo em: {qr_path}")
        print("   Abra o arquivo e escaneie com o WhatsApp.")
    else:
        print("❌ Não foi possível obter o QR Code. Tente novamente em 10 segundos.")


def testar_envio():
    """Envia uma mensagem de teste para confirmar que tudo está funcionando."""
    print("Enviando mensagem de teste...")
    try:
        sid = enviar_whatsapp(
            "✅ *Agente de Loteria* configurado com sucesso!\n"
            "Você receberá os resultados dos sorteios aqui. 🎲🍀"
        )
        print(f"✅ Teste OK! ID da mensagem: {sid}")
    except Exception as e:
        print(f"❌ Erro no teste: {e}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "teste":
        testar_envio()
    else:
        configurar_e_conectar()