import requests
import schedule
import time
import logging
import os
import sqlite3
from bs4 import BeautifulSoup
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


URL = "http://www.nfe.fazenda.gov.br/portal/disponibilidade.aspx?versao=0.00&tipoConteudo=P2c98tUpxrI="
ARQUIVO_DB = "historico_nfe.db"  
ARQUIVO_LOG = "nfe_monitor.log"
INTERVALO_MINUTOS = 10  

logging.basicConfig(
    filename=ARQUIVO_LOG,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    encoding="utf-8"
)
logging.getLogger().addHandler(logging.StreamHandler())


def setup_database():
    """
    Cria a tabela no banco de dados SQLite, se ela não existir.
    Isso atende ao requisito de "Armazenamento de Dados".
    """
    try:
        conn = sqlite3.connect(ARQUIVO_DB)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS status_nfe (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                autorizador TEXT NOT NULL,
                status_autorizacao INTEGER,
                status_servico INTEGER
            )
        """)
        conn.commit()
        conn.close()
        logging.info(f"Banco de dados '{ARQUIVO_DB}' verificado com sucesso.")
    except Exception as e:
        logging.error(f"Erro ao inicializar o banco de dados: {e}")

def traduzir_status_imagem(img_tag):
    """
    Converte a tag <img> de status em um valor numérico:
    2 = verde, 1 = amarelo, 0 = vermelho, -1 = desconhecido.
    """
    if not img_tag:
        return -1

    
    atributos = " ".join([
        img_tag.get(attr, "").lower() for attr in ["src", "alt", "title"]
    ])

    if "verde" in atributos or "green" in atributos:
        return 2
    elif "amarela" in atributos or "yellow" in atributos:
        return 1
    elif "vermelha" in atributos or "red" in atributos:
        return 0
    else:
        return -1

def salvar_em_sqlite(dados):
    """
    Salva os dados coletados no banco de dados SQLite.
    """
    try:
        conn = sqlite3.connect(ARQUIVO_DB)
        cursor = conn.cursor()
        
        cursor.executemany("""
            INSERT INTO status_nfe (timestamp, autorizador, status_autorizacao, status_servico)
            VALUES (?, ?, ?, ?)
        """, dados)
        
        conn.commit()
        conn.close()
        logging.info(f"{len(dados)} registros salvos no banco de dados.")
    except Exception as e:
        logging.error(f"Erro ao salvar no SQLite: {e}")


def obter_html():
    """
    Obtém o HTML da página da NFE, com política de retentativas.
    Atende ao requisito de usar "session"[cite: 108].
    """
    try:
        session = requests.Session()
        
        retry_strategy = Retry(
            total=3, 
            backoff_factor=1, 
            status_forcelist=[500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        response = session.get(URL, headers=headers, timeout=20)
        response.raise_for_status() 
        
        logging.info("Conexão bem-sucedida com o portal da NFE.")
        return response.content
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Erro de conexão HTTP após retentativas: {e}")
        return None

def extrair_dados(html):
    """
    Faz o parsing da página e extrai os dados da tabela de disponibilidade.
    Usa índices fixos (0, 1, 4) pois o HTML da tabela tem cabeçalho
    complexo, tornando a detecção dinâmica de colunas frágil.
    """
    try:
        soup = BeautifulSoup(html, "html.parser")
        tabela = soup.find("table", id="ctl00_ContentPlaceHolder1_gdvDisponibilidade2")

        if not tabela:
            logging.error("Tabela de disponibilidade não encontrada.")
            return []

        IDX_AUTORIZADOR = 0
        IDX_AUTORIZACAO4 = 1  
        IDX_SERVICO4 = 4      
        
        dados = []
        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for linha in tabela.find_all("tr")[1:]:  
            celulas = linha.find_all("td")
            
            if len(celulas) > IDX_SERVICO4:
                autorizador = celulas[IDX_AUTORIZADOR].get_text(strip=True)
                img_autorizacao = celulas[IDX_AUTORIZACAO4].find("img")
                img_servico = celulas[IDX_SERVICO4].find("img")

                status_autorizacao = traduzir_status_imagem(img_autorizacao)
                status_servico = traduzir_status_imagem(img_servico)

                dados.append([data_hora, autorizador, status_autorizacao, status_servico])

        logging.info(f"{len(dados)} linhas extraídas da tabela.")
        return dados

    except Exception as e:
        logging.error(f"Erro ao extrair dados da tabela: {e}")
        return []

def gerar_alarmes(dados):
    """
    Exibe e registra alarmes quando um serviço não está verde[cite: 123, 124].
    """
    for registro in dados:
        timestamp, autorizador, s1, s2 = registro
        if s1 in [0, 1]: 
            msg = f"ALARME: {autorizador} - Autorização4 em status {s1}"
            logging.warning(msg)
        if s2 in [0, 1]:
            msg = f"ALARME: {autorizador} - Status Serviço4 em status {s2}"
            logging.warning(msg)

def coletar_dados():
    """
    Executa uma coleta completa: conecta, extrai, salva e gera alarmes.
    """
    logging.info("Iniciando nova coleta de dados NFE.")
    html = obter_html()
    if not html:
        logging.error("Coleta cancelada. Não foi possível obter o HTML.")
        return

    dados = extrair_dados(html)
    if not dados:
        logging.warning("Nenhum dado coletado na execução atual.")
        return

    salvar_em_sqlite(dados)
    gerar_alarmes(dados)
    logging.info("Coleta finalizada com sucesso.")


if __name__ == "__main__":
    logging.info("==================================================")
    logging.info("=== Monitor de Disponibilidade NFE - Iniciado ===")
    logging.info("==================================================")
    
    setup_database()
    
    coletar_dados()

    logging.info(f"Agendando coleta a cada {INTERVALO_MINUTOS} minutos.")
    schedule.every(INTERVALO_MINUTOS).minutes.do(coletar_dados)

    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Execução interrompida pelo usuário.")
    except Exception as e:
        logging.error(f"Erro fatal no loop principal: {e}")
