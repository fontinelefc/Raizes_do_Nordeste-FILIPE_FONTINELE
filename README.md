API-Raízes do Nordeste

API REST da rede de restaurantes Raízes do Nordeste, desenvolvido como parte do
Projeto Multidisciplinar do curso de Análise e Desenvolvimento de Sistemas (Uninter),
trilha Back-end.

A API atende os cinco canais de venda (app, totem, balcão, pick-up e web), o cardápio e o
estoque de cada unidade, o pagamento por um gateway externo (simulado) com webhook
idempotente, o programa de fidelidade com consentimento conforme a LGPD e a trilha de
auditoria das operações sensíveis.

## Repositório

https://github.com/fontinelefc/Raizes_do_Nordeste-FILIPE_FONTINELE

Pré-requisitos

- Python 3 (desenvolvido com o Python 3.13 e testado também no 3.14)
- MySQL Server 8.0 ou superior
- Git

sudo dnf install python3 git mysql-server
sudo systemctl enable --now mysqld


Criar o ambiente Python


python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

Criar o banco

Antes, abra sql/02_usuario_app.sql e use a senha "H16f10@12".
Rodar os três scripts nesta ordem, como usuário root do MySQL:

mysql -u root -p < sql/01_esquema.sql
mysql -u root -p < sql/02_usuario_app.sql
mysql -u root -p < sql/03_dados_exemplo.sql


Configurar as variáveis de ambiente

cp .env.example .env

Edite o .env: coloque em DB_SENHA a mesma senha e gere valores
aleatórios para os segredos.

Rodar os testes


pytest -v

Resultado esperado de `pytest -q`: **384 passed**, sendo 170 testes de contrato
(`tests/test_contrato_openapi.py`), 80 unitários (`tests/test_e15_unit_*.py`) e 134 de
integração (os demais arquivos de `tests/`). Os testes de contrato e os unitários rodam
sem o MySQL:

pytest -q tests/test_contrato_openapi.py tests/test_e15_unit_*.py

Os de integração usam o banco com a carga de exemplo do `sql/03_dados_exemplo.sql`.
Se o banco já tiver dados de outra execução (por exemplo, da coleção Postman),
recarregue os três scripts antes.


Subir a API


uvicorn app.main:app --reload


- Documentação interativa (Swagger): http://localhost:8000/docs
- Contrato gerado pela aplicação: http://localhost:8000/openapi.json
- Prefixo de todas as rotas: `/api/v1`

## Testes com o Postman

### Arquivos

- `postman/raizes-nordeste.postman_collection.json`: a coleção, com 95 requisições
  (49 positivas e 46 negativas) em 11 pastas, de "00 Saúde" a "10 Gateway simulado".
- `postman/raizes-nordeste.postman_environment.json`: o ambiente "Raízes do Nordeste — local".

### Seed (carga do banco)

Antes de rodar, recarregue o banco com os três scripts de `sql/`, como root:

mysql -u root -p < sql/01_esquema.sql
mysql -u root -p < sql/02_usuario_app.sql
mysql -u root -p < sql/03_dados_exemplo.sql

A recarga é necessária porque a coleção grava pedidos, pagamentos e consentimentos de
verdade, e o usuário da aplicação (`raizes_app`) não tem permissão para apagar registros.
Depois de rodar a coleção, recarregue de novo para devolver o banco ao estado inicial.
Os testes do pytest também dependem desse estado.

### API no ar

Deixe `GATEWAY_SIMULADO=true` no `.env` e suba a API:

uvicorn app.main:app

Rode a coleção entre 06:00 e 22:00 (horário de Recife). Fora desse horário, as unidades
da carga estão fechadas e a criação de pedidos responde UNIDADE_FECHADA (RN05).

### Ambiente

1. Importe os dois arquivos no Postman (Import).
2. No ambiente "Raízes do Nordeste — local", preencha `webhook_segredo` e
   `gateway_chave_api` na coluna Current value, com os mesmos valores de
   `WEBHOOK_SEGREDO` e `GATEWAY_CHAVE_API` do `.env`.
3. Selecione o ambiente no canto superior direito do Postman.

O `base_url` já vem como `http://localhost:8000/api/v1`.

### Token

Não é preciso copiar token. As requisições de login da pasta "01 Acesso" salvam os
tokens nas variáveis da coleção, e as demais pastas os usam. O mesmo vale para os ids
de pedido e de transação criados durante a execução. Por isso a ordem importa.

### Ordem sugerida

Rode a coleção inteira no Runner, na ordem das pastas (00 → 10), com uma iteração:

- **00 Saúde**: a API e a conexão com o banco estão no ar.
- **01 Acesso**: login de funcionários e clientes, cadastro de cliente e rejeição de token ausente ou adulterado.
- **02 Unidades e catálogo**: cadastro e alteração de unidades e produtos pela MATRIZ, cardápio por unidade e faixa de preço.
- **03 Estoque**: consulta do estoque pelo gerente, restrita à própria unidade.
- **04 Pedidos**: criação de pedidos em cada canal (APP, PICKUP, BALCAO, TOTEM e WEB), consulta, painel da unidade com filtros por status e por canal, e as regras de estoque, cardápio e unidade.
- **05 Pagamentos**: pagamento online pelo gateway simulado, pagamento no balcão e idempotência da solicitação.
- **06 Webhook**: webhook assinado do gateway, repetição do mesmo evento e assinatura inválida.
- **07 Status do pedido**: avanço do pedido pela cozinha e pelo atendente (EM_PREPARO → PRONTO → ENTREGUE) e transições proibidas.
- **08 Cancelamento**: cancelamento com justificativa pelo dono e pelo gerente, com estorno do pagamento no balcão.
- **09 Fidelidade e LGPD**: dados do cliente, extrato de pontos, consentimento (inclusive do menor de 18) e revogação.
- **10 Gateway simulado**: idempotência da cobrança e erros do próprio gateway simulado.

As requisições cujo nome começa com `[neg]` são os casos de erro esperados. Elas
conferem o código HTTP e o `erro.codigo` da resposta, então passam quando a API recusa
o pedido do jeito certo.

### Resultado esperado

Todas as 95 requisições com os testes aprovados e 0 falhas no Runner.

## Documentação da API

- Swagger (documentação interativa): http://localhost:8000/docs
- OpenAPI gerado pela aplicação: http://localhost:8000/openapi.json
- Contrato escrito (design-first): `docs/api/openapi.yaml`, com a cópia em JSON em
  `docs/api/openapi.json`. O teste `tests/test_contrato_openapi.py` confere que o
  OpenAPI gerado bate com esse contrato.

Autor

FILIPE FONTINELE · RU 4440979 · Análise e Desenvolvimento de Sistemas · Uninter
