import re
from langchain_ollama import ChatOllama
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool

# 1. SETUP BDD
# ON RETIRE 'include_tables'. 
# On ajoute 'view_support=True' pour qu'il ne soit pas aveugle, 
# mais on ne force pas la vérification stricte qui faisait planter le script.
db = SQLDatabase.from_uri(
    "postgresql://admin:password123@localhost:5433/carbon_data",
    view_support=True  # Suggère à LangChain d'accepter les vues
)

# 2. SETUP LLM (Qwen 2.5)
llm_sql = ChatOllama(model="qwen2.5", temperature=0, num_ctx=8192)

def clean_sql(text):
    """Nettoie le markdown du SQL généré par Qwen"""
    pattern = r"```(?:sql)?(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match: return match.group(1).strip()
    return text.strip()

def format_db_output(db_result):
    if not db_result: return "AUCUNE_DONNEE"
    # Nettoyage cosmétique (garder virgules et parenthèses pour les tuples)
    clean = str(db_result).replace("[", "").replace("]", "").replace("{", "").replace("}", "")
    clean = clean.replace("Decimal", "")
    return clean.strip()

@tool
def sql_tool(question: str) -> str:
    """
    Interroge la base de données via SQL.
    """
    
    # 3. PROMPT AVEC SCHÉMA MANUEL (C'est ça qui sauve la mise)
    # L'agent n'a pas besoin de l'introspection de LangChain puisqu'on lui donne le menu ici.
    ddl_schema = """
    TABLE (VUE) : vue_carbone_complete
    ----------------------------------
    - annee (integer)
    - nomFiliale (text)       : Ex: 'Siège Paris', 'Usine Lyon'
    - nomActivite (text)      : Ex: 'Consommation Électrique', 'Chauffage Gaz'
    - nomScope (text)         : 'Scope 1', 'Scope 2'
    - conso_quantite (numeric): Valeur brute
    - unite (text)            : 'kWh' ou 'Litres'
    - total_co2_kg (numeric)  : Émissions de CO2
    """

    template = f"""Tu es un expert PostgreSQL.
    
    CONTEXTE :
    Tu dois interroger la vue suivante :
    {ddl_schema}

    RÈGLES :
    1. Utilise UNIQUEMENT la table/vue 'vue_carbone_complete'.
    2. Renvoie seulement le code SQL brut (pas de markdown).
    3. Si on demande un total global, n'oublie pas SUM().
    
    Question : {{q}}"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm_sql | StrOutputParser() | clean_sql
    
    try:
        print(f"   [SQL] Génération : '{question}'")
        query = chain.invoke({"q": question})
        print(f"   [SQL] Query : {query}") 
        
        # Exécution : db.run s'en fiche que ce soit une vue ou une table, il envoie au serveur
        res = db.run(query)
        
        if not res:
            return "AUCUNE_DONNEE_TROUVEE"
            
        clean_res = format_db_output(res)
        print(f"   [SQL] Résultat : {clean_res}")
        
        return f"### RESULTAT_SQL : {clean_res} ###"
        
    except Exception as e:
        print(f"   [SQL] ERREUR : {e}")
        return f"Erreur technique SQL : {e}"