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

# --- CONFIGURAÇÃO DO BANCO DE DADOS (ISOLAMENTO ABSOLUTO) ---
# Seguindo a regra de ouro: cada serviço cuida apenas do seu banco [cite: 35, 187, 415]
def inicializar_banco():
    conn = sqlite3.connect('usuarios.db')
    cursor = conn.cursor()
    # Tabela simples para gestão de identidade do cliente [cite: 66, 194]
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        )
    ''')
    conn.commit()
    conn.close()

# Inicializa o banco assim que o serviço sobe na porta 8002 [cite: 40, 286]
inicializar_banco()

# --- MODELOS DE DADOS (CONTRATOS REST) ---
class Usuario(BaseModel):
    nome: str
    email: str

# --- ENDPOINTS (OPERAÇÕES DO SERVIÇO) ---

# POST /users: Cadastrar um novo usuário [cite: 64, 197, 360]
# Necessário para o "Cenário 1" da demonstração prática 
@app.post("/users")
def cadastrar_usuario(usuario: Usuario):
    try:
        conn = sqlite3.connect('usuarios.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (nome, email) VALUES (?, ?)", (usuario.nome, usuario.email))
        conn.commit()
        novo_id = cursor.lastrowid
        conn.close()
        return {"id": novo_id, "mensagem": "Usuário cadastrado com sucesso!"}
    except sqlite3.IntegrityError:
        # Erro caso o e-mail já esteja cadastrado
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")

# GET /users/{id}: Buscar usuário por ID [cite: 65, 197, 361]
# O Serviço de Pedidos chamará este endpoint para validar o cliente [cite: 82, 370]
@app.get("/users/{id}")
def buscar_usuario(id: int):
    conn = sqlite3.connect('usuarios.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE id = ?", (id,))
    usuario = cursor.fetchone()
    conn.close()
    
    if not usuario:
        # Retorno adequado de erro via API se o usuário não existir [cite: 152, 494]
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    
    return {"id": usuario[0], "nome": usuario[1], "email": usuario[2]}

# --- NOVO ENDPOINT PARA LISTAR TODOS (PARA TESTE NO NAVEGADOR) ---
@app.get("/users")
def listar_todos_usuarios():
    conn = sqlite3.connect('usuarios.db')
    # Essa linha abaixo ajuda a transformar a linha do banco em um dicionário
    conn.row_factory = sqlite3.Row 
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()
    conn.close()
    
    # Retorna uma lista de dicionários para o navegador entender
    return {"usuarios": [dict(u) for u in usuarios]}