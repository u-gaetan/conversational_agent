import re
#from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool

# Setup BDD
db = SQLDatabase.from_uri("postgresql://agent_ia:agent_secret@localhost:5433/carbon_data")
#llm_sql = ChatOllama(model="llama3.1", temperature=0, num_ctx=4096)
llm_sql = ChatOpenAI(
    base_url="http://localhost:8080/v1",  # Llama-server ajoute /v1
    api_key="sk-no-key-required",         # Clé factice obligatoire
    model="Qwen2.5-7B-Instruct",          # Nom indicatif (le serveur utilise celui chargé)
    temperature=0,
    max_tokens=4096                       # Remplaçant de num_ctx pour la sortie
)

def clean_sql(text):
    pattern = r"```sql(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match: return match.group(1).strip()
    if "SELECT" in text.upper(): return text[text.upper().find("SELECT"):].replace("```", "").strip()
    return text.strip()

def format_db_output(db_result):
    if not db_result: return "AUCUNE_DONNEE"
    # On convertit en string simple, mais on garde les séparateurs si besoin
    # Si c'est une liste de tuples [(Decimal('100.5'),)], on veut juste "100.5"
    import ast
    try:
        # Tente d'interpréter la structure python renvoyée par SQLDatabase
        res_list = ast.literal_eval(db_result)
        if isinstance(res_list, list) and len(res_list) > 0:
            # On prend le premier élément du premier tuple pour simplifier (si c'est ton cas d'usage)
            val = res_list[0][0] 
            return str(val)
    except:
        pass
        
    # Fallback sur ton nettoyage manuel, mais attention aux virgules
    clean = str(db_result).replace("Decimal", "").replace("'", "").strip("[](),")
    return clean


@tool
def sql_tool(question: str) -> str:
    """Interroge la base de données."""
    
    # 2. PROMPT OPTIMISÉ POUR TA VUE
    template = """Tu es un expert SQL.
    Tu as accès à une seule vue optimisée : 'vue_carbone_complete'.
    
    SCHEMA DE LA VUE :
    - annee (int) : Ex: 2022, 2023
    - nomFiliale (text) : Ex: 'Siège Paris', 'Usine Lyon'
    - nomActivite (text) : Ex: 'Consommation Électrique', 'Chauffage Gaz'
    - conso_quantite (decimal) : La consommation brute
    - unite (text) : 'kWh' ou 'Litres'
    - facteur_emission (decimal) : Le poids en CO2 par unité
    - total_co2_kg (decimal) : La quantité finale de CO2 (C'est souvent ce qu'on cherche)

    RÈGLES :
    1. Ne fais JAMAIS de jointures (JOIN). Tout est déjà dans 'vue_carbone_complete'.
    2. Si on demande le CO2, fais la somme de 'total_co2_kg'.
    3. Renvoie juste le SQL pur (pas de markdown).
    
    Question: {q}
    SQL Query:"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm_sql | StrOutputParser() | clean_sql
    
    try:
        print(f"   [SQL] Génération : {question}")
        query = chain.invoke({"q": question})
        print(f"   [SQL] Query : {query}") # Debug
        
        res = db.run(query)
        clean_res = format_db_output(str(res))
        
        return f"### DONNEE_TROUVEE : {clean_res} ###"
        
    except Exception as e:
        return f"Erreur SQL : {e}"