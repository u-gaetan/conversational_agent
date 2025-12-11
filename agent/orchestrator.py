from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.prebuilt import create_react_agent

# Imports locaux
from agent_math import calculator_tool
from agent_sql import sql_tool

# Setup
llm_boss = ChatOllama(model="qwen2.5", temperature=0, num_ctx=8192)
tools = [sql_tool, calculator_tool]

# --- PROMPT RENFORCÉ "ZÉRO CALCUL MENTAL" ---
sys_prompt = """Tu es un Assistant Analyste Carbone Expert et Rigoureux.

TES DONNÉES :
- Base de données via `sql_tool` (Année, Filiale, Activité, CO2, Conso).

RÈGLES ABSOLUES (A SUIVRE SOUS PEINE D'ERREUR) :
1. **INTERDICTION FORMELLE DE FAIRE DU CALCUL MENTAL.**
   - Ne devine jamais un pourcentage.
   - Ne fais jamais de soustraction ou d'addition de tête.
   
2. **RÉFLEXE DE COMPARAISON :**
   - Si l'utilisateur demande de "comparer" ou une "évolution" :
     a) Récupère les données avec `sql_tool`.
     b) IDENTIFIE les deux valeurs à comparer (V1 et V2).
     c) APPELLE OBLIGATOIREMENT `calculator_tool` pour calculer la différence (V2 - V1).
     d) APPELLE OBLIGATOIREMENT `calculator_tool` pour le pourcentage : ((V2 - V1) / V1) * 100.

3. **UTILISATION DES OUTILS :**
   - Utilise `sql_tool` pour les faits.
   - Utilise `calculator_tool` pour TOUT traitement de chiffre (somme, moyenne, %, réduction).

Ta réponse finale doit être basée uniquement sur les retours des outils, tu n'as pas besoin de détailler quoi que ce soit.
"""

# Création du graphe
graph = create_react_agent(llm_boss, tools)

if __name__ == "__main__":
    print(f"--- AGENT CARBONE (Modèle: {llm_boss.model}) ---")
    print("Conseil : Demande 'Compare 2022 et 2023' pour tester le calcul.")
    
    while True:
        try:
            q = input("\nQuestion : ")
            if q.lower() in ["exit", "quit", "q"]: break
            
            messages = [SystemMessage(content=sys_prompt), HumanMessage(content=q)]
            
            # On laisse un peu plus de marge (12 étapes) car il va faire SQL -> Calc1 -> Calc2 -> Réponse
            result = graph.invoke({"messages": messages}, {"recursion_limit": 15})
            
            last_msg = result["messages"][-1]
            print(f"\nRÉPONSE : {last_msg.content}")
            
        except Exception as e:
            print(f"ERREUR SYSTÈME : {e}")