import json
from openai import OpenAI
import math

# 1. On se connecte à ton serveur local llama.cpp
client = OpenAI(
    base_url="http://127.0.0.1:8080", # L'adresse de ton start.sh
    api_key="sk-no-key-required"         # Pas besoin de clé en local
)

# 2. On définit les OUTILS (Tools) que l'IA a le droit d'utiliser
tools = [
    {
        "type": "function",
        "function": {
            "name": "calculatrice",
            "description": "Effectue des calculs mathématiques précis",
            "parameters": {
                "type": "object",
                "properties": {
                    "operation": {
                        "type": "string",
                        "description": "L'expression mathématique à calculer (ex: 2*sqrt(144) + 10)"
                    }
                },
                "required": ["operation"],
            },
        },
    }
]

# 3. La fonction Python qui fait VRAIMENT le calcul
def effectuer_calcul(expression):
    try:
        # Attention: eval() est puissant mais dangereux en prod, ok pour du local
        # On ajoute les fonctions math de base
        allowed_names = {k: v for k, v in math.__dict__.items() if not k.startswith("__")}
        resultat = eval(expression, {"__builtins__": {}}, allowed_names)
        return str(resultat)
    except Exception as e:
        return f"Erreur de calcul : {e}"

print("🤖 Agent Math Llama 3.1 (Tape 'exit' pour quitter)")
print("-" * 50)

# 4. Boucle de discussion
messages = [{"role": "system", "content": "Tu es un assistant utile. Si on te demande un calcul, UTILISE l'outil calculatrice. Ne devine pas le résultat."}]

while True:
    user_input = input("\nToi : ")
    if user_input.lower() in ["exit", "quit"]:
        break

    messages.append({"role": "user", "content": user_input})

    # Premier appel au modèle
    response = client.chat.completions.create(
        model="mon-modele", # Le nom importe peu en local
        messages=messages,
        tools=tools,
        tool_choice="auto" 
    )

    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    # 5. Si le modèle demande à utiliser un outil
    if tool_calls:
        print(f"⚙️  Llama réfléchit... (Il veut utiliser la calculatrice)")
        
        messages.append(response_message) # On ajoute la demande de l'IA à l'historique

        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            if function_name == "calculatrice":
                operation = function_args.get("operation")
                print(f"🧮 Calcul en cours : {operation}")
                
                # On exécute la fonction Python
                resultat = effectuer_calcul(operation)
                print(f"✅ Résultat Python : {resultat}")

                # On renvoie le résultat à l'IA
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": resultat,
                })

        # Second appel au modèle pour qu'il formule la réponse finale
        second_response = client.chat.completions.create(
            model="mon-modele",
            messages=messages
        )
        print(f"🤖 IA : {second_response.choices[0].message.content}")
    
    else:
        # Si pas d'outil nécessaire, il répond direct
        print(f"🤖 IA : {response_message.content}")
        messages.append(response_message)