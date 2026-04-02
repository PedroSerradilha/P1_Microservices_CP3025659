from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3
import random
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- MODELO DE ENTRADA ---
class Pagamento(BaseModel):
    valor: float

# --- BANCO DE DADOS (Diferencial de Organização) ---
def inicializar_banco():
    conn = sqlite3.connect('pagamento.db')
    cursor = conn.cursor()
    # Guarda o valor, o status gerado e a data
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pagamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            valor REAL,
            status TEXT,
            data TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

inicializar_banco()

# --- ENDPOINT EXIGIDO PELO PROFESSOR ---
@app.post("/payments")
def processar_pagamento(pagamento: Pagamento):
    # Simulação: 80% de chance de aprovação
    status = "APROVADO" if random.random() < 0.8 else "RECUSADO"
    
    # SALVANDO NO BANCO LOCAL (Persistência do Microsserviço)
    conn = sqlite3.connect('pagamento.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO pagamentos (valor, status) VALUES (?, ?)", (pagamento.valor, status))
    conn.commit()
    conn.close()
    
    # Retorno exatamente como o documento pede
    return {
        "status": status,
        "valor_processado": pagamento.valor
    }

# --- EXTRA: Para seu Dashboard ver os pagamentos ---
@app.get("/payments")
def listar_pagamentos():
    conn = sqlite3.connect('pagamento.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pagamentos ORDER BY id DESC") # Mostra os mais novos primeiro
    historico = cursor.fetchall()
    conn.close()
    return {"pagamentos": [dict(p) for p in historico]}