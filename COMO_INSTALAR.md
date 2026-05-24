# 🎲 Agente de Conferência de Loteria — Guia de Instalação

## O que este agente faz

- Lê seus jogos ativos (marcados com **X**) na planilha Excel
- Busca automaticamente os resultados na API da Caixa Econômica Federal
- Compara seus números com os sorteados
- Envia o resultado **direto no seu WhatsApp** — de graça, via Evolution API

---

## Visão geral da arquitetura

```
Planilha Excel  →  agente_loteria.py  →  API da Caixa  →  resultado
                                    ↓
                           whatsapp_sender.py
                                    ↓
                      Evolution API (Docker, local)
                                    ↓
                          Seu WhatsApp 📱
```

---

## Pré-requisitos

- **Python 3.10+** — [python.org/downloads](https://www.python.org/downloads/)
- **Docker Desktop** — [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/) *(gratuito)*
- A planilha em: `D:\Meu Drive\Jogos lotericos\Jogos da  lotofacil_v1.xlsx`

---

## Passo 1 — Instalar as dependências Python

Abra o **Prompt de Comando** e execute:

```bash
pip install openpyxl requests python-dotenv schedule
```

---

## Passo 2 — Instalar o Docker Desktop

1. Baixe e instale o **Docker Desktop** em [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/)
2. Após instalar, abra o Docker Desktop e aguarde ele iniciar (ícone na bandeja do sistema)
3. Confirme que está funcionando:
   ```bash
   docker --version
   ```
   Deve exibir algo como: `Docker version 26.x.x`

---

## Passo 3 — Subir a Evolution API

Na pasta onde estão os arquivos do agente, abra o **Prompt de Comando** e execute:

```bash
docker compose up -d
```

Aguarde o download da imagem (só na primeira vez). Quando terminar, o servidor estará rodando em `http://localhost:8080`.

Para verificar se subiu corretamente:
```bash
docker compose ps
```
Deve mostrar `evolution-loteria` com status `running`.

---

## Passo 4 — Configurar o arquivo .env

1. Renomeie `.env.exemplo` para `.env`
2. Preencha apenas o seu número:

```
CAMINHO_PLANILHA=D:\Meu Drive\Jogos lotericos\Jogos da  lotofacil_v1.xlsx

EVOLUTION_API_URL=http://localhost:8080
EVOLUTION_API_KEY=loteria-chave-secreta-2024
EVOLUTION_INSTANCE=loteria
MEU_WHATSAPP=5511999999999   ← substitua pelo seu número real
```

> ⚠️ O número deve ter só dígitos: DDI (55) + DDD + número, sem `+`, traços ou espaços.
> Exemplo: `+55 11 99999-9999` → `5511999999999`

---

## Passo 5 — Conectar seu WhatsApp

Execute o script de configuração:

```bash
python whatsapp_sender.py
```

Ele vai:
1. Criar a sessão na Evolution API
2. Gerar um arquivo `qrcode_whatsapp.png` na pasta

**Abra o arquivo `qrcode_whatsapp.png`** e escaneie com seu WhatsApp:
- No WhatsApp: toque em `⋮` (3 pontos) → **Aparelhos conectados** → **Conectar aparelho**
- Aponte a câmera para o QR Code

Após escanear, você verá a mensagem `✅ conectado` no terminal.

---

## Passo 6 — Enviar mensagem de teste

```bash
python whatsapp_sender.py teste
```

Você deve receber no WhatsApp: *"✅ Agente de Loteria configurado com sucesso!"* 🎉

---

## Passo 7 — Testar a conferência completa

```bash
python agente_loteria.py
```

O agente vai ler sua planilha, buscar o resultado do concurso em **B1** e enviar o WhatsApp.

---

## Passo 8 — Iniciar o agendador automático

```bash
python agendador.py
```

O agendador fica ativo e executa às **20h45** nos dias de sorteio:

| Loteria     | Dias                                     |
|-------------|------------------------------------------|
| Lotofácil   | Segunda, Quarta, Sexta e Sábado          |
| Mega-Sena   | Quarta e Sábado                          |

> 💡 Deixe o terminal aberto enquanto quiser que o agente funcione.
> O computador precisa estar ligado e o Docker rodando nos dias de sorteio.

---

## Manutenção

**Parar o servidor Evolution API:**
```bash
docker compose down
```

**Reiniciar após reiniciar o computador:**
```bash
docker compose up -d
```

**Ver logs do servidor:**
```bash
docker compose logs -f
```

---

## Estrutura dos arquivos

```
📁 pasta-do-agente/
├── agente_loteria.py      ← Script principal (lógica de conferência)
├── whatsapp_sender.py     ← Módulo de envio WhatsApp (Evolution API)
├── agendador.py           ← Agendador automático por horário
├── docker-compose.yml     ← Servidor Evolution API (WhatsApp local)
├── .env                   ← Suas configurações (NÃO compartilhe!)
├── .env.exemplo           ← Modelo do .env
└── COMO_INSTALAR.md       ← Este guia
```

---

## Exemplo de mensagem recebida no WhatsApp

```
🎲 Lotofácil — Concurso 3215
📅 Data: 24/05/2026

🔢 Números Sorteados:
01  02  05  07  09  11  13  14  16  18  20  21  22  24  25

━━━━━━━━━━━━━━━━━━━━
✅ Jogo 1 (linha 6):
   Seus números: 01  03  05  07  09  11  13  15  17  19  21  22  23  24  25
   Acertos: 10 → 01  05  07  09  11  13  21  22  24  25

❌ Jogo 2 (linha 7):
   Seus números: 02  04  06  08  10  12  14  16  18  20  21  23  24  25  01
   Acertos: 6 → 02  14  16  18  20  24

Total de jogos conferidos: 2
```

---

## Problemas comuns

| Problema | Solução |
|----------|---------|
| `ModuleNotFoundError` | Rode `pip install openpyxl requests python-dotenv schedule` |
| Servidor não encontrado em localhost:8080 | Verifique se o Docker está rodando: `docker compose ps` |
| QR Code não aparece | Aguarde 10s e rode `python whatsapp_sender.py` novamente |
| WhatsApp desconectou | Re-escaneie o QR: `python whatsapp_sender.py` |
| Planilha não encontrada | Verifique o caminho no `.env` |
| Resultado não disponível | Normal! A Caixa pode demorar. O agente tenta 5x com 30s de intervalo |

---

*Criado com Claude / Cowork — Maio 2026*
