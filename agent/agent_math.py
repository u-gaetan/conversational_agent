import numexpr
import re
from langchain_core.tools import tool

@tool
def calculator_tool(expression: str) -> str:
    """
    Effectue un calcul mathématique précis.
    Entrée : Une expression (ex: "15000 * 1.2" ou "(500 - 20) / 4").
    """
    print(f"   [CALC] Calcul de : {expression}")
    try:
        # 1. Nettoyage : On ne garde que les chiffres et les opérateurs mathématiques
        # On remplace la virgule par un point au cas où (format français)
        clean_expr = expression.replace(",", ".")
        clean_expr = re.sub(r"[^0-9\.\+\-\*\/\(\)\%\^]", "", clean_expr)
        
        # 2. Syntaxe Python pour les puissances
        clean_expr = clean_expr.replace("^", "**")
        print(f"   [CALC] Expression nettoyée : {clean_expr}")
        
        if not clean_expr:
            return "Erreur : Aucun chiffre trouvé pour le calcul."

        # 3. Calcul
        result = numexpr.evaluate(clean_expr).item()
        print(f"   [CALC] Résultat brut : {result}")
        
        # On renvoie un string propre
        return str(result)
        
    except Exception as e:
        return f"Erreur de calcul : Impossible de calculer '{expression}'. Détail: {e}"