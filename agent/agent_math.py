import numexpr
from langchain_core.tools import tool
import re

@tool
def calculator_tool(expression: str) -> str:
    """
    Effectue un calcul mathématique. 
    Entrée : expression (ex: "50000 * 0.85"). 
    Utilise '.' pour les décimales. Pas de texte, que des chiffres et opérateurs.
    """
    try:
        print(f"   [MATH] Calcul : {expression}")
        # 1. Nettoyage préventif : On garde uniquement chiffres, points et opérateurs mathématiques
        # On autorise : 0-9, ., +, -, *, /, (, ), %, ^
        clean_expr = re.sub(r"[^0-9\.\+\-\*\/\(\)\%\^]", "", expression)
        
        # 2. Conversion puissance
        clean_expr = clean_expr.replace("^", "**")
        
        # 3. Évaluation
        result = numexpr.evaluate(clean_expr).item()
        return str(result)
        
    except Exception as e:
        return f"Erreur math : '{expression}' n'est pas valide. {e}"