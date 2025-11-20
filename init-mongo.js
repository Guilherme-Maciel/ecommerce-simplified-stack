// --- 4. Projeção ProductView (Catálogo de Produtos) ---
print("Criando e populando a coleção 'ProductView'...");
db.createCollection("Product");
db.Product.insertMany([
  {
    "_id": UUID(),
    "ProductName": "Notebook X1",
    "Category": "Eletronicos",
    "StockQuantity": 50,
    "Price": 1500.00
  },
  {
    "_id": UUID(),
    "ProductName": "Mouse Logi",
    "Category": "Eletronicos",
    "StockQuantity": 200,
    "Price": 50.00
  },
  {
    "_id": UUID(),
    "ProductName": "Teclado Mecanico",
    "Category": "Eletronicos",
    "StockQuantity": 150,
    "Price": 250.00
  },
  {
    "_id": UUID(),
    "ProductName": "Livro Código Limpo",
    "Category": "Livros",
    "StockQuantity": 500,
    "Price": 85.00
  }
]);

// --- 5. Projeção CustomerView (Dados dos Clientes) ---
// (Esta coleção é o que o 'CustomerDashboardView' poderia ser
//  se fosse mantido separado, ou o que o 'OrderProjector' consultaria)
print("Criando e populando a coleção 'CustomerView'...");
db.createCollection("Customer");
db.CustomerView.insertMany([
  {
    _id: UUID(),
    CustomerName: "Maria Souza",
    Email: "maria.souza@email.com",
    MemberSince: new Date("2024-01-15T10:00:00Z"),
    Address: {
      Street: "Rua Antiga, 50",
      City: "Recife",
      State: "PE",
      ZipCode: "50000-001"
    }
  },
  {
    _id: UUID(),
    CustomerName: "João Silva",
    Email: "joao.silva@email.com",
    MemberSince: new Date("2024-03-22T10:00:00Z"),
    Address: {
      Street: "Av. Nova, 100",
      City: "São Paulo",
      State: "SP",
      ZipCode: "01000-001"
    }
  },
  {
    _id: UUID(),
    CustomerName: "Ana Pereira",
    Email: "ana.pereira@email.com",
    MemberSince: new Date("2025-05-10T11:00:00Z"),
    Address: {
      Street: "Praça Central, 77",
      City: "Belo Horizonte",
      State: "MG",
      ZipCode: "30000-001"
    }
  }
]);

