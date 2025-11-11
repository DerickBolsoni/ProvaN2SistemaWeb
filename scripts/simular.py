import json
import sys
import os
from pathlib import Path

# Garante que o projeto rode mesmo ao clicar "Run" no editor
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

from scripts.lib.json_store import write_json
from functions.recebe_lance import handler as recebe_lance
from functions.processar_lances import handler as processar_lances


def reset():
	"""Limpa todas as filas, notificações e logs"""
	write_json("data/filas/filaLancesRecebidos.json", [])
	write_json("data/notificacoes/filaNotificacoes.json", [])
	write_json("data/logs/TabelaLogs.json", [])
	write_json("data/dynamodb/bancoLeiloes.json", [])


def run_fluxo():
	"""Executa o fluxo completo: recebe lance -> processa lances"""
	with open('events/lance.recebido.json', 'r', encoding='utf-8') as f:
		evt = json.load(f)
	# Lambda 1: Recebe lance e coloca na fila SQS
	r1 = recebe_lance(evt)
	# Lambda 2: Processa TODOS os lances da fila SQS, atualiza DynamoDB e envia notificação SNS
	r2 = processar_lances()  # Sem evento - processa automaticamente todos da fila
	return { "r1": r1, "r2": r2 }


if __name__ == "__main__":
	cmd = sys.argv[1] if len(sys.argv) > 1 else "fluxo"
	if cmd == "reset":
		reset()
		print("OK reset")
	elif cmd == "recebe":
		with open('events/lance.recebido.json', 'r', encoding='utf-8') as f:
			print(recebe_lance(json.load(f)))
	elif cmd == "processar":
		with open('events/lance.status.json', 'r', encoding='utf-8') as f:
			print(processar_lances(json.load(f)))
	else:
		print(json.dumps(run_fluxo(), indent=2, ensure_ascii=False))
