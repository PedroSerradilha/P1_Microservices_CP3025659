from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Permite que qualquer origem (sua página HTML) acesse a API
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. CONFIGURAÇÃO DO BANCO DE DADOS (ISOLAMENTO ABSOLUTO) ---
# Função para garantir que o banco estoque.db e a tabela existam ao iniciar
def inicializar_banco():
    conn = sqlite3.connect('estoque.db')
    cursor = conn.cursor()
    # A tabela guarda apenas o ID do produto e a quantidade disponível [cite: 168-169]
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS estoque (
            produto_id INTEGER PRIMARY KEY,
            quantidade INTEGER NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Inicializa o banco assim que o serviço rodar na porta 8003
inicializar_banco()

# --- 2. MODELOS DE DADOS (CONTRATOS DA API) ---
# Modelo para o JSON de entrada no cadastro (Thunder Client)
class CadastroEstoque(BaseModel):
    produto_id: int
    quantidade: int

# Modelo para a atualização feita pelo Serviço de Pedidos (Baixa de estoque)
class AtualizacaoEstoque(BaseModel):
    quantidade: int

# --- 3. ENDPOINTS (OPERAÇÕES DE ESTOQUE) ---

# POST /inventory: Cadastra ou abastece o saldo inicial
# Use este no Thunder Client (Aba Body -> JSON) para o Produto 1
@app.post("/inventory")
def adicionar_estoque(dados: CadastroEstoque):
    conn = sqlite3.connect('estoque.db')
    cursor = conn.cursor()
    
    # 1. Tenta buscar a quantidade que já existe
    cursor.execute("SELECT quantidade FROM estoque WHERE produto_id = ?", (dados.produto_id,))
    resultado = cursor.fetchone()
    
    if resultado:
        # 2. Se o produto já existe, SOMA a quantidade nova à antiga
        quantidade_antiga = resultado[0]
        nova_quantidade = quantidade_antiga + dados.quantidade
        cursor.execute("UPDATE estoque SET quantidade = ? WHERE produto_id = ?", 
                       (nova_quantidade, dados.produto_id))
        mensagem = f"Estoque atualizado! Tinha {quantidade_antiga}, agora tem {nova_quantidade}."
    else:
        # 3. Se o produto não existe, cria o primeiro registro
        cursor.execute("INSERT INTO estoque (produto_id, quantidade) VALUES (?, ?)", 
                       (dados.produto_id, dados.quantidade))
        mensagem = f"Novo produto inserido no estoque com {dados.quantidade} unidades."
    
    conn.commit()
    conn.close()
    return {"mensagem": mensagem}

# GET /inventory/{produto_id}: Consultar saldo disponível
# O Serviço de Pedidos chamará este endpoint ANTES de criar o pedido [cite: 125, 159]
@app.get("/inventory/{produto_id}")
def consultar_estoque(produto_id: int):
    conn = sqlite3.connect('estoque.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM estoque WHERE produto_id = ?", (produto_id,))
    item = cursor.fetchone()
    conn.close()
    
    if not item:
        # Erro 404 se o produto não foi "abastecido" antes [cite: 248]
        raise HTTPException(status_code=404, detail="Produto não encontrado no estoque")
    
    return {"produto_id": item[0], "quantidade": item[1]}

# PUT /inventory/{produto_id}: Dar baixa no estoque (Pós-pagamento)
# O Serviço de Pedidos chamará este endpoint se o pagamento for APROVADO [cite: 132, 165]
@app.put("/inventory/{produto_id}")
def baixar_estoque(produto_id: int, dados: AtualizacaoEstoque):
    conn = sqlite3.connect('estoque.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT quantidade FROM estoque WHERE produto_id = ?", (produto_id,))
    resultado = cursor.fetchone()
    
    if not resultado:
        conn.close()
        raise HTTPException(status_code=404, detail="Produto não localizado")
    
    quantidade_atual = resultado[0]
    
    # REGRA CRÍTICA: Não permitir pedidos com quantidade superior ao estoque [cite: 133]
    if quantidade_atual < dados.quantidade:
        conn.close()
        raise HTTPException(status_code=400, detail="Estoque insuficiente para concluir a baixa")
        
    nova_quantidade = quantidade_atual - dados.quantidade
    cursor.execute("UPDATE estoque SET quantidade = ? WHERE produto_id = ?", (nova_quantidade, produto_id))
    conn.commit()
    conn.close()
    return {"mensagem": "Baixa realizada", "saldo_restante": nova_quantidade}

# Listar todo o estoque de uma vez --> exclusivamente para o dash
@app.get("/inventory")
def listar_todo_estoque():
    conn = sqlite3.connect('estoque.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM estoque")
    itens = cursor.fetchall()
    conn.close()
    # Retorna uma lista de dicionários
    return {"estoque": [dict(i) for i in itens]}