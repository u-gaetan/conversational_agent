from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

# On reste sur LangGraph qui est installé et fonctionne
from langgraph.prebuilt import create_react_agent

# Imports locaux
from agent_math import calculator_tool
from agent_sql import sql_tool

# 1. SETUP
llm_boss = ChatOllama(model="llama3.1", temperature=0, num_ctx=4096)
tools = [sql_tool, calculator_tool]

# 2. PROMPT SYSTÈME "ANTI-HALLUCINATION"
sys_prompt = """Tu es un Assistant Data Analyst.

Tes outils :
1. `sql_tool` : Pour chercher des données dans la base (conso, CO2, etc.).
2. `calculator_tool` : Pour tout calcul mathématique nécessaire après avoir trouvé les données.

PROCESSUS :
- Si tu as besoin d'une donnée -> Appelle sql_tool.
- Si tu as la donnée et qu'il faut calculer -> Appelle calculator_tool.
- Si tu as le résultat final -> Réponds simplement à l'utilisateur.

IMPORTANT : Ne jamais inventer de chiffres. Ne jamais simuler l'appel d'un outil, exécute-le vraiment.
"""

# 3. CRÉATION DU GRAPHE
# On utilise checkpointer=None pour éviter les soucis de mémoire
graph = create_react_agent(llm_boss, tools)

# 4. BOUCLE
if __name__ == "__main__":
    print("--- CHEF D'ORCHESTRE (Fix Hallucination) ---")
    
    while True:
        q = input("\nToi : ")
        if q.lower() in ["exit", "quit"]: break
        
        try:
            messages = [SystemMessage(content=sys_prompt), HumanMessage(content=q)]
            
            # On lance avec une limite de récursion plus stricte pour éviter qu'il tourne en rond
            result = graph.invoke({"messages": messages}, {"recursion_limit": 8})
            
            last_msg = result["messages"][-1]
            print(f"\nMANAGER : {last_msg.content}")
            
        except Exception as e:
            print(f"ERREUR : {e}")