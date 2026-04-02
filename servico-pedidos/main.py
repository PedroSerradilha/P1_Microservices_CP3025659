from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import httpx  # Biblioteca para fazer chamadas HTTP entre os serviços
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Permite que qualquer origem (sua página HTML) acesse a API
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURAÇÃO DO BANCO DE DADOS ---
def inicializar_banco():
    conn = sqlite3.connect('pedidos.db')
    cursor = conn.cursor()
    # Tabela para armazenar o histórico de compras [cite: 160, 168]
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            produto_id INTEGER,
            quantidade INTEGER,
            valor_total REAL,
            status TEXT
        )
    ''')
    conn.commit()
    conn.close()

inicializar_banco()

# --- MODELOS DE DADOS (CONTRATOS) ---
class ItemPedido(BaseModel):
    produto_id: int
    quantidade: int

class NovoPedido(BaseModel):
    usuario_id: int
    item: ItemPedido

# --- LÓGICA DE ORQUESTRAÇÃO (O CORAÇÃO DO PROJETO) ---

@app.post("/orders")
async def criar_pedido(pedido: NovoPedido):
    # 1. Validar se o Usuário existe (Chama porta 8002) [cite: 123, 157]
    async with httpx.AsyncClient() as client:
        resp_usuario = await client.get(f"http://127.0.0.1:8002/users/{pedido.usuario_id}")
        if resp_usuario.status_code != 200:
            raise HTTPException(status_code=404, detail="Usuário não encontrado para iniciar pedido.")

        # 2. Buscar preço no Catálogo (Chama porta 8001) [cite: 124, 158]
        resp_catalogo = await client.get(f"http://127.0.0.1:8001/products/{pedido.item.produto_id}")
        if resp_catalogo.status_code != 200:
            raise HTTPException(status_code=404, detail="Produto não existe no catálogo.")
        
        dados_produto = resp_catalogo.json()
        preco_unitario = dados_produto['preco']
        valor_total = preco_unitario * pedido.item.quantidade

        # 3. Verificar disponibilidade no Estoque (Chama porta 8003)
        resp_estoque = await client.get(f"http://127.0.0.1:8003/inventory/{pedido.item.produto_id}")
        if resp_estoque.status_code != 200:
            raise HTTPException(status_code=404, detail="Produto não localizado no estoque.")

        dados_estoque = resp_estoque.json()

        # REGRA DE NEGÓCIO: Validar se a quantidade solicitada existe 
        if dados_estoque['quantidade'] < pedido.item.quantidade:
            # Retorna o erro 400 com a mensagem exata que você pediu
            raise HTTPException(
                status_code=400, 
                detail=f"Não possui a quantidade desejada no estoque. Disponível: {dados_estoque['quantidade']}"
            )
        
        if dados_estoque['quantidade'] < pedido.item.quantidade:
            # CENÁRIO DE FALHA CONTROLADA: Estoque insuficiente [cite: 133, 245-248]
            raise HTTPException(status_code=400, detail="Estoque insuficiente para este produto.")

        # 4. Registrar pedido como 'CRIADO' no banco local [cite: 126, 160]
        conn = sqlite3.connect('pedidos.db')
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO pedidos (usuario_id, produto_id, quantidade, valor_total, status) VALUES (?, ?, ?, ?, ?)",
            (pedido.usuario_id, pedido.item.produto_id, pedido.item.quantidade, valor_total, "CRIADO")
        )
        pedido_id = cursor.lastrowid
        conn.commit()

        # 5. Solicitar Pagamento (Chama porta 8004) [cite: 127, 161]
        resp_pagamento = await client.post("http://127.0.0.1:8004/payments", json={"valor": valor_total})
        resultado_pagamento = resp_pagamento.json()['status'] # APROVADO ou RECUSADO [cite: 139, 163]

        # 6. Atualizar status final e dar baixa no estoque se aprovado [cite: 128, 164-165]
        if resultado_pagamento == "APROVADO":
            # Dá baixa no estoque via PUT [cite: 132]
            await client.put(f"http://127.0.0.1:8003/inventory/{pedido.item.produto_id}", 
                             json={"quantidade": pedido.item.quantidade})
            status_final = "PAGO"
        else:
            status_final = "CANCELADO"

        cursor.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status_final, pedido_id))
        conn.commit()
        conn.close()

        return {
            "pedido_id": pedido_id,
            "status": status_final,
            "total": valor_total,
            "mensagem": "Fluxo de orquestração finalizado com sucesso!"
        }
    
    # --- NOVO ENDPOINT: LISTAR TODOS OS PEDIDOS ---
@app.get("/orders")
def listar_pedidos():
    conn = sqlite3.connect('pedidos.db')
    conn.row_factory = sqlite3.Row 
    cursor = conn.cursor()
    # Busca todos os registros para conferência da nota
    cursor.execute("SELECT * FROM pedidos")
    pedidos = cursor.fetchall()
    conn.close()
    return {"pedidos": [dict(p) for p in pedidos]}

# --- NOVO ENDPOINT: CONSULTAR PEDIDO ESPECÍFICO ---
@app.get("/orders/{id}")
def obter_pedido_por_id(id: int):
    conn = sqlite3.connect('pedidos.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pedidos WHERE id = ?", (id,))
    pedido = cursor.fetchone()
    conn.close()
    
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return dict(pedido)