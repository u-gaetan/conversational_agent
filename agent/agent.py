import numexpr
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate

# --- 1. CONFIGURATION ---
print("⏳ Chargement des modèles...")

# Modèle pour le Chat simple (SANS OUTILS) et le Routeur
llm_chat = ChatOllama(
    model="llama3.1",
    temperature=0,
    num_ctx=2048,
)

# Modèle pour les Maths (AVEC OUTILS)
llm_math = ChatOllama(
    model="llama3.1",
    temperature=0,
    num_ctx=2048,
)

# --- 2. L'OUTIL ---
@tool
def calculator(expression: str) -> str:
    """Effectue un calcul mathématique."""
    try:
        expression = expression.replace("^", "**")
        if not any(char.isdigit() for char in expression):
             return "Erreur: Pas de chiffres."
        resultat = numexpr.evaluate(expression).item()
        return str(resultat)
    except Exception as e:
        return f"Erreur: {e}"

# On arme seulement le LLM "Math" avec l'outil
llm_math_with_tools = llm_math.bind_tools([calculator])
available_tools = {"calculator": calculator}

# --- 3. LE ROUTEUR (Le Cerveau) ---
def router_decision(user_input):
    """Décide si la question nécessite des maths ou non."""
    
    # Prompt spécial pour classifier
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Tu es un classificateur. Ta SEULE tâche est de dire si l'utilisateur demande un calcul mathématique."),
        ("system", "Réponds UNIQUEMENT par 'OUI' ou 'NON'. Pas de phrase, pas de ponctuation."),
        ("user", "La demande : {question}")
    ])
    
    chain = prompt | llm_chat
    decision = chain.invoke({"question": user_input})
    
    # On nettoie la réponse (au cas où il ajoute un espace)
    clean_decision = decision.content.strip().upper()
    
    if "OUI" in clean_decision:
        return "MATH"
    else:
        return "GENERAL"

# --- 4. L'AGENT MATHS (Ta logique précédente) ---
def run_math_agent(user_input):
    print("🧮 Mode MATH activé")
    messages = [HumanMessage(content=user_input)]
    
    ai_msg = llm_math_with_tools.invoke(messages)
    messages.append(ai_msg)

    if ai_msg.tool_calls:
        print(f"   🛠️ Outil: {ai_msg.tool_calls[0]['name']}")
        for tool_call in ai_msg.tool_calls:
            selected_tool = available_tools.get(tool_call["name"])
            if selected_tool:
                tool_output = selected_tool.invoke(tool_call["args"])
                print(f"   📊 Résultat: {tool_output}")
                messages.append(ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"]))
        
        final_response = llm_math_with_tools.invoke(messages)
        return final_response.content
    return ai_msg.content

# --- 5. L'AGENT CHAT (Simple) ---
def run_simple_chat(user_input):
    print("💬 Mode CHAT activé")
    # Lui, il n'a PAS d'outils, donc il ne peut pas se tromper !
    response = llm_chat.invoke([HumanMessage(content=user_input)])
    return response.content

# --- 6. BOUCLE PRINCIPALE ---
if __name__ == "__main__":
    print("--- Agent Hybride (Routeur) Démarré ---")
    
    while True:
        try:
            q = input("\nToi : ")
            if q.lower() in ["quit", "exit"]: break
            
            # Étape 1 : Le Routeur décide
            category = router_decision(q)
            
            # Étape 2 : On dirige vers le bon spécialiste
            if category == "MATH":
                reponse = run_math_agent(q)
            else:
                reponse = run_simple_chat(q)
                
            print(f"\nIA : {reponse}")
            
        except KeyboardInterrupt:
            break