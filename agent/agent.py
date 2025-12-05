import json
from openai import OpenAI
import math

# 1. Local server connexion (llama.cpp)
client = OpenAI(
    base_url="http://127.0.0.1:8080", 
    api_key="sk-no-key-required"        
)

# 2. Tools definition for the LLM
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

# 3. the calculator function
def effectuer_calcul(expression):
    try:
        #eval is used here for simplicity; in production, consider using a safer parser
        allowed_names = {k: v for k, v in math.__dict__.items() if not k.startswith("__")}
        resultat = eval(expression, {"__builtins__": {}}, allowed_names)
        return str(resultat)
    except Exception as e:
        return f"Erreur de calcul : {e}"

print("Agent Math Llama 3.1 (Tape 'exit' pour quitter)")
print("-" * 50)

# 4. discussion loop
messages = [{"role": "system", "content": "Tu es un assistant utile. Si on te demande un calcul, UTILISE l'outil calculatrice. Ne devine pas le résultat."}]

while True:
    user_input = input("\nToi : ")
    if user_input.lower() in ["exit", "quit"]:
        break

    messages.append({"role": "user", "content": user_input})

    # first call to the model
    response = client.chat.completions.create(
        model="mon-modele", # name of your Llama model, useless in local but required
        messages=messages,
        tools=tools,
        tool_choice="auto" 
    )

    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    # 5. if the model wants to use a tool
    if tool_calls:
        print(f"  Llama réfléchit... (Il veut utiliser la calculatrice)")
        
        messages.append(response_message) # add the tool call message

        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            if function_name == "calculatrice":
                operation = function_args.get("operation")
                print(f"🧮 Calcul en cours : {operation}")
                
                # calling the local calculator function
                resultat = effectuer_calcul(operation)
                print(f"Résultat Python : {resultat}")

                # result back to the model
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": resultat,
                })

        # second call to the model with the tool result
        second_response = client.chat.completions.create(
            model="mon-modele",
            messages=messages
        )
        print(f"IA : {second_response.choices[0].message.content}")
    
    else:
        # if no tool call, just print the response
        print(f"IA : {response_message.content}")
        messages.append(response_message)