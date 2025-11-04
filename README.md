# 🧾 NFE Monitor

**Monitoramento automático da disponibilidade da Nota Fiscal Eletrônica (NFE) da Fazenda Nacional.**

Projeto desenvolvido como desafio técnico para a vaga de **Estágio em NOC – Pinpoint**.  
O objetivo foi criar um programa capaz de consultar periodicamente o portal da NFE, registrar o status dos serviços e armazenar os resultados em um banco de dados **SQLite**, garantindo histórico e fácil consulta posterior.

---

## 🚀 Funcionalidades

- Consulta automática e periódica ao portal da NFE;  
- Extração de dados com **BeautifulSoup** (web scraping);  
- Armazenamento dos resultados em **SQLite**;  
- Registro de data, hora e status de cada serviço;  
- Estrutura modular e fácil de expandir.

---

## 🛠️ Tecnologias Utilizadas

- **Python 3**  
- **Requests** – para acessar o portal da NFE  
- **BeautifulSoup (bs4)** – para extrair informações da página  
- **Schedule** – para agendar execuções automáticas  
- **SQLite3** – para persistência e histórico dos dados  
- **Datetime / OS** – para manipulação de datas e caminhos

---

## ⚙️ Como Executar o Projeto

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/luisatoscano/nfe-monitor.git
   cd nfe-monitor
