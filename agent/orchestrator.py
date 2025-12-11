#from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage

# On reste sur LangGraph qui est installé et fonctionne
from langgraph.prebuilt import create_react_agent

# Imports locaux
from agent_math import calculator_tool
from agent_sql import sql_tool

# 1. SETUP
#llm_boss = ChatOllama(model="llama3.1", temperature=0, num_ctx=4096)
llm_boss = ChatOpenAI(
    base_url="http://localhost:8080/v1",  # Llama-server ajoute /v1
    api_key="sk-no-key-required",         # Clé factice obligatoire
    model="Qwen2.5-7B-Instruct",          # Nom indicatif (le serveur utilise celui chargé)
    temperature=0,
    max_tokens=4096                       # Remplaçant de num_ctx pour la sortie
)

tools = [sql_tool, calculator_tool]

# 2. PROMPT SYSTÈME "ANTI-HALLUCINATION"
sys_prompt = """Tu es un Assistant Data Analyst expert en carbone.

Tes outils :
1. `sql_tool` : Pour extraire les données.
   ATTENTION : Cet outil prend du FRANÇAIS en entrée. N'envoie JAMAIS de SQL dedans.
   Exemple CORRECT : sql_tool("Quelle est la conso de Paris ?")
   Exemple INTERDIT : sql_tool("SELECT * FROM ...")
2. `calculator_tool` : OBLIGATOIRE pour toute opération mathématique (+, -, *, /) et conversion.

RÈGLES CRITIQUES :
1. **PAS DE CALCUL MENTAL** : Même pour une soustraction simple ou une division par 1000, tu DOIS utiliser `calculator_tool`.
2. **UNITÉS** : 
   - La base est en **kg**.
   - SI le résultat final dépasse 1000, tu DOIS calculer la conversion en **Tonnes** via l'outil (valeur / 1000).
   - Affiche le résultat final explicitement : "X Tonnes (soit Y kg)".

PROCESSUS :
- Pose la question en français à sql_tool -> Reçois les données SQL -> Pose le calcul (différence, somme) dans calculator_tool -> Si > 1000, pose la division dans calculator_tool -> Réponds.
"""

# 3. CRÉATION DU GRAPHE
# On utilise checkpointer=None pour éviter les soucis de mémoire
graph = create_react_agent(llm_boss, tools)

# 4. BOUCLE
if __name__ == "__main__":
    print("--- CHEF D'ORCHESTRE (Debug Mode) ---")
    
    while True:
        q = input("\nToi : ")
        if q.lower() in ["exit", "quit"]: break
        
        try:
            messages = [SystemMessage(content=sys_prompt), HumanMessage(content=q)]
            
            # On lance le graphe
            result = graph.invoke({"messages": messages}, {"recursion_limit": 15})
            
            # --- NOUVEAU BLOC D'AFFICHAGE ---
            print("\n--- 🕵️ TRACE D'EXÉCUTION ---")
            for msg in result["messages"]:
                # Si c'est un retour d'outil (SQL ou Math)
                if isinstance(msg, ToolMessage):
                    print(f"🛠️  [{msg.name}] A RÉPONDU : {msg.content}")
            print("----------------------------")
            # --------------------------------
            
            last_msg = result["messages"][-1]
            print(f"\nMANAGER : {last_msg.content}")
            
        except Exception as e:
            print(f"ERREUR : {e}")