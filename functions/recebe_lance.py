from scripts.lib.json_store import push_json_array
from datetime import datetime
import json


def handler(event, context=None):
	"""
	Lambda que recebe um lance de leilão de cavalo e adiciona na fila.
	"""
	lance = json.loads(event) if isinstance(event, str) else event
	enqueued_at = datetime.utcnow().isoformat()
	registro = { **lance, "enqueuedAt": enqueued_at }
	
	# Adiciona o lance na fila SQS (Lances Recebidos)
	push_json_array("data/filas/filaLancesRecebidos.json", registro)
	
	# Envia log para CloudWatch
	push_json_array("data/logs/TabelaLogs.json", { 
		"origem": "recebeLance", 
		"leilaoId": lance.get("leilaoId"),
		"cavaloId": lance.get("cavaloId"),
		"lanceId": lance.get("lanceId"),
		"valor": lance.get("valor"),
		"acao": "LANCE_ENFILEIRADO",
		"data": enqueued_at 
	})
	
	return { "ok": True, "lanceId": lance.get("lanceId"), "leilaoId": lance.get("leilaoId") }


if __name__ == "__main__":
	with open('events/lance.recebido.json', 'r', encoding='utf-8') as f:
		print(handler(json.load(f)))

