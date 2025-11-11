from scripts.lib.json_store import read_json, write_json, push_json_array
from datetime import datetime
import json


def handler(event=None, context=None):
	"""
	Lambda que processa TODOS os lances da fila (não apenas um).
	Para cada lance:
	- Valida se é maior que o lance atual do leilão
	- Atualiza o lance vencedor no DynamoDB
	- Envia notificação
	"""
	# Lê a fila de lances
	fila = read_json("data/filas/filaLancesRecebidos.json", []) or []
	if not fila:
		return { "ok": False, "motivo": "Sem lances na fila", "processados": 0 }
	
	# Processa TODOS os lances da fila usando um for
	lances_processados = []
	banco = read_json("data/dynamodb/bancoLeiloes.json", []) or []
	
	for lance_msg in fila:
		leilao_id = lance_msg.get("leilaoId")
		cavalo_id = lance_msg.get("cavaloId")
		lance_id = lance_msg.get("lanceId")
		valor_lance = lance_msg.get("valor")
		comprador_id = lance_msg.get("compradorId")
		
		if not all([leilao_id, cavalo_id, lance_id, valor_lance, comprador_id]):
			# Lance inválido, pula
			push_json_array("data/logs/TabelaLogs.json", {
				"origem": "processarLances",
				"lanceId": lance_id,
				"acao": "LANCE_INVALIDO_IGNORADO",
				"data": datetime.utcnow().isoformat()
			})
			continue
		
		# Busca o leilão no banco
		leilao_existente = next((x for x in banco if x.get("leilaoId") == leilao_id), None)
		
		if not leilao_existente:
			# Cria novo leilão
			leilao_existente = {
				"leilaoId": leilao_id,
				"cavaloId": cavalo_id,
				"lanceAtual": valor_lance,
				"compradorAtual": comprador_id,
				"lanceId": lance_id,
				"criadoEm": datetime.utcnow().isoformat(),
				"atualizadoEm": datetime.utcnow().isoformat()
			}
			banco.append(leilao_existente)
		else:
			# Verifica se o novo lance é maior que o atual
			lance_atual = leilao_existente.get("lanceAtual", 0)
			if valor_lance > lance_atual:
				leilao_existente["lanceAtual"] = valor_lance
				leilao_existente["compradorAtual"] = comprador_id
				leilao_existente["lanceId"] = lance_id
				leilao_existente["atualizadoEm"] = datetime.utcnow().isoformat()
				
				# Envia notificação de novo lance vencedor
				push_json_array("data/notificacoes/filaNotificacoes.json", {
					"tipo": "NOVO_LANCE_VENCEDOR",
					"leilaoId": leilao_id,
					"cavaloId": cavalo_id,
					"lanceId": lance_id,
					"valor": valor_lance,
					"compradorId": comprador_id,
					"quando": datetime.utcnow().isoformat()
				})
			else:
				# Lance menor que o atual, apenas registra
				push_json_array("data/logs/TabelaLogs.json", {
					"origem": "processarLances",
					"leilaoId": leilao_id,
					"lanceId": lance_id,
					"valor": valor_lance,
					"acao": "LANCE_REJEITADO_MENOR_QUE_ATUAL",
					"data": datetime.utcnow().isoformat()
				})
		
		lances_processados.append({
			"lanceId": lance_id,
			"leilaoId": leilao_id,
			"valor": valor_lance,
			"processado": True
		})
		
		# Log de processamento
		push_json_array("data/logs/TabelaLogs.json", {
			"origem": "processarLances",
			"leilaoId": leilao_id,
			"lanceId": lance_id,
			"acao": "LANCE_PROCESSADO",
			"data": datetime.utcnow().isoformat()
		})
	
	# Limpa a fila após processar todos
	write_json("data/filas/filaLancesRecebidos.json", [])
	
	# Salva atualizações no DynamoDB
	write_json("data/dynamodb/bancoLeiloes.json", banco)
	
	return {
		"ok": True,
		"processados": len(lances_processados),
		"lances": lances_processados
	}


if __name__ == "__main__":
	with open('events/lance.status.json', 'r', encoding='utf-8') as f:
		print(handler(json.load(f)))

