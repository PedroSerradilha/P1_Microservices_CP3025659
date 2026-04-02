# E-commerce Microservices Dashboard - P1

Este projeto consiste em uma plataforma de e-commerce baseada em **Arquitetura de Microsserviços**, desenvolvida para a disciplina de Desenvolvimento Web 3. O sistema utiliza o **FastAPI** para o back-end e uma interface web como dashboard de monitoramento em tempo real.

## 1. Pré-requisitos para funcionamento

Certifique-se de ter o **Python 3.8+** instalado. Para instalar as dependências necessárias em todos os serviços, execute o comando abaixo no seu terminal:
* **FastAPI**: Framework para criação das APIs.
* **Uvicorn**: Servidor ASGI para rodar os serviços.
* **HTTPX**: Biblioteca para comunicação assíncrona entre microsserviços.
* **SQLite3**: Banco de dados relacional leve (nativo do Python).

### Comando de Instalação:
```bash
pip install fastapi uvicorn httpx sqlite3 
```

## 2. Arquitetura e Detalhamento dos Serviços
O sistema foi desenhado seguindo o padrão de Microservices, onde cada componente possui sua própria lógica de negócio e persistência de dados isolada.

- Gerenciador de Pedidos (Order Service) - Porta 8000
    - Papel: Atua como o coordenador central do sistema
    - Lógica: Recebe a intenção de compra e realiza chamadas síncronas aos serviços de Usuário (para validar o cliente), Catálogo (para obter o preço real), Estoque (para verificar disponibilidade) e Pagamento (para processar o financeiro).
    - Persistência: Registra o histórico de pedidos no banco pedidos.db, marcando o status como PAGO ou CANCELADO após a orquestração.

- Catálogo (Product Service) - Porta 8001
    - Papel: Inventário de referência de produtos.
    - Lógica: Fornece os detalhes técnicos e preços oficiais para o Maestro. É a "fonte da verdade" sobre o que está à venda.
    - Persistência: Armazena nomes e preços no banco catalogo.db.

- Usuários (User Service) - Porta 8002
    - Papel: Gestão de identidade de clientes.
    - Lógica: Valida se o ID do usuário que está tentando comprar existe e está ativo.
    - Persistência: Guarda dados cadastrais (nome/e-mail) no banco usuarios.db.

-   Estoque (Inventory Service) - Porta 8003
    - Papel: Guardião das quantidades físicas.
    - Lógica: Implementa a regra de negócio de incremento (reposição) e decremento (baixa na venda). Bloqueia a venda caso a quantidade solicitada seja superior ao saldo atual.
    - Persistência: Gerencia o saldo de itens no banco estoque.db.

-   Pagamento (Payment Service) - Porta 8004
    - Papel: Gateway de processamento financeiro.
    - Lógica: Simula uma transação externa com taxa de aprovação de 80%. Retorna o status de sucesso ou falha para que o Maestro decida o destino do pedido.
    - Persistência: Mantém um log de auditoria de todas as transações (aprovadas ou não) no banco pagamento.db.

## 3. Como Inicializar o Projeto
Para o funcionamento correto, é necessário abrir 5 terminais (um para cada pasta de serviço) e executar os comandos abaixo:

- Terminal 1 (Pedidos): uvicorn main:app --port 8000 --reload
- Terminal 2 (Catálogo): uvicorn main:app --port 8001 --reload
- Terminal 3 (Usuários): uvicorn main:app --port 8002 --reload
- Terminal 4 (Estoque): uvicorn main:app --port 8003 --reload
- Terminal 5 (Pagamento): uvicorn main:app --port 8004 --reload

## 4. Interface de Monitoramento
Foi desenvolvida uma Interface Web (Dashboard) para facilitar a visualização do ecossistema sem a necessidade de ferramentas externas (como Postman/Thunder Client).
- Arquivo: index.html (Localizado na pasta interface-gestao).
- Como usar: Basta abrir o arquivo index.html em qualquer navegador ou utilize a extensão (https://marketplace.visualstudio.com/items?itemName=ms-vscode.live-server) no VSCode.

Funcionalidades inclusas:
- Setup Rápido: Botão para popular os bancos com dados iniciais de teste.
- Inserção Manual: Formulário para cadastrar novos usuários e produtos dinamicamente a escolha do usuário.
- Fluxo Completo: Simulação de compra com baixa automática de estoque e atualização de status.
- Logs em Tempo Real: Painel lateral que exibe os retornos JSON de cada serviço.

## 5. Observações de Implementação
- Isolamento: Cada serviço possui sua própria conexão com o banco de dados, garantindo que um serviço não acesse diretamente o .db do outro.
- CORS: Todos os serviços estão com o middleware de CORS habilitado para permitir o consumo pela interface web local.
- Lógica de Estoque: O sistema valida a disponibilidade antes de processar o pagamento e realiza a baixa apenas em caso de sucesso na transação.

## 6. Evidências de Funcionamento
As coleções de requisições para teste via Thunder Client ou Postman encontram-se no arquivo "requisicoes.json" localizado na raiz deste projeto.


Autor: Pedro Serradilha# P1_Microservices_CP3025659
