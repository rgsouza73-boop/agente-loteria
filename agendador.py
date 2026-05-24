"""
Agendador de Sorteios - Loteria
=================================
Mantém o agente rodando e executa a conferência automaticamente
nos horários dos sorteios da Lotofácil e Mega-Sena.

Horários de sorteio (Horário de Brasília):
  - Lotofácil: Segunda, Quarta, Sexta e Sábado às 20h30
  - Mega-Sena:  Quarta e Sábado às 20h30

O agente espera até 21h00 para tentar buscar o resultado
(a Caixa pode demorar alguns minutos para publicar).

Como usar:
  python agendador.py
"""

import schedule
import time
import logging
from datetime import datetime
from agente_loteria import processar_loteria

# Configuração de log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("loteria_agent.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# Horário de execução (após o sorteio, para dar tempo de publicação)
HORARIO_EXECUCAO = "20:45"  # 20h45 — 15 min após o sorteio


def job_lotofacil():
    """Tarefa agendada para conferir Lotofácil."""
    log.info("⏰ Horário de conferência da Lotofácil!")
    try:
        processar_loteria("lotofacil")
    except Exception as e:
        log.error(f"Erro ao processar Lotofácil: {e}")


def job_megasena():
    """Tarefa agendada para conferir Mega-Sena."""
    log.info("⏰ Horário de conferência da Mega-Sena!")
    try:
        processar_loteria("megasena")
    except Exception as e:
        log.error(f"Erro ao processar Mega-Sena: {e}")


def job_ambas():
    """Tarefa agendada para dias em que ambas sorteiam (Quarta e Sábado)."""
    job_lotofacil()
    job_megasena()


def configurar_agenda():
    """Configura os horários de execução para cada dia da semana."""

    # Lotofácil: segunda, quarta, sexta, sábado
    schedule.every().monday.at(HORARIO_EXECUCAO).do(job_lotofacil)
    schedule.every().friday.at(HORARIO_EXECUCAO).do(job_lotofacil)

    # Quarta e Sábado: ambas sorteiam no mesmo dia
    schedule.every().wednesday.at(HORARIO_EXECUCAO).do(job_ambas)
    schedule.every().saturday.at(HORARIO_EXECUCAO).do(job_ambas)

    # Sorteio especial Mega-Sena domingo 25/05/2026 às 11h
    schedule.every().sunday.at("11:15").do(job_megasena)

    log.info("📅 Agenda configurada:")
    log.info(f"  Lotofácil  → Segunda, Quarta, Sexta e Sábado às {HORARIO_EXECUCAO}")
    log.info(f"  Mega-Sena  → Quarta e Sábado às {HORARIO_EXECUCAO}")
    log.info(f"  Mega-Sena  → Domingo às 11:15 (sorteio especial)")


def main():
    log.info("🚀 Agendador de Loteria iniciado!")
    log.info("   Pressione Ctrl+C para encerrar.\n")

    configurar_agenda()

    # Loop principal
    while True:
        schedule.run_pending()
        time.sleep(30)  # Verifica a cada 30 segundos


if __name__ == "__main__":
    main()
