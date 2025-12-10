import re
from langchain_ollama import ChatOllama
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import tool

# Setup BDD
db = SQLDatabase.from_uri("postgresql://admin:password123@localhost:5433/carbon_data")
llm_sql = ChatOllama(model="llama3.1", temperature=0, num_ctx=4096)

def clean_sql(text):
    pattern = r"```sql(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match: return match.group(1).strip()
    if "SELECT" in text.upper(): return text[text.upper().find("SELECT"):].replace("```", "").strip()
    return text.strip()

def format_db_output(db_result):
    if not db_result: return "AUCUNE_DONNEE"
    # Nettoyage agressif pour virer les artefacts Python
    clean = db_result.replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(",", "")
    clean = clean.replace("'", "").replace("Decimal", "") # On vire le mot Decimal
    return clean.strip()
@tool
def sql_tool(question: str) -> str:
    """
    Interroge la base de données.
    Entrée : Question précise (ex: "Quelle est la conso max en 2023 ?").
    """
    template = """Tu es un expert SQL. Vue: 'vue_carbone_complete'.
    COLONNES : annee, nomFiliale, nomActivite, conso_quantite, total_co2_kg.
    Renvoie juste le SQL.
    Question: {q}"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm_sql | StrOutputParser() | clean_sql
    
    try:
        print(f"   [SQL] Génération : {question}")
        query = chain.invoke({"q": question})
        res = db.run(query)
        clean_res = format_db_output(str(res))
        
        # --- ICI LE SECRET : ON TAG LA RÉPONSE ---
        final_output = f"### DONNEE_TROUVEE : {clean_res} ###"
        print(f"   [SQL] Retour : {final_output}")
        return final_output
        
    except Exception as e:
        return f"Erreur SQL : {e}"