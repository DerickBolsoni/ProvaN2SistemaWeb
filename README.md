# Leilão Online de Cavalos de Raça

Sistema de leilão online especializado em cavalos de raça pura. Permite que compradores façam lances em tempo real, com processamento assíncrono de lances, validação automática de valores e notificações em tempo real sobre lances vencedores.

## 📋 Descritivo da Ideia

O sistema simula um leilão online de cavalos de raça, onde:

1. **Compradores fazem lances**: Enviam propostas de compra com valor, dados do comprador e identificação do cavalo/leilão
2. **Lances são enfileirados**: Todos os lances recebidos são colocados em uma fila (SQS simulada) para processamento assíncrono
3. **Processamento em lote**: Uma Lambda processa **TODOS os lances da fila** usando um loop `for`, validando qual é o maior lance e atualizando o leilão
4. **Atualização do leilão**: O sistema mantém registro do lance atual mais alto, comprador vencedor e histórico
5. **Notificações**: Quando um novo lance vencedor é identificado, o sistema envia notificações (SNS simulado)

### Funcionalidades Principais

- ✅ Recebimento de lances via API (Lambda `recebe_lance`)
- ✅ Enfileiramento de lances em fila SQS (simulada com JSON)
- ✅ Processamento de **TODOS os lances da fila** com loop `for` (não apenas um)
- ✅ Validação automática: apenas lances maiores que o atual são aceitos
- ✅ Armazenamento de estado do leilão em DynamoDB (simulado)
- ✅ Notificações de novos lances vencedores
- ✅ Logs completos de todas as operações

## 🏗️ Arquitetura

A arquitetura conceitual ilustrada em `architecture/ARQUITETURA.png` segue o fluxo:

```
Cliente → API Gateway → Lambda (Recebe Lance) → SQS (Fila de Lances)
                                                      ↓
                                            Lambda (Processar Lances)
                                                      ↓
                                    DynamoDB ← SNS ← CloudWatch
```

### Componentes

1. **API Gateway**: Recebe requisições HTTP dos compradores
2. **Lambda `recebe_lance`**: Recebe um lance e adiciona na fila SQS
3. **SQS (Fila de Lances)**: Armazena lances pendentes de processamento
4. **Lambda `processar_lances`**: Processa **TODOS os lances da fila** usando um `for`, atualiza o leilão e envia notificações
5. **DynamoDB**: Armazena estado dos leilões (lance atual, comprador vencedor, etc)
6. **SNS**: Envia notificações sobre novos lances vencedores
7. **CloudWatch**: Registra logs de todas as operações

Este repositório reproduz esse fluxo de forma local, com arquivos JSON simulando SQS/SNS/DynamoDB/Logs, e `scripts/simular.py` orquestrando as etapas.

## 🔧 Requisitos

- Python 3.10+ (sem dependências externas)
- Windows PowerShell ou terminal equivalente

## 📁 Estrutura do Projeto

```
.
├── functions/
│   ├── recebe_lance.py          # Lambda 1: Recebe lance e adiciona na fila
│   └── processar_lances.py     # Lambda 2: Processa TODOS os lances da fila
├── scripts/
│   ├── simular.py               # Script para executar o fluxo completo
│   └── lib/
│       └── json_store.py        # Utilitários para manipular JSON
├── data/
│   ├── filas/
│   │   └── filaLancesRecebidos.json    # Fila SQS simulada
│   ├── dynamodb/
│   │   └── bancoLeiloes.json           # Banco DynamoDB simulado
│   ├── notificacoes/
│   │   └── filaNotificacoes.json       # Fila SNS simulada
│   └── logs/
│       └── TabelaLogs.json              # Logs CloudWatch simulados
├── events/
│   ├── lance.recebido.json      # Evento de exemplo: lance recebido
│   └── lance.status.json        # Evento de exemplo: processar lances
└── architecture/
    └── ARQUITETURA.png          # Diagrama da arquitetura
```

## 🚀 Como Usar

### Executar o Fluxo Completo

No PowerShell, entre na pasta do projeto e execute:

```bash
python scripts/simular.py reset   # limpa filas, notificações e logs
python scripts/simular.py         # roda o fluxo completo: recebe lance -> processa lances
```

Saída esperada (exemplo):

```json
{
  "r1": {
    "ok": true,
    "lanceId": "lance-001",
    "leilaoId": "leilao-cavalo-arabe-001"
  },
  "r2": {
    "ok": true,
    "processados": 1,
    "lances": [
      {
        "lanceId": "lance-001",
        "leilaoId": "leilao-cavalo-arabe-001",
        "valor": 150000.0,
        "processado": true
      }
    ]
  }
}
```

### Executar Etapas Separadamente

```bash
python scripts/simular.py reset
python scripts/simular.py recebe      # recebe um lance (usa events/lance.recebido.json)
python scripts/simular.py processar  # processa TODOS os lances da fila
```

### Exemplo: Múltiplos Lances

Para testar com múltiplos lances, você pode modificar o evento ou criar vários:

```bash
python scripts/simular.py reset
python scripts/simular.py recebe    # Lance 1: R$ 150.000
# (edite events/lance.recebido.json para mudar o valor)
python scripts/simular.py recebe    # Lance 2: R$ 180.000
python scripts/simular.py recebe    # Lance 3: R$ 120.000 (será rejeitado)
python scripts/simular.py processar # Processa TODOS os 3 lances de uma vez
```

## 🔄 O que Acontece no Processamento

A Lambda `processar_lances` executa as seguintes etapas:

1. **Lê a fila completa**: Carrega todos os lances pendentes de `data/filas/filaLancesRecebidos.json`
2. **Processa com loop `for`**: Itera sobre **TODOS os lances** (não apenas um)
3. **Valida cada lance**: Verifica se tem todos os campos obrigatórios
4. **Compara valores**: Se o lance for maior que o atual, atualiza o leilão
5. **Atualiza DynamoDB**: Salva/atualiza o estado do leilão em `data/dynamodb/bancoLeiloes.json`
6. **Envia notificações**: Para lances vencedores, publica em `data/notificacoes/filaNotificacoes.json`
7. **Registra logs**: Todas as operações são logadas em `data/logs/TabelaLogs.json`
8. **Limpa a fila**: Após processar todos, esvazia a fila

### Diferencial: Processamento em Lote

Diferente de sistemas que processam um item por vez, este sistema processa **TODOS os lances da fila** em uma única execução usando um loop `for`. Isso é mais eficiente e permite processar múltiplos lances simultaneamente.

## 📊 Dados Gerados

Após executar o sistema, os seguintes arquivos são atualizados:

- `data/filas/filaLancesRecebidos.json`: Fila de lances a processar (equivalente ao SQS da arquitetura)
- `data/dynamodb/bancoLeiloes.json`: Estado dos leilões (lance atual, comprador vencedor, etc)
- `data/notificacoes/filaNotificacoes.json`: Notificações de novos lances vencedores
- `data/logs/TabelaLogs.json`: Logs completos do fluxo

## ✅ Validação

- ✅ `reset`: Limpa todas as filas e dados
- ✅ `fluxo completo`: Recebe lance → Processa lances
- ✅ `recebe` → `processar`: Funciona corretamente
- ✅ **Processamento em lote**: Processa TODOS os lances da fila (não apenas um)

## 📝 Estrutura de Dados

### Lance Recebido

```json
{
  "lanceId": "lance-001",
  "leilaoId": "leilao-cavalo-arabe-001",
  "cavaloId": "cavalo-arabe-puro-001",
  "compradorId": "comprador-joao-silva",
  "valor": 150000.00,
  "comprador": {
    "nome": "João Silva",
    "cpf": "123.456.789-00",
    "email": "joao.silva@email.com"
  }
}
```

### Estado do Leilão (DynamoDB)

```json
{
  "leilaoId": "leilao-cavalo-arabe-001",
  "cavaloId": "cavalo-arabe-puro-001",
  "lanceAtual": 150000.00,
  "compradorAtual": "comprador-joao-silva",
  "lanceId": "lance-001",
  "criadoEm": "2025-01-15T10:30:00",
  "atualizadoEm": "2025-01-15T10:30:00"
}
```

## 🎯 Requisitos Atendidos

- ✅ **Pelo menos duas Lambdas**: `recebe_lance.py` e `processar_lances.py`
- ✅ **Uma fila**: `filaLancesRecebidos.json` (SQS simulada)
- ✅ **Fila que carrega**: A Lambda `processar_lances` processa **TODOS os itens da fila** usando um loop `for` (não apenas um item)
- ✅ **Descritivo da ideia**: Documentado neste README
- ✅ **Arquitetura**: Diagrama em `architecture/ARQUITETURA.png`
- ✅ **Avaliação**: Sistema funcional e testável

## 🔍 Observações Técnicas

- O sistema usa arquivos JSON para simular serviços AWS (SQS, SNS, DynamoDB, CloudWatch)
- A fila é processada completamente a cada execução da Lambda `processar_lances`
- Lances menores que o atual são rejeitados e apenas logados
- O sistema mantém histórico completo de todas as operações em logs

---

**Trabalho acadêmico** — Sistema de leilão online de cavalos de raça com processamento assíncrono de lances, usando filas e arquivos JSON para simular integrações AWS.
