import re
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool

# ==============================================================================
# 1. CONFIGURATION
# ==============================================================================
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

# ==============================================================================
# 2. NETTOYAGE & SÉCURITÉ
# ==============================================================================
def clean_sql(text):
    """Nettoie le texte pour ne garder QUE la requête SQL SELECT."""
    # 1. On cherche le bloc markdown sql
    pattern = r"```sql(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match: 
        sql = match.group(1).strip()
    # 2. Sinon, on cherche le premier SELECT
    elif "SELECT" in text.upper():
        sql = text[text.upper().find("SELECT"):].strip()
    else:
        sql = text.strip()
    
    # 3. On coupe tout ce qui dépasse après le point-virgule
    sql = sql.split(";")[0]
    
    # 4. On retire les commentaires éventuels
    sql = re.sub(r"--.*", "", sql)
    
    return sql.strip()

def validate_readonly(sql):
    """Bloque les tentatives de création de vue (Architecte syndrome)."""
    forbidden = ["CREATE", "DROP", "INSERT", "UPDATE", "DELETE", "ALTER", "GRANT", "VIEW"]
    upper_sql = sql.upper()
    
    # Doit commencer par SELECT (ou WITH pour les CTE)
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        # On renvoie une erreur explicite pour que le LLM comprenne
        raise ValueError("ACTION INTERDITE : Tu essaies de modifier la base. Utilise seulement SELECT.")
        
    for word in forbidden:
        if word in upper_sql:
            raise ValueError(f"ACTION INTERDITE : Mot clé '{word}' détecté. Tu ne dois PAS créer de tables ou de vues.")
            
    return sql

def format_db_output(db_result):
    if not db_result: return "AUCUNE_DONNEE"
    # Nettoyage standard
    clean = str(db_result).replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(",", "")
    clean = clean.replace("Decimal", "").replace("'", "")
    return clean.strip()

# ==============================================================================
# 3. L'OUTIL CORRIGÉ
# ==============================================================================
@tool
def sql_tool(question: str) -> str:
    """Interroge la base de données."""
    try:
        current_schema = db.get_table_info()
    except: return "Erreur Schema"

    # --- PROMPT "ANTI-ARCHITECTE" ---
    template = """Tu es un expert SQL qui LIT des données. Tu n'es PAS administrateur.

    CONTEXTE (Schéma réel de la base) :
    {schema}

    🚨 RÈGLES DE SURVIE :
    1. **NOM DE LA TABLE** : Regarde le schéma ci-dessus. 
       - Si tu vois 'vue_carbone_complete', UTILISE-LA !
       - N'invente jamais 'emissions', 'vue_emissions' ou 'data'.
       - N'essaie JAMAIS de créer une vue (CREATE VIEW). La vue existe déjà.
       - Ne fais JAMAIS de jointures (JOIN). Tout est déjà dans 'vue_carbone_complete'.

    2. **COLONNES** :
       - Le CO2 s'appelle : 'total_co2_kg' (C'est écrit dans le schéma).
       - L'année s'appelle : 'annee'.
    
    3. **RÈGLES** :
        - Tu NE DOIS JAMAIS faire de modification (INSERT, UPDATE, DELETE, CREATE, DROP, ALTER).
        - Si on demande le CO2, fais la somme de 'total_co2_kg'.
        - Renvoie juste le SQL pur (pas de markdown).
    
    Question: {q}
    SQL Query:"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm_sql | StrOutputParser() | clean_sql
    
    try:
        print(f"   [SQL] Analyse : {question}")
        query = chain.invoke({"q": question, "schema": current_schema})
        
        # Validation Sécurité
        try:
            query = validate_readonly(query)
        except ValueError as ve:
            print(f"   [SQL] ⛔ STOP : {ve}")
            return f"Erreur : {ve}. Recommence en utilisant la table 'vue_carbone_complete'."

        print(f"   [SQL] Query : {query}")
        
        res = db.run(query)
        return f"### DONNEE_TROUVEE : {format_db_output(str(res))} ###"
        
    except Exception as e:
        return f"Erreur SQL : {e}"