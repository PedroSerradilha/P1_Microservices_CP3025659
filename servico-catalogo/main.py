from fastapi import FastAPI, HTTPException #essencial para retornar erros limpos como a falta de um item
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

def inicializar_banco():
    conn = sqlite3.connect('catalogo.db')
    cursor = conn.cursor()
    # Cria a tabela de produtos se ela ainda não existir [cite: 350-353]
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Chama a função ao iniciar o script
inicializar_banco()

# Função auxiliar para conectar apenas ao banco DESTE serviço [cite: 187, 279]
def conectar_banco():
    conn = sqlite3.connect('catalogo.db')
    conn.row_factory = sqlite3.Row # Permite acessar colunas pelo nome
    return conn

class Produto(BaseModel):
    nome: str
    preco: float

# Endpoint para listar todos [cite: 351]
@app.get("/products")
def listar_produtos():
    conn = conectar_banco()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM produtos")
    produtos = cursor.fetchall()
    conn.close()
    return {"produtos": [dict(p) for p in produtos]}

# Endpoint para o Serviço de Pedidos consultar [cite: 352, 404]
@app.get("/products/{id}")
def obter_produto(id: int):
    conn = conectar_banco()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))
    produto = cursor.fetchone()
    conn.close()
    
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado") [cite: 494]
        
    return dict(produto)

# Endpoint para cadastrar (necessário para a demonstração) [cite: 353, 486]
@app.post("/products")
def cadastrar_produto(produto: Produto):
    conn = conectar_banco()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO produtos (nome, preco) VALUES (?, ?)", (produto.nome, produto.preco))
    conn.commit()
    novo_id = cursor.lastrowid
    conn.close()
    return {"id": novo_id, **produto.dict()}