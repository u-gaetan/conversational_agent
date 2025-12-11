import re
import ast
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool

# 1. CONFIG
DB_URI = "postgresql+psycopg2://agent_ia:agent_secret@localhost:5433/carbon_data"
try:
    db = SQLDatabase.from_uri(DB_URI)
    print(f"✅ BDD Connectée")
except Exception as e:
    print(f"❌ Erreur BDD : {e}")

llm_sql = ChatOpenAI(
    base_url="http://localhost:8080/v1",
    api_key="sk-no-key-required",
    model="Qwen2.5-7B-Instruct",
    temperature=0
)

# 2. FONCTIONS
def clean_sql(text):
    pattern = r"```sql(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match: sql = match.group(1).strip()
    elif "SELECT" in text.upper(): sql = text[text.upper().find("SELECT"):].strip()
    else: sql = text.strip()
    return sql.split(";")[0].strip()

def validate_readonly(sql):
    forbidden = ["CREATE", "DROP", "INSERT", "UPDATE", "DELETE", "ALTER", "GRANT", "VIEW"]
    upper_sql = sql.upper()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        raise ValueError("ACTION INTERDITE : Utilise seulement SELECT.")
    for word in forbidden:
        if word in upper_sql: raise ValueError(f"ACTION INTERDITE : '{word}'")
    return sql

def format_db_output(db_result):
    if not db_result: return "AUCUNE_DONNEE"
    try:
        data = ast.literal_eval(str(db_result))
        if isinstance(data, list) and len(data) > 0:
            formatted_items = []
            for row in data:
                # Si on a (Nom, Valeur), on formate "Nom: Valeur"
                if len(row) > 1: formatted_items.append(f"{row[0]}: {row[1]}")
                else: formatted_items.append(str(row[0]))
            return ", ".join(formatted_items)
    except: pass
    clean = str(db_result).replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(",", " ")
    return clean.replace("Decimal", "").replace("'", "").strip()

# 3. OUTIL
@tool
def sql_tool(question: str) -> str:
    """
    Outil puissant qui transforme une question en langage naturel en requête SQL et l'exécute.
    
    IMPORTANT POUR L'AGENT :
    1. N'écris JAMAIS de code SQL toi-même dans l'argument 'question'.
    2. Envoie la question brute en français (ex: "Donne-moi le CO2 de Lyon et Paris").
    3. Laisse l'outil gérer la structure de la base de données.
    """
    try: current_schema = db.get_table_info()
    except: return "Erreur Schema"

    # --- PROMPT FEW-SHOT (LA CLÉ DU SUCCÈS) ---
    template = """Tu es un expert SQL.
    
    SCHÉMA :
    {schema}

    RÈGLES DE SURVIE :
    1. Utilise 'vue_carbone_complete'. Pas de JOIN.
    2. CO2 = 'total_co2_kg'.

    EXEMPLES À IMITER (Antisèche) :
    
    Q: "Total CO2 en 2023 ?"
    SQL: SELECT SUM(total_co2_kg) FROM vue_carbone_complete WHERE annee = 2023

    Q: "Différence entre 2022 et 2023 ?" (Comparaison Temporelle -> GROUP BY annee)
    SQL: SELECT annee, SUM(total_co2_kg) FROM vue_carbone_complete WHERE annee IN (2022, 2023) GROUP BY annee

    Q: "Différence entre Lyon et Paris ?" (Comparaison Lieu -> GROUP BY nomFiliale)
    SQL: SELECT nomFiliale, SUM(total_co2_kg) FROM vue_carbone_complete WHERE nomFiliale IN ('Usine Lyon', 'Siège Paris') GROUP BY nomFiliale

    TA TÂCHE :
    Question: {q}
    SQL Query:"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm_sql | StrOutputParser() | clean_sql
    
    try:
        print(f"   [SQL] Analyse : {question}")
        query = chain.invoke({"q": question, "schema": current_schema})
        try: query = validate_readonly(query)
        except ValueError as ve: return f"Erreur : {ve}"

        print(f"   [SQL] Query : {query}")
        
        res = db.run(query)
        clean_res = format_db_output(str(res))
        
        print(f"   [SQL] Output : {clean_res}")
        return f"### DONNEE_TROUVEE : {clean_res} ###"
        
    except Exception as e:
        return f"Erreur SQL : {e}"