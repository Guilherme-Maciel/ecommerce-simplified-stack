#!/usr/bin/env python3
import pymongo
from pymongo import MongoClient
from faker import Faker
import uuid
import random
import time
from datetime import datetime, timedelta
from decimal import Decimal
from bson.decimal128 import Decimal128

# --- 1. CONFIGURAÇÃO ---
# (Baseado no seu docker-compose.yml mais recente)
MONGO_CONFIG = {
    "uri": "mongodb://root:root@localhost:27017/Ecommerce?authSource=admin",
    "db_name": "Ecommerce"
}

# --- 2. FUNÇÕES DE POPULAÇÃO ---

def drop_collections(db):
    """Limpa as coleções antigas para um teste limpo."""
    print("Limpando coleções antigas...")
    db["OrderSummary"].drop()
    db["CustomerDash"].drop()
    db["DashboardStats"].drop()
    db["Product"].drop()
    db["Customer"].drop()
    print("Coleções limpas.")

def populate_views(db, fake, num_orders, num_customers, num_products):
    """Gera e insere dados mockados para todas as projeções."""
    
    print(f"Gerando {num_customers} clientes mockados...")
    customers_to_insert = []
    for _ in range(num_customers):
        cust_id = uuid.uuid4()
        customers_to_insert.append({
            "_id": cust_id, # O ID do cliente
            "CustomerId": cust_id,
            "CustomerName": fake.name(),
            "Email": fake.email()
        })
    # Insere clientes e os guarda para referência
    db["Customer"].insert_many(customers_to_insert)
    print(f"{len(customers_to_insert)} clientes inseridos.")

    print(f"Gerando {num_products} produtos mockados...")
    products_to_insert = []
    categories = ["Eletronicos", "Livros", "Vestuario", "Casa"]
    for _ in range(num_products):
        prod_id = uuid.uuid4()
        products_to_insert.append({
            "_id": prod_id, # O ID do produto
            "ProductName": f"{fake.word().capitalize()} {fake.word().capitalize()}",
            "Category": random.choice(categories),
            "Price": Decimal128(f"{random.uniform(10.0, 2000.0):.2f}")
        })
    # Insere produtos e os guarda para referência
    db["Product"].insert_many(products_to_insert)
    print(f"{len(products_to_insert)} produtos inseridos.")

    
    print(f"Gerando {num_orders} projeções de 'OrderSummary'...")
    orders_to_insert = []
    # Dicionários para rastrear dados para os dashboards
    customer_stats = {} # { customer_id: {"TotalOrders": 0, "LifetimeValue": 0.0, "RecentOrders": []} }
    sales_stats = {}    # { "YYYY-MM-DD": {"TotalRevenue": 0.0, "PaidOrders": 0, "PendingOrders": 0} }

    start_date = datetime.now()

    for _ in range(num_orders):
        order_id = uuid.uuid4()
        customer = random.choice(customers_to_insert)
        customer_id = customer["_id"]
        order_date = start_date - timedelta(days=random.randint(0, 365), hours=random.randint(0, 23))
        
        # Simula a lista de itens
        items = []
        total_amount = Decimal("0.0")
        for _ in range(random.randint(1, 5)):
            product = random.choice(products_to_insert)
            quantity = random.randint(1, 3)
            price = product["Price"].to_decimal()
            item_total = price * quantity
            items.append({
                "ProductId": product["_id"],
                "ProductName": product["ProductName"],
                "Quantity": quantity,
                "Price": Decimal128(price)
            })
            total_amount += item_total
        
        # Simula a linha do tempo de status
        status_list = []
        status_list.append({"Status": "Pending", "Timestamp": order_date})
        
        status = "Pending"
        if random.random() > 0.3: # 70% chance de ser pago
            status = "Paid"
            paid_date = order_date + timedelta(minutes=random.randint(5, 60))
            status_list.append({"Status": "Paid", "Timestamp": paid_date})
        
        # Constrói o documento de projeção de Pedido
        order_doc = {
            "OrderId": order_id,
            "Customer": {
                "_id": customer_id,
                "CustomerName": customer["CustomerName"]
            },
            "Status": status_list,
            "Items": items,
            "TotalAmount": Decimal128(total_amount),
            "OrderDate": order_date
        }
        orders_to_insert.append(order_doc)
        
        # --- Atualiza os stats para os outros dashboards ---
        
        # 1. Stats de Vendas (SalesDashboardView)
        day_key = order_date.strftime("%Y_%m_%d")
        if day_key not in sales_stats:
            sales_stats[day_key] = {"TotalRevenue": Decimal("0.0"), "PaidOrders": 0, "PendingOrders": 0}
        
        if status == "Paid":
            sales_stats[day_key]["PaidOrders"] += 1
            sales_stats[day_key]["TotalRevenue"] += total_amount
        else:
            sales_stats[day_key]["PendingOrders"] += 1

        # 2. Stats do Cliente (CustomerDashboardView)
        if customer_id not in customer_stats:
            customer_stats[customer_id] = {"TotalOrders": 0, "LifetimeValue": Decimal("0.0"), "RecentOrders": []}

        customer_stats[customer_id]["TotalOrders"] += 1
        if status == "Paid":
            customer_stats[customer_id]["LifetimeValue"] += total_amount
        
        # Adiciona na lista de recentes (apenas os 5 últimos)
        customer_stats[customer_id]["RecentOrders"].append({
            "OrderId": order_id,
            "Timestamp": order_date,
            "Total": Decimal128(total_amount),
            "Status": status
        })
        # Ordena e corta a lista
        customer_stats[customer_id]["RecentOrders"].sort(key=lambda x: x["Timestamp"], reverse=True)
        customer_stats[customer_id]["RecentOrders"] = customer_stats[customer_id]["RecentOrders"][:5]

    # --- Inserção em Massa ---
    print(f"Inserindo {len(orders_to_insert)} documentos 'OrderSummaryView'...")
    db["OrderSummary"].insert_many(orders_to_insert)

    print(f"Gerando e inserindo {len(sales_stats)} documentos 'SalesDashboardView'...")
    sales_dash_to_insert = []
    for day_key, stats in sales_stats.items():
        sales_dash_to_insert.append({
            "_id": f"dashboard_stats_{day_key}",
            "PaidOrders": stats["PaidOrders"],
            "PendingOrders": stats["PendingOrders"],
            "TotalRevenue": Decimal128(stats["TotalRevenue"])
        })
    db["DashboardStats"].insert_many(sales_dash_to_insert)

    print(f"Gerando e inserindo {len(customer_stats)} documentos 'CustomerDashboardView'...")
    customer_dash_to_insert = []
    for cust_id, stats in customer_stats.items():
        customer = next(c for c in customers_to_insert if c["_id"] == cust_id)
        customer_dash_to_insert.append({
            "_id": cust_id,
            "CustomerName": customer["CustomerName"],
            "TotalOrders": stats["TotalOrders"],
            "LifetimeValue": Decimal128(stats["LifetimeValue"]),
            "RecentOrders": stats["RecentOrders"]
        })
    db["CustomerDash"].insert_many(customer_dash_to_insert)


# --- 5. FUNÇÃO PRINCIPAL (MAIN) ---
def main():
    try:
        num_orders = int(input("Quantos PEDIDOS mockados você quer gerar para as projeções? (ex: 100000): "))
        num_customers = int(input(f"Quantos CLIENTES? (sugestão: {max(10, num_orders // 100)}): "))
        num_products = int(input(f"Quantos PRODUTOS? (sugestão: 100): "))
    except ValueError:
        print("Número inválido.")
        return

    try:
        print(f"Conectando ao MongoDB em {MONGO_CONFIG['uri']}...")
        client = MongoClient(MONGO_CONFIG["uri"],uuidRepresentation='standard')
        db = client[MONGO_CONFIG["db_name"]]
        
        # Testa a conexão
        client.admin.command('ping') 
        print("Conectado! Iniciando a geração de dados...")
        
        fake = Faker('pt_BR') # Gera dados em português
        start_time = time.time()
        
        drop_collections(db)
        populate_views(db, fake, num_orders, num_customers, num_products)
        
        end_time = time.time()
        
        print("\n" + "="*50)
        print("SUCESSO!")
        print(f"Banco '{MONGO_CONFIG['db_name']}' populado com:")
        print(f"- {num_customers} Clientes (CustomerView)")
        print(f"- {num_products} Produtos (ProductView)")
        print(f"- {num_orders} Pedidos (OrderSummaryView)")
        print(f"- {len(db.list_collection_names(filter={'name': 'CustomerDashboardView'}))} Dashboards de Cliente")
        print(f"- {len(db.list_collection_names(filter={'name': 'SalesDashboardView'}))} Dashboards Diários")
        print(f"\nTempo total: {end_time - start_time:.2f} segundos.")
        print("="*50)

        # ... (depois de inserir 'customer_dash_to_insert') ...

        print("Gerando arquivos CSV para o JMeter...")
        
        # 1. Salva os IDs dos clientes
        with open("jmeter_customer_ids_mongo.csv", "w") as f:
            f.write("CUSTOMER_ID\n") # Escreve o cabeçalho
            for cust_id in customer_stats.keys():
                f.write(f"{cust_id}\n")
                
        # 2. Salva os IDs dos dashboards diários
        with open("jmeter_daily_dash_ids_mongo.csv", "w") as f:
            f.write("DASH_ID\n") # Escreve o cabeçalho
            for day_key in sales_stats.keys():
                f.write(f"{day_key}\n")

        print("Arquivos CSV para JMeter gerados com sucesso.")

    except pymongo.errors.ServerSelectionTimeoutError as e:
        print("\nERRO: Não foi possível conectar ao MongoDB.")
        print("Verifique se o seu contêiner 'mongodb' está rodando")
        print(f"e se a porta 27017 está exposta.")
        print(f"Detalhe do erro: {e}")
    except Exception as e:
        print(f"Um erro inesperado ocorreu: {e}")
    finally:
        if 'client' in locals():
            client.close()

if __name__ == "__main__":
    main()