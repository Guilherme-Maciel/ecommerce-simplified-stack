#!/usr/bin/env python3
import psycopg2
from psycopg2.extras import execute_batch, register_uuid
import uuid
import random
from datetime import datetime, timedelta
import time

# --- 1. CONFIGURAÇÃO ---
# Altere para corresponder à porta do seu 'postgresdb_traditional'
DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "dbname": "pedido_events",
    "user": "postgres",
    "password": "postgres"
}

# --- 2. DEFINIÇÃO DO SCHEMA (DDL) ---
# Limpa e recria as tabelas para um teste limpo
TABLE_SCHEMA = """
DROP TABLE IF EXISTS OrderItems CASCADE;
DROP TABLE IF EXISTS Orders CASCADE;
DROP TABLE IF EXISTS Products CASCADE;
DROP TABLE IF EXISTS Customers CASCADE;
DROP TABLE IF EXISTS Addresses CASCADE;

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE Customers (
    CustomerId uuid PRIMARY KEY,
    CustomerName TEXT NOT NULL,
    Email TEXT NOT NULL
);

CREATE TABLE Products (
    ProductId uuid PRIMARY KEY,
    ProductName TEXT NOT NULL,
    Category TEXT NOT NULL,
    Price NUMERIC(10, 2) NOT NULL
);

CREATE TABLE Addresses (
    AddressId uuid PRIMARY KEY,
    Street TEXT NOT NULL,
    City TEXT NOT NULL,
    State TEXT NOT NULL
);

CREATE TABLE Orders (
    OrderId uuid PRIMARY KEY,
    CustomerId uuid NOT NULL REFERENCES Customers(CustomerId),
    ShippingAddressId uuid NOT NULL REFERENCES Addresses(AddressId),
    OrderDate TIMESTAMP WITH TIME ZONE NOT NULL,
    Status TEXT NOT NULL,
    TotalAmount NUMERIC(10, 2) NOT NULL
);

CREATE TABLE OrderItems (
    OrderItemId uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    OrderId uuid NOT NULL REFERENCES Orders(OrderId) ON DELETE CASCADE,
    ProductId uuid NOT NULL REFERENCES Products(ProductId),
    Quantity INT NOT NULL,
    UnitPrice NUMERIC(10, 2) NOT NULL
);

CREATE INDEX idx_orders_customer_id ON Orders(CustomerId);
CREATE INDEX idx_orders_orderdate ON Orders(OrderDate);
CREATE INDEX idx_orderitems_order_id ON OrderItems(OrderId);
CREATE INDEX idx_orderitems_product_id ON OrderItems(ProductId);
"""

# --- 3. DADOS BASE (Para os JOINs) ---
# (UUIDs tirados dos seus exemplos para consistência)
CUSTOMERS = [
    ('16524317-fb33-490a-96e3-8df8bd6da06f', 'Maria Souza', 'maria.souza@email.com'),
    ('aacad048-da8d-41e1-9499-f4361aad641a', 'Joao Silva', 'joao.silva@email.com'),
    ('55b1a62c-8f83-4318-8aff-f1659815180f', 'Ana Pereira', 'ana.pereira@email.com')
]

PRODUCTS = [
    ('f96e4d8a-7d7f-48a7-98af-7b091e5395d0', 'Notebook X1', 'Eletronicos', 1500.00),
    ('48cd9afc-99a1-45cb-9747-059954e7797f', 'Mouse Logi', 'Eletronicos', 50.00),
    ('94cb6108-5bb5-4f26-a4d3-85f05aa7bad6', 'Teclado Mecanico', 'Eletronicos', 250.00),
    ('6eafb7fd-cc94-4da9-9eba-78ec3ffc5c5c', 'Livro Código Limpo', 'Livros', 85.00),
    ('20714d53-4585-420c-85aa-c7eff5517702', 'Monitor Ultrawide', 'Eletronicos', 1800.00)
]

ADDRESSES = [
    ('e11a1b18-0a6d-4d7a-8f7d-6e8f1b2c4d5e', 'Rua Fictícia, 123', 'São Paulo', 'SP')
]

# --- 4. FUNÇÃO DE GERAÇÃO EM MASSA ---
def populate_database(conn, num_orders_to_create):
    """Gera e insere dados em massa."""
    
    with conn.cursor() as cursor:
        print("Criando tabelas...")
        cursor.execute(TABLE_SCHEMA)
        
        print("Inserindo dados base (Clientes, Produtos, Endereços)...")
        execute_batch(cursor, "INSERT INTO Customers (CustomerId, CustomerName, Email) VALUES (%s, %s, %s)", CUSTOMERS)
        execute_batch(cursor, "INSERT INTO Products (ProductId, ProductName, Category, Price) VALUES (%s, %s, %s, %s)", PRODUCTS)
        execute_batch(cursor, "INSERT INTO Addresses (AddressId, Street, City, State) VALUES (%s, %s, %s, %s)", ADDRESSES)
        
        print(f"Gerando {num_orders_to_create} pedidos em memória...")
        
        orders_to_insert = []
        items_to_insert = []
        
        start_date = datetime.now()
        
        # Pega os IDs para usar na geração aleatória
        customer_ids = [c[0] for c in CUSTOMERS]
        product_list = [(p[0], p[3]) for p in PRODUCTS] # (ProductId, Price)
        address_id = ADDRESSES[0][0] # Usar o mesmo endereço para todos
        order_statuses = ['Pending', 'Paid', 'Shipped', 'Delivered']

        for i in range(num_orders_to_create):
            order_id = uuid.uuid4()
            customer_id = random.choice(customer_ids)
            order_date = start_date - timedelta(days=random.randint(0, 365), hours=random.randint(0, 23))
            status = random.choice(order_statuses)
            
            total_amount = 0
            num_items = random.randint(1, 5) # Cada pedido terá de 1 a 5 itens
            
            for _ in range(num_items):
                product_id, unit_price = random.choice(product_list)
                quantity = random.randint(1, 3)
                
                items_to_insert.append((
                    order_id,
                    product_id,
                    quantity,
                    unit_price
                ))
                total_amount += (unit_price * quantity)
            
            orders_to_insert.append((
                order_id,
                customer_id,
                address_id,
                order_date,
                status,
                total_amount
            ))

        print(f"Gerados {len(orders_to_insert)} pedidos e {len(items_to_insert)} itens.")
        
        print("Inserindo pedidos em massa no banco...")
        execute_batch(cursor, 
            "INSERT INTO Orders (OrderId, CustomerId, ShippingAddressId, OrderDate, Status, TotalAmount) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            orders_to_insert
        )
        
        print("Inserindo itens de pedidos em massa no banco...")
        execute_batch(cursor, 
            "INSERT INTO OrderItems (OrderId, ProductId, Quantity, UnitPrice) "
            "VALUES (%s, %s, %s, %s)",
            items_to_insert
        )
        
        conn.commit()


# --- 5. FUNÇÃO PRINCIPAL (MAIN) ---
def main():
    try:
        num_orders = int(input("Quantos pedidos você quer gerar para o banco tradicional? (ex: 100000): "))
    except ValueError:
        print("Número inválido.")
        return

    try:
        print(f"Conectando ao PostgreSQL em {DB_CONFIG['host']}:{DB_CONFIG['port']}...")
        with psycopg2.connect(**DB_CONFIG) as conn:
            print("Conectado! Iniciando a geração de dados...")
            register_uuid()
            start_time = time.time()
            populate_database(conn, num_orders)
            end_time = time.time()
            
            print("\n" + "="*50)
            print("SUCESSO!")
            print(f"Banco '{DB_CONFIG['dbname']}' populado com {num_orders} pedidos.")
            print(f"Tempo total: {end_time - start_time:.2f} segundos.")
            print("="*50)

    except psycopg2.OperationalError as e:
        print("\nERRO: Não foi possível conectar ao banco de dados.")
        print("Verifique se o seu contêiner 'postgresdb_traditional' está rodando")
        print(f"e se a porta {DB_CONFIG['port']} está correta no docker-compose.yml.")
        print(f"Detalhe do erro: {e}")
    except Exception as e:
        print(f"Um erro inesperado ocorreu: {e}")

if __name__ == "__main__":
    main()